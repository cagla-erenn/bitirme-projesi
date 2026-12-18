"""Cross-platform launcher. The prebuilt React UI needs no Node.js to run."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import threading
import venv
import webbrowser

ROOT=Path(__file__).resolve().parents[1]
BACKEND=ROOT/'backend'


def main():
    if sys.version_info<(3,12):
        print('Python 3.12 veya 3.13 kurun. / Install Python 3.12 or 3.13.')
        return 1
    if not (ROOT/'frontend/dist/index.html').is_file():
        print('Frontend derlemesi eksik. frontend klasorunde npm ci ve npm run build calistirin.')
        return 1
    executable=BACKEND/'.venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if not executable.exists():
        print('Sanal ortam olusturuluyor... / Creating virtual environment...')
        venv.create(BACKEND/'.venv',with_pip=True)
    requirements=BACKEND/'requirements.txt'
    digest=hashlib.sha256(requirements.read_bytes()).hexdigest()
    marker=BACKEND/'.venv/.installed-requirements'
    if not marker.exists() or marker.read_text()!=digest:
        subprocess.run([str(executable),'-m','pip','install','-r',str(requirements)],check=True)
        marker.write_text(digest)
    for args in (['check'],['migrate','--noinput'],['seed_demo']):
        subprocess.run([str(executable),'manage.py',*args],cwd=BACKEND,check=True)
    address='http://127.0.0.1:8000/app/'
    print('\nV3: '+address+'\nHesaplar: backend/DEMO_HESAPLARI.txt\nBu pencereyi acik tutun. Durdurmak icin Ctrl+C.\n')
    # Only open after the health endpoint responds, not a fixed time guess.
    def open_when_ready():
        import time
        from urllib.request import urlopen
        for _ in range(100):
            try:
                with urlopen('http://127.0.0.1:8000/health/ready/',timeout=1) as response:
                    if response.status==200:webbrowser.open(address);return
            except Exception:time.sleep(.2)
    threading.Thread(target=open_when_ready,daemon=True).start()
    try:return subprocess.call([str(executable),'manage.py','runserver','127.0.0.1:8000'],cwd=BACKEND)
    except KeyboardInterrupt:return 0


if __name__=='__main__':
    try:sys.exit(main())
    except subprocess.CalledProcessError as exc:
        print('Kurulum/calistirma durdu. Yukaridaki ilk hata mesajini kontrol edin.');sys.exit(exc.returncode)
