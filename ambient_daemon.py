"""
ambient_daemon.py — LumoPet ambient moods (quota awareness + river gauge).

Every 15 minutes:
  1. Reads the last good row of a quota CSV (see QUOTA_CSV below)
     -> messages low (<100 max_remaining) => 'sleepy'
     -> messages very low (<20)            => 'this-is-fine'
  2. Reads a NOAA river gauge (public API, see GAUGE_URL)
     -> stage >= 18            => 'sad'          (moderate/major flooding)
     -> stage >= 15            => 'mind-blown'   (minor flooding)
     -> stage >= 11            => 'mild-panic'   (action stage)
  Gauge wins over quota (wet feet beat sleepy).
  Ambient moods only apply while the pet is idle (see pet_is_idle):
  active Code-hook moods (think/write/cowboy/etc) are never overwritten until
  the pet has been quiet for 5+ minutes.

Writes the chosen mood into mood.txt. The daemon is spawned by the pet and
also exits on its own if the pet process disappears (orphan protection).
"""
import csv
import json
import os
import time
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
MOOD_FILE = os.path.join(ROOT, "mood.txt")
LOG_FILE = os.path.join(ROOT, "mood_debug.log")
# Optional quota source: a CSV with a "max_remaining" column (see README).
# Default looks for a sibling quota_tracker/ folder; if absent, quota mood
# is simply skipped. Point this anywhere you like.
QUOTA_CSV = os.path.join(ROOT, "..", "quota_tracker", "quota-history.csv")
# NOAA river gauge to watch (any National Water Prediction Service gauge id).
# Leave empty to disable the flood mood; the README shows a gauge id to try.
GAUGE_URL = ""

CHECK_INTERVAL = 15 * 60        # seconds between checks
QUIET_AFTER = 5 * 60            # ambient only after 5 min of no mood changes


def log(msg):
    try:
        with open(LOG_FILE, "a") as f:
            f.write(f"[{time.strftime('%m/%d %H:%M:%S')}] [ambient] {msg}\n")
    except OSError:
        pass


def parent_is_alive():
    """True while the pet process (our parent) is still running."""
    ppid = os.getppid()
    if ppid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            h = k32.OpenProcess(0x00100000, False, ppid)  # SYNCHRONIZE
            if not h:
                return False
            try:
                return k32.WaitForSingleObject(h, 0) != 0  # 0 == signaled (dead)
            finally:
                k32.CloseHandle(h)
        except Exception:
            return True  # cannot tell -> keep running
    # POSIX: os.kill(ppid, 0) raises if the process is gone.
    try:
        os.kill(ppid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # exists but owned by another user


def pet_is_idle():
    """Idle = mood file untouched for QUIET_AFTER seconds."""
    try:
        age = time.time() - os.path.getmtime(MOOD_FILE)
        return age > QUIET_AFTER
    except OSError:
        return True  # no mood file yet -> idle


def quota_mood():
    try:
        with open(QUOTA_CSV, newline="", encoding="utf-8-sig") as f:
            rows = [r for r in csv.DictReader(f)
                    if r.get("max_remaining") and r["max_remaining"].isdigit()]
        if not rows:
            return None
        remaining = int(rows[-1]["max_remaining"])
        if remaining < 20:
            return "this-is-fine"
        if remaining < 100:
            return "sleepy"
        return None
    except OSError:
        return None


def gauge_mood():
    if not GAUGE_URL:
        return None
    try:
        req = urllib.request.Request(GAUGE_URL, headers={"User-Agent": "LumoPet/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r)
        # NOAA's shape has changed before; pull the stage defensively.
        stage = None
        status = d.get("status") if isinstance(d, dict) else None
        if isinstance(status, dict):
            observed = status.get("observed")
            if isinstance(observed, dict):
                stage = observed.get("primary")
        if stage is None and isinstance(d, dict):
            stage = d.get("stage")
        if stage is None:
            return None
        stage = float(stage)
        if stage >= 18:
            return "sad"
        if stage >= 15:
            return "mind-blown"
        if stage >= 11:
            return "mild-panic"
        return None
    except Exception:
        return None


def apply_mood(mood, source):
    try:
        with open(MOOD_FILE) as f:
            current = f.read().strip()
    except OSError:
        current = ""
    if current == mood:
        return
    with open(MOOD_FILE, "w") as f:
        f.write(mood)
    log(f"{source} -> {mood} (was {current!r})")


def main():
    log("daemon started")
    next_check = 0.0
    while True:
        if not parent_is_alive():
            log("pet gone -> daemon exiting")
            return
        if time.time() >= next_check:
            next_check = time.time() + CHECK_INTERVAL
            try:
                if pet_is_idle():
                    mood = gauge_mood() or quota_mood()
                    if mood:
                        apply_mood(mood, "ambient")
            except Exception as e:
                log(f"error: {e}")
        time.sleep(15)  # short sleeps so an orphaned daemon exits promptly


if __name__ == "__main__":
    main()
