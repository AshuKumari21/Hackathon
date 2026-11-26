# Starts backend (new window) and frontend (this window)
Set-Location (Split-Path $PSScriptRoot -Parent)
Start-Process powershell -ArgumentList "-NoExit", "-Command", ".\.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000"
Start-Sleep -Seconds 3
npm run dev
