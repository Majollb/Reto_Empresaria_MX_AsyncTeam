# Script de ejecución para PowerShell
$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "=========================================================================" -ForegroundColor Cyan
Write-Host "  AUTOMATIZACIÓN Y SOFTWARE DEL BAJÍO - Sistema de Tickets" -ForegroundColor White
Write-Host "=========================================================================" -ForegroundColor Cyan

$pythonCandidates = @(
    "python",
    "py"
)

$workingPython = $null

foreach ($cand in $pythonCandidates) {
    if ($cand -like "*\*") {
        if (Test-Path $cand) {
            $workingPython = $cand
            break
        }
    } else {
        if (Get-Command $cand -ErrorAction SilentlyContinue) {
            $testOut = (& $cand --version 2>&1) | Out-String
            if ($LASTEXITCODE -eq 0 -and $testOut -match "Python 3") {
                $workingPython = $cand
                break
            }
        }
    }
}

if (-not $workingPython) {
    Write-Host "[ERROR] No se encontró una instalación funcional de Python en el sistema." -ForegroundColor Red
    exit 1
}

$listeners5000 = Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue
if ($listeners5000) {
    $checkedPids = @{}
    foreach ($conn in $listeners5000) {
        $procId = $conn.OwningProcess
        if ($checkedPids.ContainsKey($procId)) { continue }
        $checkedPids[$procId] = $true
        $proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
        $procName = if ($proc) { $proc.ProcessName } else { "desconocido" }
        if ($procName -match '^python|^py$') {
            Write-Host "Deteniendo instancia Python previa en puerto 5000 (PID $procId)..." -ForegroundColor Yellow
            Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
        } else {
            Write-Host "[ERROR] El puerto 5000 está ocupado por el proceso '$procName' (PID $procId, por ejemplo Docker)." -ForegroundColor Red
            Write-Host "Detenga dicho servicio antes de iniciar el servidor local." -ForegroundColor Yellow
            exit 1
        }
    }
}

Write-Host "Ejecutable Python detectado: $workingPython" -ForegroundColor Gray
Write-Host "Iniciando servidor web en: http://127.0.0.1:5000" -ForegroundColor Green
Write-Host "Presione Ctrl+C en esta ventana para detener el servidor." -ForegroundColor Yellow
Write-Host "-------------------------------------------------------------------------" -ForegroundColor Gray

& $workingPython app.py
