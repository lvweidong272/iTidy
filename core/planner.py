"""Build the app catalog and generate a tidy home-screen layout.

Layout strategy ("使用习惯决定位置，类别决定分组"):
  Dock          : kept as the user set it
  Page 1        : widgets + most frequently used apps (loose icons)
  Page 2..      : category folders, then 「长期未用」 and 「已卸载·可清理」 folders
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

from . import kb
from .paths import data_dir
from .usage import norm

PAGE_SLOTS = 24          # 4 x 6 grid (iPhone Pro Max)
FOLDER_PAGE = 9          # 3 x 3 per folder page
WIDGET_SLOTS = {"small": 4, "medium": 8, "large": 16, "extraLarge": 32}
CACHE = data_dir() / "appstore_cache.json"

PRESETS = {
    "gentle": "微创整理（推荐）：保留原有分屏与习惯，只拆解塞爆的杂物箱，不建冷宫",
    "smart": "智能重排：常用放首页 + 分类文件夹 + 冷宫",
    "category": "全部分类：所有 App 统一按分类收进文件夹",
    "region": "国内 / 海外：按分类再区分国内与海外",
}


# ---------------------------------------------------------------- helpers
def key_of(item: dict) -> str:
    return item.get("bundleIdentifier") or "~" + (item.get("displayIdentifier") or item.get("displayName", "?"))


def is_folder(x):
    return x.get("listType") == "folder"


def is_widget(x):
    return x.get("elementType") == "widget"


def flatten(items):
    for x in items:
        if is_folder(x):
            for p in x.get("iconLists", []):
                yield from flatten(p)
        else:
            yield x


def _lookup_genres(bundle_ids: list[str]) -> dict:
    """App Store genre lookup (cached; failures are silently ignored)."""
    cache = json.loads(CACHE.read_text("utf-8")) if CACHE.exists() else {}
    todo = [b for b in bundle_ids if b not in cache]
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        url = "https://itunes.apple.com/lookup?country=cn&bundleId=" + urllib.parse.quote(",".join(chunk))
        try:
            with urllib.request.urlopen(url, timeout=6) as r:
                data = json.loads(r.read().decode("utf-8"))
            for res in data.get("results", []):
                cache[res.get("bundleId")] = {"genre": res.get("primaryGenreName"), "seller": res.get("sellerName")}
            for b in chunk:
                cache.setdefault(b, {})
        except Exception:
            break
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), "utf-8")
    return cache


# ---------------------------------------------------------------- catalog
def build_catalog(state: list, apps: dict, usage: dict, online: bool = True) -> dict:
    items = [x for page in state for x in flatten(page) if not is_widget(x)]
    unknown = [x["bundleIdentifier"] for x in items
               if x.get("bundleIdentifier") and kb.category_of(x["bundleIdentifier"]) == "其他"]
    genres = _lookup_genres(unknown) if (online and unknown) else {}
    cat = {}
    for x in items:
        k = key_of(x)
        bid = x.get("bundleIdentifier") or x.get("displayIdentifier") or ""
        name = x.get("displayName") or apps.get(bid, {}).get("CFBundleDisplayName") or bid
        u = usage.get(norm(name))
        offloaded = not x.get("bundleIdentifier")
        cat[k] = {
            "id": k, "bundle": bid, "name": name,
            "category": kb.category_of(bid, (genres.get(bid) or {}).get("genre")),
            "region": kb.region_of(bid, name),
            "days": None if offloaded else (u["days"] if u else None),
            "known": bool(u) or offloaded,
            "lastUsed": "已卸载" if offloaded else (u["raw"] if u else "未知"),
            "sizeMB": u["size_mb"] if u else None,
            "offloaded": offloaded,
        }
    return cat


def analyze_habits(state: list, catalog: dict) -> dict:
    """Analyze the user's existing home screen to infer layout habits."""
    pages_info = []
    bloated = []
    for idx, page in enumerate(state[1:], 1):
        loose = [x for x in page if not is_folder(x) and not is_widget(x)]
        widgets = [x for x in page if is_widget(x)]
        folders = [x for x in page if is_folder(x)]
        cats, regs = {}, {}
        for x in loose:
            i = catalog.get(key_of(x), {})
            c, r = i.get("category", "其他"), i.get("region", "国内")
            cats[c] = cats.get(c, 0) + 1
            regs[r] = regs.get(r, 0) + 1
        top_cats = [k for k, _ in sorted(cats.items(), key=lambda kv: -kv[1])[:3]]
        if regs.get("系统", 0) >= max(4, len(loose) * 0.5):
            theme = "苹果原生核心页"
        elif regs.get("国内", 0) >= len(loose) * 0.7 and any(c in top_cats for c in ("购物", "生活服务", "社交聊天")):
            theme = "国内高频生活页"
        elif top_cats:
            theme = " · ".join(top_cats) + "页"
        else:
            theme = "文件夹收纳页"
        pages_info.append({"page": idx, "theme": theme, "loose": len(loose), "widgets": len(widgets), "folders": len(folders)})
        for f in folders:
            cnt = sum(len(p) for p in f.get("iconLists", []))
            if cnt > 10:
                bloated.append({"page": idx, "name": f.get("displayName") or "文件夹", "count": cnt})
    insights = [f"第 {p['page']} 页：{p['theme']}（{p['loose']} 个直接图标" +
                (f"，{p['widgets']} 个小组件" if p["widgets"] else "") + "）" for p in pages_info]
    if bloated:
        total_b = sum(b["count"] for b in bloated)
        desc = "、".join(f"「{b['name']}」({b['count']})" for b in bloated)
        insights.append(f"发现 {len(bloated)} 个塞爆的杂物箱：{desc}，共 {total_b} 个 App；微创整理将仅拆解它们，不动你顺手的页面。")
    else:
        insights.append("你的桌面已经很规整，微创整理将保留现有分屏，仅优化文件夹内部排序。")
    return {"pages": pages_info, "bloated": bloated, "insights": insights}


