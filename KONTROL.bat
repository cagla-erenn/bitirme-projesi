@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" goto missing
".venv\Scripts\python.exe" manage.py check
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py makemigrations --check --dry-run
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py test --noinput
if errorlevel 1 goto failed
echo Kontroller basarili. PostgreSQL es zamanlilik testleri SQLite ortaminda atlanir.
pause
exit /b 0
:missing
echo Once ana klasordeki BASLAT.bat ile kurulumu tamamlayin.
pause
exit /b 1
:failed
echo Kontrol basarisiz. Yukaridaki ilk hata mesajini kontrol edin.
pause
exit /b 1
