import json, plistlib, sys, io
sys.path.insert(0, r"e:\GMN\iTidy")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
from core import planner, usage
S = r"C:\Users\ASUS\.gemini\antigravity\brain\cc271b3c-670f-4086-87ab-b19753296ad9\scratch"
state = plistlib.load(open(S + r"\layout_backup_raw.plist", "rb"))
apps = json.load(open(S + r"\apps_user.json", encoding="utf-8-sig"))
u = usage.parse_usage_markdown(open(r"e:\GMN\iTidy\data\usage.md", encoding="utf-8").read())
print("usage rows:", len(u))
cat = planner.build_catalog(state, apps, u, online=True)
miss = [c["name"] for c in cat.values() if not c["known"]]
print("no usage match:", miss)
print("其他:", [c["name"] for c in cat.values() if c["category"] == "其他"])
for preset in planner.PRESETS:
    p = planner.plan(state, cat, preset)
    assert planner.verify_same_apps(state, p), preset
    print(f"\n### {preset}: pages={len(p)-1} same_apps=OK")
    for i, page in enumerate(p):
        print(" ", "Dock" if i == 0 else f"P{i}", " | ".join(
            (f"[{x['displayName']}:{sum(len(q) for q in x['iconLists'])}]" if x.get("listType") == "folder"
             else f"<W {x.get('gridSize')}>" if x.get("elementType") == "widget" else x.get("displayName")) for x in page))
r = planner.report(state, cat)
print("\nreport:", {k: r[k] for k in ("total", "pages", "folders", "biggestFolder", "coldMB", "offloadedMB", "regions")})
