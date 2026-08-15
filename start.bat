@echo off
title MAGNUS — Intelligent Voice Assistant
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
echo           INTELLIGENT VOICE COMPUTER ASSISTANT
echo               Powered by Hermes Agent OS
echo.
echo ===============================================================================
echo.

cd /d "%~dp0"

where python >nul 2>nul
if %errorlevel% neq 0 (
    color 0C
    echo [ERROR] Python was not found in your system PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo [*] Starting MAGNUS backend...
echo [*] Opening Cyber HUD in your browser at http://127.0.0.1:8765
echo.

python run.py

if %errorlevel% neq 0 (
    echo.
    echo [!] MAGNUS stopped with code %errorlevel%.
    pause
)
