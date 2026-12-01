# iTidy · iPhone 桌面整理大师

> **by KevinStudio** · Windows 端免越狱、可视化一键整理 iPhone 桌面，支持永久原始备份与秒级还原。

## 核心亮点

- **🧠 桌面习惯诊断 & 微创整理**：自动读懂你现有的分屏逻辑（系统页 / 生活页 / 娱乐页），保留你顺手的位置和小组件，**只拆解塞爆的无名杂物箱**，不把不想删的 App 扔进「冷宫」垃圾箱。
- **🛡 两层安全备份**：首次连接自动锁定保存 **⭐ 原始桌面**（永不覆盖），每次写入前再存历史快照，不满意随时一键退回。
- **🛠 启动前环境自检与一键引导**：自动检测电脑是否安装苹果官方 USB 驱动（`Apple Mobile Device Service` / `Apple Devices` / `iTunes`），未安装时提供一键跳转微软商店或下载 64 位 iTunes 的引导。
- **📱 1:1 实时预览**：在电脑浏览器里还原真实 iPhone 图标、文件夹与小组件，支持点击固定常用 App 到首页，满意后再写入。

## 直接使用（Windows 用户）

1. 前往本仓库的 **Releases** 或 **Actions → Artifacts** 下载：
   - **`iTidy-Setup.exe`**（标准 Windows 安装包，安装前自动检测苹果驱动，带桌面快捷方式）
   - 或 **`iTidy.exe`**（单文件绿色版，双击即用）
2. 如果尚未安装苹果驱动，按软件内引导安装 **Apple Devices**（微软商店免费）或 **iTunes**（官网 64 位版）。
3. 数据线连接 iPhone，解锁手机并点「信任此电脑」，即可开始整理。

## 源码运行 / 本地打包

```powershell
pip install -r requirements.txt
python server.py          # 源码运行
python build_exe.py       # 本地打包单文件 dist/iTidy.exe
```

## 隐私说明

所有操作均在本地电脑完成，原始备份与图标仅保存在本机（`%LOCALAPPDATA%\iTidy`），不会上传任何个人数据。
