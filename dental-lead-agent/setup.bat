@echo off
setlocal enabledelayedexpansion

echo ================================================
echo   Dental Lead Gen Agent - Setup
echo ================================================
echo.

REM Check if .env exists
if not exist ".env" (
    echo Creating .env from template...
    copy .env.template .env
    echo Please edit .env with your API keys!
    echo.
    pause
    exit /b 1
)

echo [1/3] Checking Python dependencies...
python -c "import pandas; import requests; import beautifulsoup4; import groq; import streamlit" 2>nul
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
)

echo [2/3] Validating environment...
python production_check.py
if errorlevel 1 (
    echo.
    echo Environment check failed. Please fix the errors above.
    pause
    exit /b 1
)

echo [3/3] Starting application...
echo.
echo Opening http://localhost:8501
echo.
echo Press Ctrl+C to stop the server
echo ================================================

python -m streamlit run app.py --server.port 8501 --server.headless true

pause