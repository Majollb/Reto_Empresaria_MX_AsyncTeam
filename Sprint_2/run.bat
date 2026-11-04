@echo off
setlocal
cd /d "%~dp0"
echo =========================================================================
echo   AUTOMATIZACION Y SOFTWARE DEL BAJIO - Sistema de Tickets
echo =========================================================================

set "PYTHON_EXE="

where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_EXE=python"
    "%PYTHON_EXE%" --version >nul 2>nul
    if not errorlevel 1 goto found
    set "PYTHON_EXE="
)

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_EXE=py"
    "%PYTHON_EXE%" --version >nul 2>nul
    if not errorlevel 1 goto found
    set "PYTHON_EXE="
)

:notfound
echo [ERROR] No se encontro Python instalado en el sistema.
pause
exit /b 1

:found
echo Verificando puerto 5000...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5000 " ^| findstr LISTENING') do (
    for /f "tokens=1 delims=," %%b in ('tasklist /FI "PID eq %%a" /FO CSV /NH') do (
        if /I "%%~b"=="python.exe" (
            echo Liberando puerto 5000 ocupado por python.exe ^(PID %%a^)...
            taskkill /F /PID %%a >nul 2>nul
        ) else (
            echo [ADVERTENCIA] El puerto 5000 esta ocupado por otro servicio ^(%%~b, PID %%a^). Detengalo antes de continuar.
            exit /b 1
        )
    )
)
echo Ejecutable Python detectado: "%PYTHON_EXE%"
echo Iniciando aplicacion web en http://127.0.0.1:5000 ...
echo Presione CTRL+C para detener el servidor.
echo -------------------------------------------------------------------------
"%PYTHON_EXE%" app.py
pause
