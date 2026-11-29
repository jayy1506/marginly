@echo off
title Marginly Backend Service (FastAPI)
cd /d "%~dp0backend"
echo Starting Marginly Backend on http://127.0.0.1:8000 ...
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pause
