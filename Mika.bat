@echo off
cd /d "%~dp0"
if exist "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe" start "" "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe"
timeout /t 5 /nobreak >nul
start "Mika" /min py -3.15 mika3d.py
