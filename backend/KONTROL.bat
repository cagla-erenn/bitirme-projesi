@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
".venv\Scripts\python.exe" manage.py check
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py makemigrations --check --dry-run
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py test
if errorlevel 1 goto failed
echo Kontroller basarili.
pause
exit /b 0
:missing
echo Once BASLAT.bat ile kurulumu tamamlayin.
pause
exit /b 1
:failed
echo Kontrol basarisiz. Yukaridaki hata mesajini kontrol edin.
pause
exit /b 1
