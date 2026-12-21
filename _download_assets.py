"""Download all 8-bit Lumo GIFs from eamonnmag/lumo-deskbuddy docs/anims/ into assets/."""
import json, os, urllib.request

os.makedirs("assets", exist_ok=True)
d = json.load(open("anims_tree.json"))
base = "https://raw.githubusercontent.com/eamonnmag/lumo-deskbuddy/HEAD/docs/anims/"
ok, fail = 0, 0
for t in d.get("tree", []):
    if t["type"] != "blob" or not t["path"].endswith(".gif"):
        continue
    dest = os.path.join("assets", t["path"])
    try:
        urllib.request.urlretrieve(base + t["path"], dest)
        size = os.path.getsize(dest)
        print(f"OK  {t['path']} ({size} b)")
        ok += 1
    except Exception as e:
        print(f"FAIL {t['path']}: {e}")
        fail += 1
print(f"\nDone: {ok} downloaded, {fail} failed")
