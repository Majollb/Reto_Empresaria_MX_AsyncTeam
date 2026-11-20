@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE="

where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_EXE=python"
    goto found
)

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_EXE=py"
    goto found
)

:notfound
echo [ERROR] No se encontro Python en el sistema.
pause
exit /b 1

:found
"%PYTHON_EXE%" terminal_app.py
pause

