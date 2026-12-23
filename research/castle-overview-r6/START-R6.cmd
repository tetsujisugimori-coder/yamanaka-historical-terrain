@echo off
cd /d "%~dp0"
where py >nul 2>nul || (echo Python 3 launcher is required. & pause & exit /b 1)
py -3 serve-r6.py
pause