# ---------------------------------------------------------------- planner
def _sort_key_for(catalog: dict, pinned: list):
    def sort_key(x):
        i = catalog.get(key_of(x), {})
        d = i.get("days")
        # Order: pinned -> installed & recent -> installed & older/no-record -> offloaded
        tier = 0 if key_of(x) in pinned else (3 if i.get("offloaded") else (1 if d is not None else 2))
        return (tier, d if d is not None else 9999, -(i.get("sizeMB") or 0))
    return sort_key


def _make_folder(name: str, members: list, sort_key) -> dict:
    members = sorted(members, key=sort_key)
    return {
        "displayName": name,
        "listType": "folder",
        "iconLists": [members[i:i + FOLDER_PAGE] for i in range(0, len(members), FOLDER_PAGE)],
    }


def _smart_folder_name(folder: dict, catalog: dict) -> str:
    cur = folder.get("displayName") or ""
    if cur and cur != "文件夹":
        return cur
    members = list(flatten([folder]))
    if not members:
        return "文件夹"
    if sum(1 for x in members if (x.get("bundleIdentifier") or x.get("displayIdentifier") or "").startswith("com.google.")) >= len(members) * 0.6:
        return "Google"
    cats = {}
    for x in members:
        c = catalog.get(key_of(x), {}).get("category", "其他")
        cats[c] = cats.get(c, 0) + 1
    return max(cats.items(), key=lambda kv: kv[1])[0]


