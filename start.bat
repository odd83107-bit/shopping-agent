@echo off
echo ========================================
echo   Shopping AI Agent - מתחיל...
echo ========================================
cd /d "%~dp0"
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
pause
