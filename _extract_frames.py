#!/usr/bin/env python3
"""Extract each GIF's frames into per-animation PNG sequences in frames/<name>/."""
import os, shutil
from PIL import Image

SRC, DST = "assets", "frames"
os.makedirs(DST, exist_ok=True)

for gif in sorted(os.listdir(SRC)):
    if not gif.endswith(".gif"):
        continue
    name = gif.replace("lumo-8-bit-", "").replace(".gif", "")
    outdir = os.path.join(DST, name)
    os.makedirs(outdir, exist_ok=True)
    im = Image.open(os.path.join(SRC, gif))
    n = 0
    try:
        while True:
            frame = im.convert("RGBA")
            frame.save(os.path.join(outdir, f"frame_{n:03d}.png"))
            n += 1
            im.seek(im.tell() + 1)
    except EOFError:
        pass
    dur = im.info.get("duration", 0)
    print(f"{name:28s} frames={n:3d} gif_size={im.size}")
shutil.rmtree("_tmp", ignore_errors=True)
