@echo off
chcp 65001 >nul
title Sistema Heuristico de Primos v6.5 - Instalacao, Execucao e Compilacao

:MENU
cls
echo ========================================================================
echo   SISTEMA HEURISTICO DE PRIMOS v6.5 (FULL STACK & RSA AUDIT EDITION)
echo   Autor: Leandro Israel Sarnik
echo ========================================================================
echo.
echo   1. Instalar dependencias (via requirements.txt ou direto)
echo   2. Executar Sistema Interativo (Menu v6.5 + Auditoria RSA)
echo   3. Iniciar Servidor API REST (Porta 5000 - inclui /api/auditar_rsa)
echo   4. Iniciar Mineracao Continua (1024 bits, meta 10 primos)
echo   5. Compilar Executavel Windows (.exe) via PyInstaller
echo   0. Sair
echo.
set /p OP="Escolha uma opcao: "

if "%OP%"=="1" goto INSTALAR
if "%OP%"=="2" goto EXECUTAR
if "%OP%"=="3" goto API
if "%OP%"=="4" goto CONTINUO
if "%OP%"=="5" goto COMPILAR
if "%OP%"=="0" exit /b 0
goto MENU

:INSTALAR
echo.
echo [*] Instalando dependencias opcionais e de compilacao...
python -m pip install --upgrade pip
if exist "requirements.txt" (
    python -m pip install -r requirements.txt
) else (
    python -m pip install matplotlib flask pyinstaller
)
echo.
echo [+] Concluido!
pause
goto MENU

:EXECUTAR
echo.
if not exist "sistema_heuristico_primos-v6.5.py" (
    echo [ERRO] Arquivo sistema_heuristico_primos-v6.5.py nao encontrado nesta pasta!
    pause
    goto MENU
)
python sistema_heuristico_primos-v6.5.py
pause
goto MENU

:API
echo.
if not exist "sistema_heuristico_primos-v6.5.py" (
    echo [ERRO] Arquivo sistema_heuristico_primos-v6.5.py nao encontrado nesta pasta!
    pause
    goto MENU
)
python sistema_heuristico_primos-v6.5.py --api --porta 5000
pause
goto MENU

:CONTINUO
echo.
if not exist "sistema_heuristico_primos-v6.5.py" (
    echo [ERRO] Arquivo sistema_heuristico_primos-v6.5.py nao encontrado nesta pasta!
    pause
    goto MENU
)
python sistema_heuristico_primos-v6.5.py --continuo 1024 --meta 10
pause
goto MENU

:COMPILAR
echo.
echo [*] Compilando sistema_heuristico_primos-v6.5.py com PyInstaller...
if not exist "sistema_heuristico_primos-v6.5.py" (
    echo [ERRO] Arquivo sistema_heuristico_primos-v6.5.py nao encontrado nesta pasta!
    pause
    goto MENU
)
python -m PyInstaller --noconfirm --onedir --console --noupx --name "SistemaHeuristicoPrimos_v6.5" --hidden-import=matplotlib --hidden-import=flask --hidden-import=sqlite3 sistema_heuristico_primos-v6.5.py
echo.
echo [+] Compilacao finalizada! Verifique a pasta dist\SistemaHeuristicoPrimos_v6.5\
pause
goto MENU
