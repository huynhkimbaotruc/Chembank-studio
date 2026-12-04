@echo off
rem Nhay dup de dong goi ChemBank Studio thanh bo cai Windows (xem BUILD_INSTALLER.md)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_installer.ps1" %*
echo.
if errorlevel 1 (echo DONG GOI THAT BAI - xem thong bao loi o tren.) else (echo XONG! Bo cai nam trong desktop\dist)
pause
