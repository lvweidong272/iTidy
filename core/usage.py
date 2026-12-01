"""Parse "last used" data exported from Settings > General > iPhone Storage.

Accepts a markdown table such as:
| 序号 | 应用名称 | 占用储存空间 | 上次使用时间 | 应用类型 |
and returns {normalized_name: {"name", "days", "size_mb", "raw"}}.
days: 0=today, 1=yesterday, ... None = 无记录 / never used.
"""
import re
from datetime import date, datetime


def norm(name: str) -> str:
    s = (name or "").lower()
    s = s.replace("’", "'").replace("（", "(").replace("）", ")")
    return re.sub(r"[\s·•'\"()（）\-_.]", "", s)


def parse_size_mb(text: str) -> float | None:
    m = re.match(r"\s*([\d.]+)\s*(GB|MB|KB|G|M|K)", text or "", re.I)
    if not m:
        return None
    v, u = float(m.group(1)), m.group(2).upper()
    return v * 1024 if u.startswith("G") else v / 1024 if u.startswith("K") else v


def parse_days(text: str, today: date) -> int | None:
    t = (text or "").strip()
    if t in ("今天", "Today"):
        return 0
    if t in ("昨天", "Yesterday"):
        return 1
    if t in ("前天",):
        return 2
    m = re.search(r"(\d{4})[/\-.年](\d{1,2})[/\-.月](\d{1,2})", t)
    if m:
        d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return max(0, (today - d).days)
    return None  # 无记录 / 从未使用


def parse_usage_markdown(text: str, today: date | None = None) -> dict:
    today = today or datetime.now().date()
    result = {}
    header = None
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            header = None if not line else header
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        if any("名称" in c or "应用" == c for c in cells) and header is None:
            header = cells
            continue
        if not header:
            continue
        row = dict(zip(header, cells))
        name = next((row[k] for k in row if "名称" in k), None)
        if not name:
            continue
        last = next((row[k] for k in row if "上次" in k or "使用" in k), None)
        size = next((row[k] for k in row if "空间" in k or "占用" in k), None)
        if last is None:  # offloaded section (no last-used column)
            result[norm(name)] = {"name": name, "days": None, "size_mb": parse_size_mb(size),
                                  "raw": "已卸载", "offloaded": True}
            continue
        result[norm(name)] = {"name": name, "days": parse_days(last, today),
                              "size_mb": parse_size_mb(size), "raw": last, "offloaded": False}
    return result
