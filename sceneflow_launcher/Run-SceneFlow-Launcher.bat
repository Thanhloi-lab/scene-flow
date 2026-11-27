@echo off
setlocal
cd /d "%~dp0"

where pythonw.exe >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw.exe "%~dp0sceneflow_launcher.py"
    exit /b 0
)

where pyw.exe >nul 2>nul
if %errorlevel%==0 (
    start "" pyw.exe "%~dp0sceneflow_launcher.py"
    exit /b 0
)

where python.exe >nul 2>nul
if %errorlevel%==0 (
    python.exe "%~dp0sceneflow_launcher.py"
    exit /b %errorlevel%
)

py.exe "%~dp0sceneflow_launcher.py"
exit /b %errorlevel%