def _plan_gentle(state: list, catalog: dict, pinned: list) -> list:
    """Respect existing pages, widgets, loose apps, and small intentional folders.
    Only dissolve bloated folders (>10 apps), splitting them into clean functional
    folders on a dedicated storage page — NO 'cold/trash' dumping box!"""
    sort_key = _sort_key_for(catalog, pinned)
    dock = state[0]
    bloated_apps = []
    new_pages = [dock]

    for page_idx, page in enumerate(state[1:], 1):
        kept_widgets = [x for x in page if is_widget(x)]
        kept_loose = [x for x in page if not is_widget(x) and not is_folder(x)]
        kept_folders = []
        for x in page:
            if not is_folder(x):
                continue
            members = list(flatten([x]))
            if len(members) > 10:
                bloated_apps.extend(members)
            else:
                # Keep intentional small folder on its original page, give unnamed folder a meaningful name
                kept_folders.append(_make_folder(_smart_folder_name(x, catalog), members, sort_key))

        # On entertainment/mixed pages without widgets (e.g. Page 3), neatly align loose apps into category rows
        if not kept_widgets and len(kept_loose) >= 8:
            row_order = ["AI 助手", "效率办公", "游戏", "智能家居", "影音娱乐", "社交聊天", "摄影剪辑", "健康运动", "购物", "生活服务", "出行旅行", "金融支付", "网络工具", "系统工具", "其他"]
            kept_loose.sort(key=lambda x: (
                row_order.index(catalog.get(key_of(x), {}).get("category", "其他"))
                if catalog.get(key_of(x), {}).get("category", "其他") in row_order else 99,
                sort_key(x),
            ))

        new_pages.append(kept_widgets + kept_loose + kept_folders)

    # Pull out pinned apps from bloated folders -> place loosely on Page 1 if room, else last kept page
    still_bloated = []
    for x in bloated_apps:
        if key_of(x) in pinned:
            new_pages[1].append(x)
        else:
            still_bloated.append(x)

    # Separate Apple system apps from third-party apps in bloated folders
    sys_apps = [x for x in still_bloated if catalog.get(key_of(x), {}).get("region") == "系统"]
    third_apps = [x for x in still_bloated if catalog.get(key_of(x), {}).get("region") != "系统"]

    # Put clean Apple system folder back on Page 1 if there's room, otherwise on the storage page
    storage_folders = []
    if sys_apps:
        sys_folder = _make_folder("系统工具", sys_apps, sort_key)
        p1_used = sum(WIDGET_SLOTS.get(x.get("gridSize"), 4) if is_widget(x) else 1 for x in new_pages[1])
        if p1_used + 1 <= PAGE_SLOTS:
            new_pages[1].append(sys_folder)
        else:
            storage_folders.append(sys_folder)

    # Group third-party apps by function (overseas apps with >= 4 get their own clean "海外应用" folder)
    overseas_apps = [x for x in third_apps if catalog.get(key_of(x), {}).get("region") == "海外"]
    domestic_apps = [x for x in third_apps if catalog.get(key_of(x), {}).get("region") != "海外"]

    groups: dict[str, list] = {}
    if len(overseas_apps) >= 4:
        groups["海外应用"] = overseas_apps
        pool = domestic_apps
    else:
        pool = third_apps

    for x in pool:
        c = catalog.get(key_of(x), {}).get("category", "其他")
        groups.setdefault(c, []).append(x)

    # Merge tiny 1-app leftover categories into related ones or "其他工具" to avoid cluttered 1-icon folders
    merged: dict[str, list] = {}
    small_bucket = []
    for c, members in groups.items():
        if len(members) == 1 and c != "海外应用":
            small_bucket.extend(members)
        else:
            merged[c] = members
    if small_bucket:
        merged["常用备用"] = merged.get("常用备用", []) + small_bucket

    def f_order(name):
        if name == "海外应用":
            return (-1, name)
        if name == "常用备用":
            return (98, name)
        idx = kb.CATEGORY_ORDER.index(name) if name in kb.CATEGORY_ORDER else 90
        return (idx, name)

    for name, members in sorted(merged.items(), key=lambda kv: f_order(kv[0])):
        storage_folders.append(_make_folder(name, members, sort_key))

    for i in range(0, len(storage_folders), PAGE_SLOTS):
        new_pages.append(storage_folders[i:i + PAGE_SLOTS])

    return [p for p in new_pages if p or p is dock]


def plan(state: list, catalog: dict, preset: str = "gentle", cold_days: int = 30,
         freq_days: int = 1, pinned: list | None = None) -> list:
    pinned = pinned or []
    if preset == "gentle":
        return _plan_gentle(state, catalog, pinned)
    dock = state[0]
    dock_keys = {key_of(x) for x in dock}
    widgets = [x for page in state[1:] for x in page if is_widget(x)]
    pool = [x for page in state[1:] for x in flatten(page) if not is_widget(x) and key_of(x) not in dock_keys]

    def info(x):
        return catalog.get(key_of(x), {})

    sort_key = _sort_key_for(catalog, pinned)

    offloaded, cold, freq, normal = [], [], [], []
    for x in pool:
        i = info(x)
        d = i.get("days")
        if i.get("offloaded"):
            offloaded.append(x)
        elif key_of(x) in pinned:
            freq.append(x)
        elif i.get("known") and (d is None or d > cold_days) and i.get("region") != "系统":
            cold.append(x)
        elif i.get("known") and (d is None or d > cold_days) and i.get("region") == "系统":
            normal.append(("系统工具", x))
            continue
        elif d is not None and d <= freq_days and preset != "category":
            freq.append(x)
        else:
            normal.append((None, x))
            continue

    # Page 1: widgets + frequent apps
    page1 = sorted(widgets, key=lambda w: -WIDGET_SLOTS.get(w.get("gridSize"), 4))
    free = PAGE_SLOTS - sum(WIDGET_SLOTS.get(w.get("gridSize"), 4) for w in widgets)
    freq.sort(key=sort_key)
    if preset == "category":
        free = 0
    loose, overflow = freq[:max(free, 0)], freq[max(free, 0):]
    page1 += loose

    # Category folders
    groups: dict[str, list] = {}
    for forced, x in normal + [(None, x) for x in overflow]:
        c = forced or info(x).get("category", "其他")
        groups.setdefault(c, []).append(x)
    if preset == "region":
        split: dict[str, list] = {}
        for c, members in groups.items():
            cn = [x for x in members if info(x).get("region") != "海外"]
            os_ = [x for x in members if info(x).get("region") == "海外"]
            if c == "系统工具" or len(cn) < 2 or len(os_) < 2:
                split[c] = members          # too small to split -> keep together
            else:
                split[f"国内·{c}"], split[f"海外·{c}"] = cn, os_
        groups = split

    def folder(name, members):
        members = sorted(members, key=sort_key)
        return {"displayName": name, "listType": "folder",
                "iconLists": [members[i:i + FOLDER_PAGE] for i in range(0, len(members), FOLDER_PAGE)]}

    def order(name):
        base = name.split("·")[-1]
        idx = kb.CATEGORY_ORDER.index(base) if base in kb.CATEGORY_ORDER else 99
        return (idx, name.startswith("海外"))

    folders = [folder(n, m) for n, m in sorted(groups.items(), key=lambda kv: order(kv[0]))]
    if cold:
        folders.append(folder("长期未用", cold))
    if offloaded:
        folders.append(folder("已卸载·可清理", offloaded))

    pages = [dock]
    if preset == "category":
        room = PAGE_SLOTS - sum(WIDGET_SLOTS.get(w.get("gridSize"), 4) for w in widgets)
        page1 += folders[:room]
        folders = folders[room:]
    pages.append(page1)
    for i in range(0, len(folders), PAGE_SLOTS):
        pages.append(folders[i:i + PAGE_SLOTS])
    return [p for p in pages if p or p is dock]


