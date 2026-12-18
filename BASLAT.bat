@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
py -3.13 -c "import sys" >nul 2>&1
if errorlevel 1 goto fallback
py -3.13 scripts\start_local.py
goto finish
:fallback
py -3 scripts\start_local.py
:finish
if errorlevel 1 echo Islem tamamlanamadi. Yukaridaki hata mesajini kontrol edin.
pause
