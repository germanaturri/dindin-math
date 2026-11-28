@echo off
REM DinDin Math - inicia o sistema no Windows (duplo clique neste arquivo)
REM Na primeira vez cria o ambiente virtual e instala as dependencias (precisa de internet).
title DinDin Math
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo.
  echo [ERRO] Python nao encontrado.
  echo Instale o Python 3.10 ou mais novo em https://www.python.org/downloads/
  echo e marque a opcao "Add Python to PATH" durante a instalacao.
  echo.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Criando o ambiente virtual .venv ...
  %PY% -m venv .venv
  if errorlevel 1 goto erro
)

echo Conferindo as dependencias ...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto erro

".venv\Scripts\python.exe" run.py %*
pause
exit /b 0

:erro
echo.
echo [ERRO] Nao foi possivel preparar o ambiente. Verifique a conexao com a internet
echo e se o Python e a versao 3.10 ou mais nova.
pause
exit /b 1
