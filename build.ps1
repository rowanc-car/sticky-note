# Builds a standalone "dist\Sticky Note.exe" with PyInstaller.
# One-time setup: python -m pip install -r requirements-dev.txt
Set-Location $PSScriptRoot
python -m PyInstaller --onefile --windowed --icon sticky.ico --name "Sticky Note" sticky.pyw
