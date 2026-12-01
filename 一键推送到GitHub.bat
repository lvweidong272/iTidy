@echo off
chcp 65001 >nul
title 一键推送 iTidy 到 GitHub
cd /d "%~dp0"

if not exist ".git" (
  git init
  git branch -M main
)

git status -s
echo.
set /p REPO_URL=请输入你的 GitHub 仓库地址 (例如 https://github.com/你的用户名/iTidy.git，已配置直接回车): 
if not "%REPO_URL%"=="" (
  git remote remove origin 2>nul
  git remote add origin "%REPO_URL%"
)

git add .
git commit -m "iTidy by KevinStudio: Windows EXE + env check + gentle layout"
git push -u origin main
echo.
echo 推送完成！打开 GitHub 仓库的 Actions 页面即可自动编译 iTidy.exe 和 iTidy-Setup.exe。
pause
