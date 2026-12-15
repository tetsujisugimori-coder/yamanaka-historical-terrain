@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist "Landscape\index.html" goto missing
py -3 --version >nul 2>&1
if not errorlevel 1 (
  py -3 serve-r14.py
  if errorlevel 1 pause
  exit /b
)
where python >nul 2>&1
if not errorlevel 1 (
  python serve-r14.py
  if errorlevel 1 pause
  exit /b
)
echo Python 3 was not found. Opening the no-JavaScript edition. Full 3D needs Python 3.
start "" "%CD%\R14-Yamanaka-Static.html"
pause
exit /b
:missing
echo Extract the entire ZIP into a new folder first.
pause
exit /b 1
