@echo off
echo ============================================
echo   Dental Lead Gen Agent
echo ============================================
echo.
echo Starting server...
echo Opening browser at http://localhost:8501
echo.
echo Press Ctrl+C to stop
echo ============================================
cd /d "%~dp0"
python -m streamlit run app.py --server.port 8501