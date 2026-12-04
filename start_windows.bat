@echo off
REM ==========================================================================
REM  ChemBank Studio - khoi chay 1-click tren Windows
REM  - Python venv dat NGOAI thu muc du an (%LOCALAPPDATA%\ChemBankStudio)
REM    de OneDrive khong dong bo hang nghin file va khong xung dot voi macOS.
REM  - Tu build lai giao dien neu ma nguon frontend moi hon ban build.
REM  - Mo trinh duyet tai http://127.0.0.1:8765
REM ==========================================================================
setlocal
cd /d "%~dp0"
title ChemBank Studio

if "%CHEMBANK_PORT%"=="" set "CHEMBANK_PORT=8765"
set "APPDIR=%LOCALAPPDATA%\ChemBankStudio"
set "VENV=%APPDIR%\venv-win"
set "PY="

echo.
echo  ==========================================
echo    ChemBank Studio - dang khoi dong...
echo  ==========================================
echo.

REM ---------- 1. Tim Python 3.10+
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( where python >nul 2>nul && set "PY=python" )
if not defined PY goto :no_python
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"
if errorlevel 1 goto :old_python

REM ---------- 2. Tao moi truong ao + cai thu vien
if not exist "%VENV%\Scripts\python.exe" (
    echo [1/3] Tao moi truong Python tai %VENV% ...
    if not exist "%APPDIR%" mkdir "%APPDIR%"
    %PY% -m venv "%VENV%"
    if errorlevel 1 goto :fail
)
fc /b "backend\requirements.txt" "%VENV%\requirements.installed" >nul 2>nul
if errorlevel 1 (
    echo [1/3] Cai dat thu vien Python...
    "%VENV%\Scripts\python.exe" -m pip install --disable-pip-version-check -q --upgrade pip
    "%VENV%\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r backend\requirements.txt
    if errorlevel 1 goto :fail
    copy /y "backend\requirements.txt" "%VENV%\requirements.installed" >nul
) else (
    echo [1/3] Thu vien Python: OK
)

REM ---------- 3. Build giao dien (neu can)
call :need_build
if errorlevel 1 (
    where npm >nul 2>nul
    if errorlevel 1 (
        if exist "frontend\dist\index.html" (
            echo [2/3] Khong tim thay Node.js - dung ban giao dien da build san.
            goto :run
        )
        goto :no_node
    )
    echo [2/3] Build giao dien React...
    pushd frontend
    call :ensure_node_modules
    if errorlevel 1 ( popd & goto :fail )
    call npm run build
    if errorlevel 1 ( popd & goto :fail )
    popd
) else (
    echo [2/3] Giao dien: da build moi nhat
)

:run
echo [3/3] Chay may chu tai http://127.0.0.1:%CHEMBANK_PORT%
echo.
echo  Dong cua so nay de TAT ChemBank Studio.
echo.
start "" /b cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:%CHEMBANK_PORT%"
"%VENV%\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port %CHEMBANK_PORT%
if errorlevel 1 goto :fail
goto :eof

REM ==========================================================================
:need_build
REM exit 0 = khong can build; exit 1 = can build
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d='frontend\dist\index.html'; if(-not (Test-Path $d)){exit 1}; $t=(Get-Item $d).LastWriteTime; $n=Get-ChildItem 'frontend\src','frontend\index.html','frontend\package.json','frontend\tailwind.config.js','frontend\vite.config.ts' -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $t }; if($n){exit 1}else{exit 0}"
exit /b %errorlevel%

:ensure_node_modules
REM node_modules co file nhi phan rieng tung he dieu hanh -> cai lai neu khac nen tang
set "MARK=node_modules\.chembank-platform"
set "PLAT="
if exist "%MARK%" set /p PLAT=<"%MARK%"
if /i not "%PLAT%"=="windows" (
    echo       Cai dat thu vien Node - lan dau co the mat 1-2 phut...
    if exist node_modules rmdir /s /q node_modules
    call npm install --no-audit --no-fund
    if errorlevel 1 exit /b 1
    > "%MARK%" echo windows
)
exit /b 0

:no_python
echo [LOI] Khong tim thay Python. Hay cai Python 3.10+ tai https://www.python.org/downloads/
echo       Nho tick "Add python.exe to PATH" khi cai dat, roi chay lai file nay.
goto :pause_exit

:old_python
echo [LOI] Can Python 3.10 tro len. Hay cai ban moi tai https://www.python.org/downloads/
goto :pause_exit

:no_node
echo [LOI] Chua co ban build giao dien va khong tim thay Node.js.
echo       Hay cai Node.js LTS tai https://nodejs.org/ roi chay lai file nay.
goto :pause_exit

:fail
echo.
echo [LOI] Khoi dong that bai. Xem thong bao loi phia tren.

:pause_exit
echo.
pause
exit /b 1
