@echo off
chcp 65001 >nul
title iTidy · iPhone 桌面整理大师
cd /d "%~dp0"
python -c "import pymobiledevice3, fastapi, uvicorn" 2>nul || (
  echo 正在安装依赖...
  python -m pip install pymobiledevice3 fastapi uvicorn python-multipart
)
echo 正在启动 iTidy，浏览器会自动打开 http://127.0.0.1:18765
python server.py
pause
