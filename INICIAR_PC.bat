@echo off
chcp 65001 >nul
title EVA-NEXUS PC
set "ROOT=%~dp0"
set "ROOT=%ROOT:~0,-1%"
set "VENV=%ROOT%\.venv"

echo ================================================
echo    EVA-NEXUS PC - Iniciando...
echo ================================================

if not exist "%ROOT%\.env" (
    copy "%ROOT%\.env.example" "%ROOT%\.env"
    echo [AVISO] Se creo .env desde la plantilla.
    notepad "%ROOT%\.env"
)

if not exist "%VENV%\Scripts\activate.bat" (
    echo [INFO] Creando entorno virtual...
    python -m venv "%VENV%"
)

call "%VENV%\Scripts\activate.bat"
echo [INFO] Instalando/Actualizando dependencias...
pip install -r "%ROOT%\requirements.txt" -q

echo [INFO] Arrancando EVA...
python "%ROOT%\main.py"
pause
