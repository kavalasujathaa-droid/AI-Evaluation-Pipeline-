@echo off
setlocal
cd /d "%~dp0"
title AI Evaluation Pipeline - Setup

echo ==================================================
echo   AI Evaluation Pipeline - Windows Setup
echo ==================================================

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python was not found in PATH.
    echo Please install Python 3.11 from https://www.python.org/downloads/
    pause
    exit /b 1
)

python --version

if not exist ".venv" (
    echo [1/4] Creating virtual environment (.venv)...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [1/4] Virtual environment (.venv) already exists.
)

echo [2/4] Activating virtual environment...
call .venv\Scripts\activate.bat

echo [3/4] Upgrading pip and installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Dependency installation failed.
    pause
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        copy .env.example .env >nul
        echo [4/4] Created .env from .env.example. Add free-tier keys if desired.
    )
) else (
    echo [4/4] .env file already exists.
)

echo.
echo Setup complete! Run "run.bat" to launch the dashboard.
pause
