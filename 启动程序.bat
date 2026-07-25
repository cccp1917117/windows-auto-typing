@echo off
setlocal
set "PYTHON_EXE=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

if not exist "%PYTHON_EXE%" goto python_missing

"%PYTHON_EXE%" "%~dp0app.py" %*
if errorlevel 1 goto app_failed
exit /b 0

:python_missing
echo Python runtime was not found:
echo %PYTHON_EXE%
echo.
echo Install Python 3 or edit PYTHON_EXE in this file.
pause
exit /b 1

:app_failed
echo.
echo The application exited with an error.
pause
exit /b 1
