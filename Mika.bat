@echo off
cd /d "%~dp0"
set "MIKA_UNLOCKED="
py -3.15 owner.py
if errorlevel 10 if not errorlevel 11 set "MIKA_UNLOCKED=1"
if exist "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe" start "" "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe"
timeout /t 5 /nobreak >nul
start "Mika" /min py -3.15 mika3d.py
