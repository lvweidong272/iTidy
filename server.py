"""iTidy · iPhone 桌面整理大师 — local web server.

Run:  python server.py   then open http://127.0.0.1:8765
"""
import json
import socket
import threading
import time
import webbrowser

import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from core import backup, device, envcheck, planner
from core.paths import bundle_dir, data_dir
from core.usage import parse_usage_markdown

WEB_DIR = bundle_dir() / "web"
DATA = data_dir()
USAGE_FILE = DATA / "usage.md"
SETTINGS_FILE = DATA / "settings.json"

app = FastAPI(title="iTidy")
S: dict = {}  # session: udid, state, apps, catalog, plan


def settings() -> dict:
    return json.loads(SETTINGS_FILE.read_text("utf-8")) if SETTINGS_FILE.exists() else {"pinned": []}


def save_settings(s: dict) -> None:
    SETTINGS_FILE.write_text(json.dumps(s, ensure_ascii=False, indent=2), "utf-8")


def usage() -> dict:
    return parse_usage_markdown(USAGE_FILE.read_text("utf-8")) if USAGE_FILE.exists() else {}


def need_loaded():
    if "state" not in S:
        raise HTTPException(400, "请先读取手机")


class PlanReq(BaseModel):
    preset: str = "gentle"
    coldDays: int = 30


class RestoreReq(BaseModel):
    id: str


class PinReq(BaseModel):
    id: str


class EnvActionReq(BaseModel):
    action: str


@app.get("/api/env")
async def api_env(mock: str = ""):
    if mock == "missing":
        return {
            "ready": False, "serviceInstalled": False, "serviceRunning": False, "usbmuxPortOpen": False,
            "state": "NOT_INSTALLED",
            "message": "【模拟测试】未检测到苹果设备驱动（iTunes 或 Apple Devices），安装后即可识别 iPhone。",
            "links": {"msstore": envcheck.MS_STORE_APPLE_DEVICES, "itunes": envcheck.ITUNES_WIN64_URL},
        }
    if mock == "stopped":
        return {
            "ready": False, "serviceInstalled": True, "serviceRunning": False, "usbmuxPortOpen": False,
            "state": "STOPPED",
            "message": "【模拟测试】已安装苹果设备驱动，但「Apple Mobile Device Service」服务未启动。",
            "links": {"msstore": envcheck.MS_STORE_APPLE_DEVICES, "itunes": envcheck.ITUNES_WIN64_URL},
        }
    return envcheck.check_env()


@app.post("/api/env/action")
async def api_env_action(req: EnvActionReq):
    return envcheck.run_action(req.action)


@app.get("/api/device")
async def api_device():
    try:
        return await device.device_info()
    except Exception as e:
        raise HTTPException(503, f"未检测到 iPhone：请用数据线连接、解锁并点「信任」。({type(e).__name__})")


@app.post("/api/load")
async def api_load():
    try:
        data = await device.read_all()
    except Exception as e:
        raise HTTPException(503, f"读取失败：{e}")
    S.update(udid=data["udid"], state=data["state"], apps=data["apps"])
    created = backup.ensure_original(S["udid"], S["state"])
    S["catalog"] = planner.build_catalog(S["state"], S["apps"], usage())
    S.pop("plan", None)
    return {
        "originalSaved": created,
        "current": planner.to_view(S["state"], S["catalog"]),
        "report": planner.report(S["state"], S["catalog"]),
        "usageLoaded": USAGE_FILE.exists(),
        "pinned": settings()["pinned"],
    }


@app.post("/api/plan")
async def api_plan(req: PlanReq):
    need_loaded()
    p = planner.plan(S["state"], S["catalog"], req.preset, req.coldDays, pinned=settings()["pinned"])
    if not planner.verify_same_apps(S["state"], p):
        raise HTTPException(500, "安全校验失败：方案与当前桌面的 App 不一致，已拒绝。")
    S["plan"] = p
    return {"proposed": planner.to_view(p, S["catalog"]), "report": planner.report(S["state"], S["catalog"], req.coldDays)}


@app.post("/api/apply")
async def api_apply():
    need_loaded()
    if "plan" not in S:
        raise HTTPException(400, "请先生成整理方案")
    snap = backup.snapshot(S["udid"], S["state"], "整理前自动备份")
    after = await device.write_state(S["plan"])
    ok = planner.verify_same_apps(S["plan"], after)
    S["state"] = after
    S.pop("plan", None)
    return {"ok": ok, "backup": snap, "current": planner.to_view(after, S["catalog"])}


@app.get("/api/backups")
async def api_backups():
    need_loaded()
    return backup.list_backups(S["udid"])


@app.post("/api/restore")
async def api_restore(req: RestoreReq):
    need_loaded()
    target = backup.load(S["udid"], req.id)
    backup.snapshot(S["udid"], S["state"], "还原前自动备份")
    after = await device.write_state(target)
    S["state"] = after
    S.pop("plan", None)
    return {"ok": True, "current": planner.to_view(after, S["catalog"])}


@app.post("/api/pin")
async def api_pin(req: PinReq):
    s = settings()
    s["pinned"].remove(req.id) if req.id in s["pinned"] else s["pinned"].append(req.id)
    save_settings(s)
    return {"pinned": s["pinned"]}


@app.post("/api/usage")
async def api_usage(file: UploadFile):
    text = (await file.read()).decode("utf-8-sig", errors="ignore")
    rows = parse_usage_markdown(text)
    if not rows:
        raise HTTPException(400, "没有识别到「应用名称 / 上次使用时间」表格")
    USAGE_FILE.write_text(text, "utf-8")
    if "state" in S:
        S["catalog"] = planner.build_catalog(S["state"], S["apps"], rows)
    return {"rows": len(rows)}


@app.get("/icons/{bid}.png")
async def icon(bid: str):
    f = device.ICON_DIR / f"{bid}.png"
    if f.exists():
        return FileResponse(f, headers={"Cache-Control": "max-age=86400"})
    return Response(status_code=404)


@app.get("/")
async def index():
    return FileResponse(WEB_DIR / "index.html", headers={"Cache-Control": "no-store"})


app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")


def _pick_port(start: int = 18765) -> int:
    for p in range(start, start + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    return start


if __name__ == "__main__":
    port = _pick_port(18765)
    url = f"http://127.0.0.1:{port}"
    print(f"iTidy 已启动: {url}")
    print("使用完毕后直接关闭此窗口即可退出。")
    threading.Thread(target=lambda: (time.sleep(0.9), webbrowser.open(url)), daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
