@echo off
rem Doble clic para preparar DreamLite Studio en Windows (una sola vez, con internet).
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0preparar.ps1"
pause
