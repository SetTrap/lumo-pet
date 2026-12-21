"""
LumoPet — an 8-bit Lumo desktop pet for Windows.
Borderless, transparent, always-on-top window in the bottom-right corner.
Plays animations from frames/<name>/ and reacts to mood changes in mood.txt.

Controls: left-click = next animation, right-click = menu, double-click = sit (idle).
Mood file: write a mood name (e.g. "thinking", "done", "mild-panic") into mood.txt
          next to this script and the pet switches automatically.

Code MIT; Lumo character art CC BY-NC 4.0 (non-commercial use only).
"""
import json
import os
import random
import subprocess
import sys
import time
import tkinter as tk

from PIL import Image, ImageTk

ROOT = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = os.path.join(ROOT, "frames")
MOOD_FILE = os.path.join(ROOT, "mood.txt")
CONFIG_FILE = os.path.join(ROOT, "lumopet_config.json")

TRANSPARENT_KEY = "#010203"  # window transparency key (never used by the art)
FRAME_MS = 80               # animation speed

MOOD_MAP = {
    "idle": "sit",
    "thinking": "think",
    "working": "write",
    "searching": "search",
    "done": "celebrate",
    "error": "mild-panic",
    "waiting": "watch-left",
}
IDLE_MOODS = ["sit", "perk", "watch-left", "watch-right", "happy"]
DEFAULT_CONFIG = {"scale": 2, "margin": 24}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_FILE) as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            cfg.update(loaded)
    except (OSError, ValueError):
        pass  # missing or malformed config -> defaults
    return cfg


def list_animations():
    out = []
    if not os.path.isdir(FRAMES_DIR):
        return out
    for name in sorted(os.listdir(FRAMES_DIR)):
        d = os.path.join(FRAMES_DIR, name)
        if os.path.isdir(d) and any(f.endswith(".png") for f in os.listdir(d)):
            out.append(name)
    return out


def process_frame(path, scale):
    """Load a frame, make the white-ish GIF background transparent, upscale."""
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    px = im.load()
    # sample corners as background reference
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    bg = tuple(sum(c[i] for c in corners) // 4 for i in range(4))
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if abs(p[0] - bg[0]) < 12 and abs(p[1] - bg[1]) < 12 and abs(p[2] - bg[2]) < 12:
                px[x, y] = (255, 255, 255, 0)
    if scale != 1:
        # NEAREST keeps pixel art crisp when upscaling; BOX (2x2 averaging)
        # avoids ugly aliasing when shrinking a 128px grid by half
        im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))),
                       Image.NEAREST if scale > 1 else Image.BOX)
    return im


