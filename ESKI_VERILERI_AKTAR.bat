@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0backend"
py -3 veri_aktar.py
pause
