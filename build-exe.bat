@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo  LingoLift - build a Windows exe
echo ============================================
echo.
echo The first build takes 5 to 15 minutes.
echo The window can look frozen for a long time. That is normal.
echo Do not close the window. Leave it until it says "Step 3 of 3".
echo.
echo While you wait, LingoLift.bat already starts the app. Use it now.
echo.
pause

where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed.
  echo Install Python 3 from https://www.python.org/downloads/
  echo During setup, tick "Add python.exe to PATH".
  echo Then double-click this file again.
  echo.
  pause
  exit /b 1
)

if not exist "assets\icon.ico" (
  echo The file assets\icon.ico is missing. The exe needs it for the icon.
  echo Unpack the zip again and keep the folder assets next to this file.
  pause
  exit /b 1
)

set START_TIME=%time%

echo Step 1 of 3: installing the needed packages. This needs internet.
echo This part is the slowest on the first run.
echo.
python -m pip install --upgrade pip
python -m pip install "PySide6-Essentials" pyinstaller edge-tts
if errorlevel 1 (
  echo.
  echo The install did not work. Check your internet connection and try again.
  pause
  exit /b 1
)

echo.
echo Step 2 of 3: building the exe. The lines below are the build working.
echo A long wait with no new line is normal.
echo.
python -m PyInstaller --noconfirm --onefile --windowed ^
  --name LingoLift ^
  --icon assets\icon.ico ^
  --add-data "assets\icon.ico;assets" ^
  --version-file version_info.txt ^
  --hidden-import winsound ^
  --hidden-import edge_tts ^
  --collect-submodules edge_tts ^
  app.py
if errorlevel 1 (
  echo.
  echo The build failed. Send the text above to get help.
  pause
  exit /b 1
)

echo.
echo Step 3 of 3: done.
echo Started at %START_TIME%   Ended at %time%
echo.
if exist "dist\LingoLift.exe" (
  echo Your app is here:  dist\LingoLift.exe
  for %%A in ("dist\LingoLift.exe") do echo Size: %%~zA bytes
  echo You can copy that one file to any Windows PC. Python is not needed there.
  echo.
  choice /c YN /m "Open the folder with the exe now"
  if errorlevel 2 goto end
  explorer "%~dp0dist"
)
:end
echo.
pause
