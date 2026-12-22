@echo off
cd /d "%~dp0"
if not exist .venv (
  python -m venv .venv || py -m venv .venv
)
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m database.seed || exit /b 1
start "" http://127.0.0.1:5000
.venv\Scripts\python.exe run.py
pause
