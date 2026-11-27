@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
echo =========================================================================
echo   AUTOMATIZACION Y SOFTWARE DEL BAJIO - Sistema de Tickets
echo =========================================================================

set "PYTHON_EXE="

where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    python --version >nul 2>nul
    if !ERRORLEVEL! EQU 0 (
        set "PYTHON_EXE=python"
        goto found
    )
)

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    py --version >nul 2>nul
    if !ERRORLEVEL! EQU 0 (
        set "PYTHON_EXE=py"
        goto found
    )
)

:notfound
echo [ERROR] No se encontro Python funcional instalado en el sistema.
pause
exit /b 1

:found
"%PYTHON_EXE%" --version >nul 2>nul
if !ERRORLEVEL! NEQ 0 goto notfound

echo Verificando puerto 5000...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5000 " ^| findstr LISTENING') do (
    tasklist /FI "PID eq %%a" /FO CSV /NH | findstr /I "python.exe" >nul 2>nul
    if !ERRORLEVEL! EQU 0 (
        echo Liberando puerto 5000 de sesion Python previa ^(PID %%a^)...
        taskkill /F /PID %%a >nul 2>nul
    ) else (
        echo [AVISO] El puerto 5000 esta ocupado por otro servicio ^(PID %%a, por ejemplo Docker^).
        echo Detenga el servicio que usa el puerto 5000 antes de iniciar el servidor local.
        pause
        exit /b 1
    )
)

echo Ejecutable Python detectado: "%PYTHON_EXE%"
echo Iniciando aplicacion web en http://127.0.0.1:5000 ...
echo Presione CTRL+C para detener el servidor.
echo -------------------------------------------------------------------------
"%PYTHON_EXE%" app.py
pause
