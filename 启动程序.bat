@echo off
chcp 65001 >nul
set "APP_DIR=%~dp0"
set "PYTHON_EXE=C:\Users\Owner\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

if not exist "%PYTHON_EXE%" (
    echo 未找到 Python：
    echo %PYTHON_EXE%
    echo.
    echo 请安装 Python 3，或修改此文件中的 PYTHON_EXE 路径。
    pause
    exit /b 1
)

"%PYTHON_EXE%" "%APP_DIR%app.py"

if errorlevel 1 (
    echo.
    echo 程序异常退出。
    pause
)
