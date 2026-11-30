@echo off
setlocal
cd /d "%~dp0"

if exist "%~dp0SIRMO.exe" (
    start "" "%~dp0SIRMO.exe"
    exit /b 0
)

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 sirmo.py
) else (
    python sirmo.py
)

if errorlevel 1 (
    echo.
    echo O SIRMO foi encerrado com erro. Verifique o registro na tela.
    pause
)
