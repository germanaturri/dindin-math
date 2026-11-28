@echo off
REM DinDin Math - roda os testes automatizados (pytest) no Windows
title DinDin Math - testes
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Rode primeiro o iniciar_windows.bat uma vez, para criar o ambiente.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pytest -v
pause
