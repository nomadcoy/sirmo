@echo off
setlocal
cd /d "%~dp0"

echo Instalando/atualizando as dependencias do SIRMO...
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 -m pip install --upgrade pip
    py -3 -m pip install -r requirements.txt
) else (
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
)

echo.
echo Concluido. Pressione uma tecla para sair.
pause
