$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Se requiere Python 3.12 o posterior.' }
    & '.venv\Scripts\python.exe' -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }
}
if (-not $env:ADMIN_TOKEN) {
    $env:ADMIN_TOKEN = & '.venv\Scripts\python.exe' -c 'import secrets; print(secrets.token_urlsafe(24))'
}
Write-Host 'Abre http://127.0.0.1:8000 y usa esta clave solo durante la demostración:'
Write-Host $env:ADMIN_TOKEN
& '.venv\Scripts\python.exe' -m uvicorn app:create_app --factory --host 127.0.0.1 --port 8000
