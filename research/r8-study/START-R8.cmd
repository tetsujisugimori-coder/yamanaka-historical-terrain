@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python "%~dp0serve-r8.py"
) else (
  py -3 "%~dp0serve-r8.py"
)
if errorlevel 1 pause
