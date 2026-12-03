@echo off
rem Doble clic para abrir DreamLite Studio. Funciona sin internet.
cd /d "%~dp0"
set HF_HUB_OFFLINE=1
set TRANSFORMERS_OFFLINE=1
set HF_HUB_DISABLE_TELEMETRY=1
set PYTHONIOENCODING=utf-8
if not exist ".venv\Scripts\python.exe" (
  echo Primero ejecuta preparar.bat
  pause
  exit /b 1
)
if "%PORT%"=="" set PORT=8791
start "" http://127.0.0.1:%PORT%
".venv\Scripts\python.exe" server.py
pause
