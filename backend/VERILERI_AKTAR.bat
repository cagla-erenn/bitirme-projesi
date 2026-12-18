@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
py -3.13 -c "import sys" >nul 2>&1
if errorlevel 1 goto fallback
py -3.13 veri_aktar.py
goto finish
:fallback
py -3 veri_aktar.py
:finish
pause
