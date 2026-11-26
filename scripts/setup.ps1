# SwasthyaSaaS one-time setup (Windows PowerShell)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
Write-Host "== SwasthyaSaaS setup ==" -ForegroundColor Cyan

$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) { $pyExe = "py"; $pyArgs = @("-3") } else { $pyExe = "python"; $pyArgs = @() }
& $pyExe @pyArgs --version

if (-not (Test-Path ".venv")) { & $pyExe @pyArgs -m venv .venv }
& .\.venv\Scripts\python -m pip install --upgrade pip
& .\.venv\Scripts\python -m pip install -r requirements.txt

if (-not (Test-Path ".env")) { Copy-Item .env.example .env; Write-Host "Created .env (add GEMINI_API_KEY optionally)" }

npm install

$tess = (Get-Command tesseract -ErrorAction SilentlyContinue) -or (Test-Path "C:\Program Files\Tesseract-OCR\tesseract.exe")
if ($tess) { Write-Host "Tesseract found" -ForegroundColor Green }
else { Write-Host "Tesseract NOT found - install from https://github.com/UB-Mannheim/tesseract/wiki (needed for image OCR)" -ForegroundColor Yellow }

Write-Host "Setup complete. Run: powershell -File scripts/start.ps1" -ForegroundColor Green
