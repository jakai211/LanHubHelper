$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
& "$PSScriptRoot\backend\.venv\Scripts\python.exe" "$PSScriptRoot\run.py"
