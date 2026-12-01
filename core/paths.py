"""Runtime paths for both source mode and frozen PyInstaller EXE mode."""
import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def bundle_dir() -> Path:
    """Read-only bundled assets directory (e.g., web/)."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """Writable user data directory (backups, icons, usage, settings)."""
    if is_frozen():
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
        d = base / "iTidy"
    else:
        d = Path(__file__).resolve().parent.parent / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d
