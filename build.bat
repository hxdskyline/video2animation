@echo off
chcp 65001 >nul
echo ========================================
echo   视频转 Animation 工具 - 打包脚本
echo ========================================
echo.

cd /d "%~dp0"

set PYTHON=C:\Users\Administrator\AppData\Local\Programs\Python\Python314\python.exe

echo [1/3] 清理旧的构建文件...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"

echo [2/3] 开始打包...
%PYTHON% -m PyInstaller --noconfirm --onefile --console ^
    --name "video2animation" ^
    --add-data "config.json;." ^
    --hidden-import=PIL._tkinter_finder ^
    src\main.py

if %errorlevel% neq 0 (
    echo.
    echo [error] 打包失败！
    pause
    exit /b 1
)

echo.
echo [3/3] 复制必要文件...
if not exist "dist\res" mkdir "dist\res"
if not exist "dist\output" mkdir "dist\output"
if not exist "dist\doc" mkdir "dist\doc"

copy "config.json" "dist\" >nul
copy "doc\deploy.md" "dist\使用说明.md" >nul

echo.
echo ========================================
echo   打包完成！
echo   输出目录: dist\
echo ========================================
echo.
pause
