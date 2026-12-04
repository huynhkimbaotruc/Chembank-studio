# Đóng gói ChemBank Studio thành bộ cài Windows (1-click).
#   Giao diện (npm run build) -> Backend (PyInstaller) -> Bộ cài (electron-builder: NSIS + Portable)
# Chạy: nháy đúp build_installer_windows.bat, hoặc:  powershell -ExecutionPolicy Bypass -File build_installer.ps1
# Kết quả: desktop\dist\ChemBank-Studio-Setup.exe và desktop\dist\ChemBank-Studio-Portable.exe
# Tùy chọn: -Python <đường dẫn python.exe> (mặc định tự tạo venv-build), -SkipFrontend, -SkipBackend
param(
    [string]$Python = $env:CHEMBANK_BUILD_PYTHON,
    [switch]$SkipFrontend,
    [switch]$SkipBackend
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Started = Get-Date
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:PYTHONUTF8 = '1'

function Step($n, $text) { Write-Host ""; Write-Host "==== [$n/5] $text ====" -ForegroundColor Cyan }
function Fail($text) { Write-Host ""; Write-Host "LOI: $text" -ForegroundColor Red; exit 1 }
function Run($exe, [string[]]$argv, $cwd) {
    Push-Location $cwd
    try {
        & $exe @argv
        if ($LASTEXITCODE -ne 0) { Fail "Lenh that bai (ma $LASTEXITCODE): $exe $($argv -join ' ')" }
    } finally { Pop-Location }
}

# ---------------------------------------------------------------- 1. công cụ
Step 1 'Kiem tra cong cu (Node.js, Python)'
$nodeDirs = @("$env:LOCALAPPDATA\Programs\node-v22.23.5-win-x64", "$env:ProgramFiles\nodejs")
foreach ($d in $nodeDirs) { if ((Test-Path "$d\npm.cmd") -and -not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) { $env:PATH = "$d;$env:PATH" } }
if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) { Fail 'Chua co Node.js (https://nodejs.org, ban LTS).' }
Write-Host "Node $(node --version)"

if (-not $SkipBackend) {
    if (-not $Python) {
        $venv = Join-Path $env:LOCALAPPDATA 'ChemBankStudio\venv-build'
        $Python = Join-Path $venv 'Scripts\python.exe'
        if (-not (Test-Path $Python)) {
            Write-Host "Tao moi truong Python de build: $venv"
            if (Get-Command py.exe -ErrorAction SilentlyContinue) { & py.exe -3 -m venv $venv }
            elseif (Get-Command python.exe -ErrorAction SilentlyContinue) { & python.exe -m venv $venv }
            else { Fail 'Chua co Python 3.10+ (https://www.python.org/downloads/).' }
            if (-not (Test-Path $Python)) { Fail "Khong tao duoc venv tai $venv" }
        }
        Run $Python @('-m', 'pip', 'install', '--disable-pip-version-check', '-q', '-r', 'backend\requirements.txt', 'pyinstaller') $Root
    }
    Write-Host "Python: $Python ($(& $Python --version))"
}

# ---------------------------------------------------------------- 2. giao diện
Step 2 'Build giao dien (React + Vite)'
if ($SkipFrontend) { Write-Host 'Bo qua (-SkipFrontend)' }
else {
    $fe = Join-Path $Root 'frontend'
    $marker = Join-Path $fe 'node_modules\.chembank-platform'
    if (-not (Test-Path $marker) -or ((Get-Content $marker -ErrorAction SilentlyContinue) -ne 'windows')) {
        Run 'npm.cmd' @('install', '--no-audit', '--no-fund') $fe
        Set-Content -Path $marker -Value 'windows' -Encoding ascii
    }
    Run 'npm.cmd' @('run', 'build') $fe
}
if (-not (Test-Path (Join-Path $Root 'frontend\dist\index.html'))) { Fail 'Khong thay frontend\dist\index.html' }

# ---------------------------------------------------------------- 3. backend
Step 3 'Dong goi backend Python (PyInstaller)'
if ($SkipBackend) { Write-Host 'Bo qua (-SkipBackend)' }
else {
    if (-not (Test-Path (Join-Path $Root 'desktop\build\icon.ico'))) { Run $Python @('desktop\tools\make_icon.py') $Root }
    Run $Python @('-m', 'PyInstaller', 'chembank_backend.spec', '--noconfirm', '--distpath', 'build\backend', '--workpath', 'build\pyinstaller', '--log-level', 'WARN') $Root
}
$exe = Join-Path $Root 'build\backend\chembank_backend\chembank_backend.exe'
if (-not (Test-Path $exe)) { Fail "Khong thay $exe" }

# ---------------------------------------------------------------- 4. bộ cài
Step 4 'Dong goi bo cai (Electron + electron-builder)'
$desk = Join-Path $Root 'desktop'
if (-not (Test-Path (Join-Path $desk 'node_modules\electron'))) { Run 'npm.cmd' @('install', '--no-audit', '--no-fund') $desk }
$env:CSC_IDENTITY_AUTO_DISCOVERY = 'false'   # không ký số (xem BUILD_INSTALLER.md)
foreach ($f in 'ChemBank-Studio-Setup.exe', 'ChemBank-Studio-Portable.exe') { Remove-Item (Join-Path $desk "dist\$f") -ErrorAction SilentlyContinue }
Run 'npm.cmd' @('run', 'dist:win') $desk

# ---------------------------------------------------------------- 5. kết quả
Step 5 'Ket qua'
$ok = $true
foreach ($f in 'ChemBank-Studio-Setup.exe', 'ChemBank-Studio-Portable.exe') {
    $p = Join-Path $desk "dist\$f"
    if (Test-Path $p) { Write-Host ("  {0,-32} {1,8:N1} MB" -f $f, ((Get-Item $p).Length / 1MB)) -ForegroundColor Green }
    else { Write-Host "  THIEU: $f" -ForegroundColor Red; $ok = $false }
}
Write-Host "  Thu muc: $desk\dist"
Write-Host ("  Thoi gian: {0:mm\:ss}" -f ((Get-Date) - $Started))
if (-not $ok) { exit 1 }
