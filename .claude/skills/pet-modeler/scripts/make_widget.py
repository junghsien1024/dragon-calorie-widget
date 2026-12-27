"""Make widget.js and widget.json for another pet out of the dragon's.

Run:  python3 make_widget.py --pet shiba --name 柴柴 --images https://raw.githubusercontent.com/<user>/<repo>/main/images/ --out my-widget
"""
import argparse, json, os, re, sys

ap = argparse.ArgumentParser()
ap.add_argument("--pet", required=True, help="the start of the image names: a-z, 0-9")
ap.add_argument("--name", required=True, help="what the widget calls the pet")
ap.add_argument("--images", required=True, help="the public folder of the images, ends with /")
ap.add_argument("--out", required=True)
ap.add_argument("--source", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4, "widget"))
A = ap.parse_args()
if not re.fullmatch(r"[a-z0-9]+", A.pet): sys.exit("--pet: only a-z and 0-9")
if not re.fullmatch(r"[^\s\"'`\\<>{}$]{1,8}", A.name): sys.exit("--name: 1 to 8 letters, no spaces, quotes or signs")
if not re.fullmatch(r"https://raw\.githubusercontent\.com/[\w.-]+/[\w.-]+/[\w./-]+/", A.images): sys.exit("--images: a https://raw.githubusercontent.com/... folder that ends with /")

js = open(os.path.join(A.source, "widget.js"), encoding="utf-8").read()
for pattern, line in ((r'const IMAGES = ".*?";', f'const IMAGES = "{A.images}";'), (r'const PET = ".*?";', f'const PET = "{A.pet}";')):
    js, n = re.subn(pattern, lambda _: line, js)
    if n != 1: sys.exit("widget.js has changed: cannot find " + pattern)
js = js.replace("小龍", A.name)
meta = json.loads(open(os.path.join(A.source, "widget.json"), encoding="utf-8").read().replace("小龍", A.name).replace("dragon", "pet").replace("Dragon", "Pet"))
os.makedirs(A.out, exist_ok=True)
for name, text in (("widget.js", js), ("widget.json", json.dumps(meta, ensure_ascii=False, indent=1) + "\n"), ("data.json", '{"at": "2026-01-01T00:00:00Z", "meals": [], "days": []}\n')):
    with open(os.path.join(A.out, name), "w", encoding="utf-8") as f: f.write(text)
print("wrote", A.out, "for", A.name)
