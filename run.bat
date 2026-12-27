@echo off
setlocal
cd /d "%~dp0"
title AI Evaluation Pipeline

if not exist ".venv\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found. Please run setup.bat first.
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat
echo Starting AI Evaluation Pipeline (Streamlit)...
echo Open http://localhost:8501 in your browser if it does not open automatically.
echo Press Ctrl+C in this window to stop the server.
streamlit run app.py --browser.gatherUsageStats=false
