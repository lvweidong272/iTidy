"""iPhone access via pymobiledevice3 (USB, through Apple Mobile Device Service)."""
import asyncio
from pathlib import Path

from pymobiledevice3.lockdown import create_using_usbmux
from pymobiledevice3.services.installation_proxy import InstallationProxyService
from pymobiledevice3.services.springboard import SpringBoardServicesService

from .paths import data_dir

ICON_DIR = data_dir() / "icons"

PRODUCT_NAMES = {
    "iPhone18,1": "iPhone 17 Pro", "iPhone18,2": "iPhone 17 Pro Max", "iPhone18,3": "iPhone 17",
    "iPhone18,4": "iPhone Air", "iPhone17,1": "iPhone 16 Pro", "iPhone17,2": "iPhone 16 Pro Max",
    "iPhone17,3": "iPhone 16", "iPhone17,4": "iPhone 16 Plus", "iPhone17,5": "iPhone 16e",
    "iPhone16,1": "iPhone 15 Pro", "iPhone16,2": "iPhone 15 Pro Max", "iPhone15,4": "iPhone 15",
    "iPhone15,5": "iPhone 15 Plus", "iPhone15,2": "iPhone 14 Pro", "iPhone15,3": "iPhone 14 Pro Max",
}

_lock = asyncio.Lock()


async def _lockdown():
    return await create_using_usbmux()


async def device_info() -> dict:
    async with _lock:
        ld = await _lockdown()
        v = ld.all_values
        pt = v.get("ProductType", "")
        return {
            "udid": v.get("UniqueDeviceID"), "name": v.get("DeviceName"),
            "model": PRODUCT_NAMES.get(pt, pt), "productType": pt, "ios": v.get("ProductVersion"),
        }


async def read_all(fetch_icons: bool = True) -> dict:
    """Read icon state + installed apps (+ cache icons). Returns raw objects."""
    async with _lock:
        ld = await _lockdown()
        sb = SpringBoardServicesService(lockdown=ld)
        state = await sb.get_icon_state()
        apps = await InstallationProxyService(lockdown=ld).get_apps(application_type="Any")
        if fetch_icons:
            ICON_DIR.mkdir(parents=True, exist_ok=True)
            for bid in _all_icon_ids(state):
                f = ICON_DIR / f"{bid}.png"
                if f.exists():
                    continue
                try:
                    f.write_bytes(await sb.get_icon_pngdata(bid))
                except Exception:
                    pass
        return {"state": state, "apps": apps, "udid": ld.all_values.get("UniqueDeviceID")}


async def write_state(state: list) -> list:
    async with _lock:
        ld = await _lockdown()
        sb = SpringBoardServicesService(lockdown=ld)
        await sb.set_icon_state(state)
        await asyncio.sleep(2)
        return await sb.get_icon_state()


def _all_icon_ids(state):
    ids = []

    def walk(items):
        for x in items:
            if x.get("listType") == "folder":
                for p in x.get("iconLists", []):
                    walk(p)
            elif x.get("elementType") == "widget":
                if x.get("containerBundleIdentifier"):
                    ids.append(x["containerBundleIdentifier"])
            else:
                b = x.get("bundleIdentifier") or x.get("displayIdentifier")
                if b:
                    ids.append(b)

    for page in state:
        walk(page)
    return list(dict.fromkeys(ids))
