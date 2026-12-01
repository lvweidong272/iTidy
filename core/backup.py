"""Layout backups per device.

data/backups/<udid>/original.plist   - first ever snapshot, never overwritten
data/backups/<udid>/history/<id>.plist + index.json - every change
"""
import json
import plistlib
from datetime import datetime
from pathlib import Path

from .paths import data_dir

ROOT = data_dir() / "backups"


def _dir(udid: str) -> Path:
    d = ROOT / udid
    (d / "history").mkdir(parents=True, exist_ok=True)
    return d


def _index(udid: str) -> list:
    f = _dir(udid) / "index.json"
    return json.loads(f.read_text("utf-8")) if f.exists() else []


def _save_index(udid: str, items: list) -> None:
    (_dir(udid) / "index.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), "utf-8")


def ensure_original(udid: str, state: list) -> bool:
    """Save the very first layout. Returns True if newly created."""
    f = _dir(udid) / "original.plist"
    if f.exists():
        return False
    f.write_bytes(plistlib.dumps(state, fmt=plistlib.FMT_BINARY))
    return True


def snapshot(udid: str, state: list, label: str) -> dict:
    bid = datetime.now().strftime("%Y%m%d-%H%M%S")
    (_dir(udid) / "history" / f"{bid}.plist").write_bytes(plistlib.dumps(state, fmt=plistlib.FMT_BINARY))
    entry = {"id": bid, "label": label, "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    items = _index(udid)
    items.insert(0, entry)
    _save_index(udid, items)
    return entry


def list_backups(udid: str) -> list:
    out = []
    orig = _dir(udid) / "original.plist"
    if orig.exists():
        t = datetime.fromtimestamp(orig.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        out.append({"id": "original", "label": "原始桌面（首次连接时保存，永久保留）", "time": t, "original": True})
    return out + _index(udid)


def load(udid: str, bid: str) -> list:
    f = _dir(udid) / ("original.plist" if bid == "original" else f"history/{bid}.plist")
    return plistlib.loads(f.read_bytes())
