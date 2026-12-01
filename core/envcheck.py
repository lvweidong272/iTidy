"""Windows environment checker for iPhone USB connectivity (iTunes / Apple Devices)."""
import os
import socket
import subprocess
import webbrowser

MS_STORE_APPLE_DEVICES = "ms-windows-store://pdp/?ProductId=9NP83LWLPZ9K"
ITUNES_WIN64_URL = "https://www.apple.com/itunes/download/win64"


def _port_open(host: str, port: int, timeout: float = 0.4) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _query_apple_service() -> tuple[bool, bool, str]:
    """Return (installed, running, raw_state) for Apple Mobile Device Service."""
    if os.name != "nt":
        return True, True, "NON_WINDOWS"
    for svc in ("Apple Mobile Device Service", "AMDS"):
        try:
            r = subprocess.run(
                ["sc", "query", svc],
                capture_output=True, text=True, timeout=4,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            out = (r.stdout or "") + (r.stderr or "")
            if r.returncode == 0:
                running = "RUNNING" in out.upper()
                return True, running, "RUNNING" if running else "STOPPED"
        except Exception:
            pass
    return False, False, "NOT_INSTALLED"


def check_env() -> dict:
    installed, running, state = _query_apple_service()
    usbmux_open = _port_open("127.0.0.1", 27015)
    ready = running or usbmux_open
    if ready:
        msg = "已检测到苹果设备驱动服务且正在运行，可以直接连接 iPhone。"
    elif installed:
        msg = "已安装苹果设备驱动，但「Apple Mobile Device Service」服务未启动。"
    else:
        msg = "未检测到苹果设备驱动（iTunes 或 Apple Devices），安装后即可识别 iPhone。"
    return {
        "ready": ready,
        "serviceInstalled": installed,
        "serviceRunning": running,
        "usbmuxPortOpen": usbmux_open,
        "state": state,
        "message": msg,
        "links": {
            "msstore": MS_STORE_APPLE_DEVICES,
            "itunes": ITUNES_WIN64_URL,
        },
    }


def run_action(action: str) -> dict:
    if action == "msstore":
        os.startfile(MS_STORE_APPLE_DEVICES) if os.name == "nt" else webbrowser.open(MS_STORE_APPLE_DEVICES)
        return {"ok": True, "message": "已为你打开微软商店「Apple Devices」页面，点击安装即可。"}
    if action == "itunes":
        webbrowser.open(ITUNES_WIN64_URL)
        return {"ok": True, "message": "已为你打开苹果官方 64 位 iTunes 下载页面。"}
    if action == "start_service":
        if os.name == "nt":
            subprocess.Popen(
                ["powershell", "-Command", 'Start-Process net -ArgumentList \'start "Apple Mobile Device Service"\' -Verb RunAs'],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        return {"ok": True, "message": "已请求启动 Apple Mobile Device Service，请在弹出的权限窗口点「是」，稍后点重新检测。"}
    return {"ok": False, "message": f"未知操作: {action}"}
