@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Once BASLAT.bat ile sanal ortami hazirlayin.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m coverage --version >nul 2>&1
if errorlevel 1 (
  echo Kapsam araci kurulu degil. Su komutu calistirin:
  echo .venv\Scripts\python.exe -m pip install -r requirements-dev.txt
  pause
  exit /b 1
)
if not exist "raporlar\kapsam" mkdir "raporlar\kapsam"
".venv\Scripts\python.exe" -W error::ResourceWarning -m coverage run manage.py test
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m coverage report > "raporlar\kapsam\coverage.txt"
if errorlevel 1 goto failed
type "raporlar\kapsam\coverage.txt"
".venv\Scripts\python.exe" -m coverage json -o "raporlar\kapsam\coverage.json"
if errorlevel 1 goto failed
echo Test ve kapsam kontrolu basarili. Sonuclar raporlar\kapsam klasorunde.
pause
exit /b 0
:failed
echo Kontrol basarisiz. Yukaridaki hata mesajini inceleyin.
pause
exit /b 1
