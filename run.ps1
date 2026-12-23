param([switch]$Demo)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (!(Test-Path -LiteralPath '.\.venv\Scripts\python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Cannot create venv' }
}
& .\.venv\Scripts\python.exe -c "from importlib.util import find_spec; import sys; sys.exit(0 if find_spec('fastapi') and find_spec('uvicorn') else 1)"
if ($LASTEXITCODE -ne 0) {
    & .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Cannot install dependencies' }
}
if ($Demo) {
    Write-Host 'CubeRank Demo http://127.0.0.1:8222  |  API http://127.0.0.1:8222/docs'
    & .\.venv\Scripts\python.exe Nhom22_Demo.py
    exit $LASTEXITCODE
}
Write-Host 'CubeRank Live http://127.0.0.1:8221  |  API http://127.0.0.1:8221/docs'
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8221
