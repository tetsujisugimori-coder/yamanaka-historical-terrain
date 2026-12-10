@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3 -c "import subprocess,sys; sys.exit(subprocess.call([sys.executable,r'serve-r8.py','--no-open','--bind',input('Private IPv4 from ipconfig: ').strip()]))"
goto done
:fallback
python -c "import subprocess,sys; sys.exit(subprocess.call([sys.executable,r'serve-r8.py','--no-open','--bind',input('Private IPv4 from ipconfig: ').strip()]))"
:done
if errorlevel 1 pause
