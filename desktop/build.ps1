# Builds dist\Pomodoro.exe in this folder (requires: py -m pip install pyinstaller)
Set-Location $PSScriptRoot
py -m PyInstaller --onefile --windowed --name Pomodoro pomodoro.pyw
