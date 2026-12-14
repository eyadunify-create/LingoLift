@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed.
  echo.
  echo Install Python 3 from https://www.python.org/downloads/
  echo During setup, tick "Add python.exe to PATH".
  echo Then double-click this file again.
  echo.
  pause
  exit /b 1
)

python -c "import PySide6, edge_tts" >nul 2>nul
if errorlevel 1 (
  echo First start: installing the window library and the natural voice.
  echo This needs internet and can take a few minutes.
  echo.
  python -m pip install PySide6-Essentials edge-tts
  if errorlevel 1 (
    echo.
    echo The install did not work. Check your internet connection and try again.
    pause
    exit /b 1
  )
)

start "" pythonw "%~dp0app.py"
if errorlevel 1 python "%~dp0app.py"
exit /b 0