class LumoPet:
    def __init__(self):
        self.cfg = load_config()
        self.scale = self.cfg.get("scale", 2)
        self.margin = self.cfg.get("margin", 24)

        # single-instance guard: a named Windows mutex, auto-released on exit.
        # If another LumoPet is already running, this instance exits silently.
        self._mutex = None
        if os.name == "nt":
            import ctypes
            k32 = ctypes.windll.kernel32
            k32.CreateMutexW.restype = ctypes.c_void_p
            self._mutex = k32.CreateMutexW(None, False, "LumoPet_SingleInstance_Mutex")
            if k32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
                sys.exit(0)

        self.anims = list_animations()
        if not self.anims:
            sys.exit("No animations found in frames/ — run the extractor first.")

        size = round(128 * self.scale)
        self.root = tk.Tk()
        self.root.title("LumoPet")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", TRANSPARENT_KEY)
        self.root.config(bg=TRANSPARENT_KEY, cursor="arrow")
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        # restore last dragged position if saved, else bottom-right corner
        pos = self.load_position(sw, sh, size)
        self.root.geometry(f"{size}x{size}+{pos[0]}+{pos[1]}")

        self.photos = {}   # anim -> [PhotoImage, ...]
        for name in self.anims:
            d = os.path.join(FRAMES_DIR, name)
            files = sorted(f for f in os.listdir(d) if f.endswith(".png"))
            self.photos[name] = [ImageTk.PhotoImage(process_frame(os.path.join(d, f), self.scale))
                                 for f in files]
            print(f"loaded {name}: {len(files)} frames")

        idles = [m for m in IDLE_MOODS if m in self.anims]
        self.current = random.choice(idles) if idles else self.anims[0]
        self.frame_idx = 0
        self.paused = False
        # seed with the current mtime so the leftover mood from the last
        # session doesn't fire on the first tick and override the random idle
        try:
            self.last_mood_mtime = os.path.getmtime(MOOD_FILE)
        except OSError:
            self.last_mood_mtime = 0
        self.last_activity = time.time()
        self.IDLE_TIMEOUT = 600  # 10 min of no mood changes -> falls asleep

        self.label = tk.Label(self.root, bg=TRANSPARENT_KEY, bd=0, highlightthickness=0)
        self.label.pack(fill="both", expand=True)
        self.label.bind("<Double-Button-1>", self.on_double_click)
        self.label.bind("<Button-3>", self.on_menu)
        # drag support
        self.label.bind("<ButtonPress-1>", self.start_drag)
        self.label.bind("<B1-Motion>", self.do_drag)
        self.label.bind("<ButtonRelease-1>", self.end_drag)
        self.drag_start = None
        self.dragged = False
        self._suppress_click = False

        self.menu = tk.Menu(self.root, tearoff=0)
        for name in self.anims:
            self.menu.add_command(label=name, command=lambda n=name: self.set_anim(n))
        self.menu.add_separator()
        self.menu.add_command(label="Pause", command=self.toggle_pause)
        self.menu.add_command(label="Quit", command=self.shutdown)

        # ambient daemon lives and dies with the pet
        self.daemon_proc = None
        if os.path.exists(os.path.join(ROOT, "ambient_daemon.py")):
            creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            self.daemon_proc = subprocess.Popen(
                [sys.executable, os.path.join(ROOT, "ambient_daemon.py")],
                creationflags=creationflags)
            print("[LumoPet] ambient daemon spawned (pid", self.daemon_proc.pid, ")")

        self.tick()

    # ---------- position ----------
    POSITION_FILE = os.path.join(ROOT, "position.txt")

    def load_position(self, sw, sh, size):
        try:
            with open(self.POSITION_FILE) as f:
                x, y = (int(v) for v in f.read().split(","))
            if 0 <= x <= sw - size and 0 <= y <= sh - size:
                return x, y
        except Exception:
            pass
        return sw - size - self.margin, sh - size - self.margin - 48

    def save_position(self):
        try:
            with open(self.POSITION_FILE, "w") as f:
                f.write(f"{self.root.winfo_x()},{self.root.winfo_y()}")
        except OSError:
            pass

    # ---------- input ----------
    def on_double_click(self, _e=None):
        self._suppress_click = True
        self.set_anim("sit")

    def on_menu(self, _e=None):
        try:
            self.menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())
        finally:
            self.menu.grab_release()

    def toggle_pause(self):
        self.paused = not self.paused

    # ---------- drag ----------
    def start_drag(self, e):
        self.drag_start = (e.x_root, e.y_root, self.root.winfo_x(), self.root.winfo_y())
        self.dragged = False
        self._suppress_click = False

    def do_drag(self, e):
        if self.drag_start:
            dx = e.x_root - self.drag_start[0]
            dy = e.y_root - self.drag_start[1]
            if abs(dx) + abs(dy) > 6:
                self.dragged = True
            nx = self.drag_start[2] + dx
            ny = self.drag_start[3] + dy
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            size = round(128 * self.scale)
            nx = max(0, min(nx, sw - size))
            ny = max(0, min(ny, sh - size))
            self.root.geometry(f"+{nx}+{ny}")

    def end_drag(self, _e):
        if self.drag_start is None:
            return  # no press tracked (e.g. the press was consumed by double-click)
        if self.dragged:
            self.save_position()
        elif not self._suppress_click:
            # a press/release without movement = a click: cycle animations
            i = self.anims.index(self.current)
            self.set_anim(self.anims[(i + 1) % len(self.anims)])
        self.drag_start = None
        self.dragged = False
        self._suppress_click = False

    # ---------- lifecycle ----------
    def shutdown(self):
        """Kill the daemon with the pet, then die."""
        if self.daemon_proc and self.daemon_proc.poll() is None:
            try:
                self.daemon_proc.terminate()
                self.daemon_proc.wait(timeout=3)
            except Exception:
                try:
                    self.daemon_proc.kill()
                except Exception:
                    pass
        self.root.destroy()

    def set_anim(self, name, announce=True):
        if name in self.photos:
            self.current = name
            self.frame_idx = 0
            if announce:
                print(f"[LumoPet] animation -> {name}")

    # ---------- loop ----------
    def check_mood_file(self):
        try:
            mtime = os.path.getmtime(MOOD_FILE)
        except OSError:
            return
        if mtime == self.last_mood_mtime:
            return
        self.last_mood_mtime = mtime
        try:
            with open(MOOD_FILE) as f:
                mood = f.read().strip()
        except OSError:
            return
        target = MOOD_MAP.get(mood, mood)
        self.last_activity = time.time()
        if target in self.photos and target != self.current:
            self.set_anim(target, announce=False)
            print(f"[LumoPet] mood '{mood}' -> {target}")

    def tick(self):
        self.check_mood_file()
        # idle decay: asleep after 10 min with no mood change, wakes on next event
        if not self.paused and time.time() - self.last_activity > self.IDLE_TIMEOUT \
                and self.current != "sleepy":
            self.set_anim("sleepy", announce=False)
        if not self.paused:
            frames = self.photos[self.current]
            self.frame_idx = (self.frame_idx + 1) % len(frames)
            try:
                self.label.config(image=frames[self.frame_idx])
            except tk.TclError:
                pass
        self.root.after(FRAME_MS, self.tick)


def main():
    LumoPet().root.mainloop()


if __name__ == "__main__":
    main()
