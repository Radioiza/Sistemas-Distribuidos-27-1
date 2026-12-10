@echo off
setlocal
cd /d "%~dp0"
set "F4_PY=%LOCALAPPDATA%\EnlaceCorto\F4\venv\Scripts\python.exe"
if not exist "%F4_PY%" (
    echo Prepara Python y PostgreSQL siguiendo el README de esta carpeta.
    pause
    exit /b 1
)
"%F4_PY%" lab.py presentar
if errorlevel 1 pause
