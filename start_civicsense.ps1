Write-Host "Starting CivicSense AI..." -ForegroundColor Green
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "1) Launching FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; python -m uvicorn main:app --reload --port 8000"

Start-Sleep -Seconds 2

Write-Host "2) Launching React frontend on http://localhost:5173 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm.cmd run dev"

Write-Host "CivicSense AI is starting! Open http://localhost:5173 in your browser." -ForegroundColor Green
