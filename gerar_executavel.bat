@echo off
setlocal
cd /d "%~dp0"

echo Gerando SIRMO.exe com PyInstaller...
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 -m PyInstaller --noconfirm --clean --distpath "%~dp0dist" --workpath "%~dp0build" "%~dp0sirmo.spec"
) else (
    python -m PyInstaller --noconfirm --clean --distpath "%~dp0dist" --workpath "%~dp0build" "%~dp0sirmo.spec"
)

if exist "%~dp0dist\SIRMO.exe" (
    copy /Y "%~dp0dist\SIRMO.exe" "%~dp0SIRMO.exe" >nul
    echo.
    echo Executavel atualizado: %~dp0SIRMO.exe
) else (
    echo.
    echo Falha ao gerar o executavel. Verifique as mensagens acima.
)

pause
