"""Check a folder of pet images and make contact sheets. Works for images from any tool, not only petkit.py.

Run:  Blender -b -P check_images.py -- --pet shiba --dir ../images [--fill] [--sheet DIR]
--fill   copies the nearest pose for each one that is missing, so that 5 images (happy, one per body) are enough to start
--sheet  writes sheet_<body>.png: 14 poses in 2 rows, in the order of POSES
It exits with 1 if the set is not ready for the widget.
"""
import argparse, os, shutil, sys
import bpy
import numpy as np

BODIES = ["frail", "fit", "normal", "chubby", "round"]
POSES = ["hungry", "fired", "stuffed", "happy", "waiting", "meal", "eat", "hungrytap", "firedtap", "stuffedtap", "happytap", "waitingtap", "sleep", "stretch"]
NEAREST = {"hungrytap": "hungry", "firedtap": "fired", "stuffedtap": "stuffed", "happytap": "happy", "waitingtap": "waiting",
           "eat": "happy", "sleep": "stuffed", "stretch": "happy", "meal": "waiting", "hungry": "happy", "fired": "happy", "stuffed": "happy", "waiting": "happy"}
MAX_KB, MIN_PX = 1000, 300

ap = argparse.ArgumentParser()
ap.add_argument("--pet", required=True)
ap.add_argument("--dir", required=True)
ap.add_argument("--fill", action="store_true")
ap.add_argument("--sheet", default="")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
path = lambda b, p: os.path.abspath(os.path.join(A.dir, f"{A.pet}_{b}_{p}.png"))
faults, copied = [], []


def load(f):
    im = bpy.data.images.load(f)
    w, h = im.size
    if not w:
        raise ValueError("not a readable image")
    px = np.empty(w * h * im.channels, dtype=np.float32); im.pixels.foreach_get(px)
    px = px.reshape(h, w, im.channels)
    bpy.data.images.remove(im)
    return px if px.shape[2] == 4 else np.dstack([px[..., :3], np.ones((h, w), np.float32)])


if A.fill:
    for b in BODIES:
        for p in POSES:
            src = p
            while not os.path.exists(path(b, src)) and src in NEAREST:
                src = NEAREST[src]
            if src != p and os.path.exists(path(b, src)):
                copied.append((path(b, src), path(b, p)))
    for a, b in copied:
        shutil.copyfile(a, b)
    print(f"FILLED {len(copied)} of 70 with the nearest pose")

CELL = 240
for b in BODIES:
    sheet = np.ones((CELL * 2, CELL * 7, 4), np.float32); sheet[..., :3] = (.894, .953, .925)
    for i, p in enumerate(POSES):
        f = path(b, p)
        name = os.path.basename(f)
        if not os.path.exists(f):
            faults.append(f"missing: {name}"); continue
        with open(f, "rb") as fh:
            if fh.read(8) != b"\x89PNG\r\n\x1a\n":
                faults.append(f"not a real PNG: {name}"); continue
        try:
            px = load(f)
        except Exception as e:
            faults.append(f"unreadable: {name} ({e})"); continue
        h, w = px.shape[:2]
        if w != h: faults.append(f"not square ({w}x{h}): {name}")
        if min(w, h) < MIN_PX: faults.append(f"smaller than {MIN_PX} px: {name}")
        if os.path.getsize(f) > MAX_KB * 1024: faults.append(f"over {MAX_KB} KB: {name}")
        corners = px[[0, 0, -1, -1], [0, -1, 0, -1], 3]
        if corners.max() > .05: faults.append(f"background is not transparent: {name}")
        if (px[..., 3] > .5).mean() < .08: faults.append(f"almost empty: {name}")
        k = np.linspace(0, 1, CELL, endpoint=False)
        s = px[(k * h).astype(int)][:, (k * w).astype(int)]
        r, c = 1 - i // 7, i % 7  # rows count from the bottom
        cell = sheet[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
        cell[..., :3] = cell[..., :3] * (1 - s[..., 3:]) + s[..., :3] * s[..., 3:]
    if A.sheet:
        os.makedirs(A.sheet, exist_ok=True)
        out = bpy.data.images.new("s", CELL * 7, CELL * 2, alpha=True)
        out.pixels.foreach_set(sheet.ravel())
        out.filepath_raw = os.path.abspath(os.path.join(A.sheet, f"sheet_{b}.png")); out.file_format = "PNG"; out.save()

for x in faults: print("FAULT", x)
print(f"RESULT {'ready' if not faults else 'not ready'}: {70 - sum(x.startswith('missing') for x in faults)} of 70 images, {len(faults)} faults")
sys.stdout.flush()
os._exit(1 if faults else 0)
