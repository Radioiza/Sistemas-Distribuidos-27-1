@echo off
setlocal
cd /d "%~dp0"
set "F3_PY=%LOCALAPPDATA%\EnlaceCorto\F3\venv\Scripts\python.exe"
if not exist "%F3_PY%" (
    echo Prepara Python y PostgreSQL siguiendo el README de esta carpeta.
    pause
    exit /b 1
)
"%F3_PY%" lab.py presentar
if errorlevel 1 pause
