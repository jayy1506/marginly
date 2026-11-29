@echo off
title Marginly Full-Stack Dev Launcher
echo ==============================================
echo   Marginly Academic Editorial Platform
echo   Launching Backend and Frontend Dev Servers
echo ==============================================
start "Marginly Backend" cmd /k "cd /d ""%~dp0backend"" && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
timeout /t 2 /nobreak >nul
start "Marginly Frontend" cmd /k "cd /d ""%~dp0frontend"" && npm run dev"
echo Both servers started!
echo Frontend: http://localhost:5173
echo Backend API: http://127.0.0.1:8000/api/v1/docs
pause
