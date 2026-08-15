@echo off
title MAGNUS Setup
color 0B
cls

echo ===============================================================================
echo.
echo    __  __    _    ____ _   _ _   _ ____  
echo   ^|  \/  ^|  / \  / ___^| \ ^| ^| ^| ^| / ___^| 
echo   ^| ^|\/^| ^| / _ \^| ^|  _^|  \^| ^| ^| ^| \___ \ 
echo   ^| ^|  ^| ^|/ ___ \ ^|_^| ^| ^|\  ^| ^|_^| ^|___) ^|
echo   ^|_^|  ^|_/_/   \_\____^|_^| \_^|\___/^|____/ 
echo.
echo              AUTOMATED SYSTEM INSTALLATION AND SETUP
echo.
echo ===============================================================================
echo.

cd /d "%~dp0"

echo [1/4] Verifying Python installation...
where python >nul 2>nul
if %errorlevel% neq 0 (
    color 0C
    echo [ERROR] Python is not installed or not in your system PATH.
    echo Please download and install Python from: https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)
echo [+] Python is installed.

echo.
echo [2/4] Installing and verifying dependencies...
python -m pip install -r requirements.txt --quiet
echo [+] Dependencies are ready.

echo.
echo [3/4] Creating 1-Click Desktop Shortcut...
python setup_shortcut.py

echo.
echo [4/4] Verifying assistant health...
python -c "import app.config, agent.hermes_agent, models.model_router; print('[+] MAGNUS Core is fully operational.')"

echo.
echo ===============================================================================
echo                 SETUP COMPLETE! MAGNUS IS READY TO USE
echo ===============================================================================
echo.
echo [*] You can start MAGNUS at any time by double-clicking 'MAGNUS AI' on your Desktop.
echo.
set /p LAUNCH="Do you want to launch MAGNUS right now? (Y/N, default Y): "
if /i "%LAUNCH%"=="" set LAUNCH=Y
if /i "%LAUNCH%"=="Y" (
    echo.
    echo [*] Starting MAGNUS...
    start "" "start.bat"
    exit /b 0
)

pause
