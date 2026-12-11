$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $py)) { throw 'Run setup.ps1 first' }
Start-Process powershell -WorkingDirectory $PSScriptRoot -ArgumentList '-NoExit','-Command',"& '$py' -m mcp_server.server"
Start-Sleep -Seconds 4
Start-Process powershell -WorkingDirectory $PSScriptRoot -ArgumentList '-NoExit','-Command',"& '$py' -m uvicorn app.main:app --port 8000"
Start-Sleep -Seconds 5
& $py -m streamlit run frontend/streamlit_app.py