def verify_same_apps(a: list, b: list) -> bool:
    """Safety check: plan must contain exactly the same apps/widgets as the original."""
    def keys(state):
        return sorted(key_of(x) if not is_widget(x) else "W:" + x.get("displayIdentifier", "")
                      for page in state for x in flatten(page))
    return keys(a) == keys(b)


# ---------------------------------------------------------------- view model
def to_view(state: list, catalog: dict) -> list:
    def item(x):
        if is_widget(x):
            return {"type": "widget", "size": x.get("gridSize"), "icon": x.get("containerBundleIdentifier"),
                    "name": x.get("widgetIdentifier")}
        if is_folder(x):
            return {"type": "folder", "name": x.get("displayName") or "文件夹",
                    "pages": [[item(i) for i in p] for p in x.get("iconLists", [])]}
        i = catalog.get(key_of(x), {})
        return {"type": "app", "id": key_of(x), "icon": x.get("bundleIdentifier") or x.get("displayIdentifier"),
                "name": x.get("displayName"), "category": i.get("category"), "region": i.get("region"),
                "lastUsed": i.get("lastUsed"), "sizeMB": i.get("sizeMB"), "offloaded": i.get("offloaded", False)}
    return [[item(x) for x in page] for page in state]


def report(state: list, catalog: dict, cold_days: int = 30) -> dict:
    apps = [catalog[k] for k in catalog]
    off = [a for a in apps if a["offloaded"]]
    cold = [a for a in apps if not a["offloaded"] and a["known"] and a["region"] != "系统"
            and (a["days"] is None or a["days"] > cold_days)]
    cats, regions = {}, {}
    for a in apps:
        if a["offloaded"]:
            continue
        cats[a["category"]] = cats.get(a["category"], 0) + 1
        regions[a["region"]] = regions.get(a["region"], 0) + 1
    folders = [x for page in state for x in page if is_folder(x)]
    return {
        "total": len([a for a in apps if not a["offloaded"]]),
        "pages": len(state) - 1,
        "folders": len(folders),
        "biggestFolder": max((sum(len(p) for p in f["iconLists"]) for f in folders), default=0),
        "categories": dict(sorted(cats.items(), key=lambda kv: -kv[1])),
        "regions": regions,
        "cold": sorted([{"name": a["name"], "lastUsed": a["lastUsed"], "sizeMB": a["sizeMB"]} for a in cold],
                       key=lambda a: -(a["sizeMB"] or 0)),
        "coldMB": round(sum(a["sizeMB"] or 0 for a in cold)),
        "offloaded": sorted([{"name": a["name"], "sizeMB": a["sizeMB"]} for a in off],
                            key=lambda a: -(a["sizeMB"] or 0)),
        "offloadedMB": round(sum(a["sizeMB"] or 0 for a in off)),
        "habits": analyze_habits(state, catalog),
    }
