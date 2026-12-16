$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
& .\.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm --onefile --windowed --name "EML Reader" --icon reader.ico --exclude-module numpy reader.py
exit $LASTEXITCODE
