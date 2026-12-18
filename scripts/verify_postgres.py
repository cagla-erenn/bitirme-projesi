"""Run all backend tests on an isolated real PostgreSQL cluster.

Usage: python scripts/verify_postgres.py --pg-bin /path/to/postgresql/bin
Uses local test credentials in a temporary directory; never touches the app DB.
"""
import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pg-bin', default=os.environ.get('PG_BIN', ''))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    def binary(name):
        path = Path(args.pg_bin) / name if args.pg_bin else shutil.which(name)
        if not path or not Path(path).is_file():
            raise SystemExit(f'{name} not found. Set --pg-bin to your PostgreSQL bin directory.')
        return str(path)
    with tempfile.TemporaryDirectory(prefix='talep-pg-test-') as directory:
        data = Path(directory) / 'data'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        subprocess.run([binary('initdb'),'-D',str(data),'-A','trust','-U','verification','--no-locale','--encoding=UTF8'],check=True,stdout=subprocess.DEVNULL)
        started=False
        try:
            launch = subprocess.run([binary('pg_ctl'),'-D',str(data),'-l',str(Path(directory)/'postgres.log'),'-o',f"-h 127.0.0.1 -p {port} -k ''",'-w','start'],stdout=subprocess.DEVNULL)
            if launch.returncode:
                print((Path(directory)/'postgres.log').read_text(), file=sys.stderr)
                return launch.returncode
            started=True
            subprocess.run([binary('createdb'),'-h','127.0.0.1','-p',str(port),'-U','verification','capstone_verify'],check=True)
            env={**os.environ,'DATABASE_URL':f'postgresql://verification@127.0.0.1:{port}/capstone_verify','DJANGO_DEBUG':'1'}
            env.pop('SQLITE_PATH',None)
            completed=subprocess.run([sys.executable,'manage.py','test','--noinput'],cwd=root/'backend',env=env)
            if completed.returncode==0:
                moved=subprocess.run([sys.executable,str(root/'scripts/check_data_move.py')],cwd=root,env={**env,'VERIFY_ISOLATED_DATABASE':'1'})
                if moved.returncode:return moved.returncode
            if completed.returncode==0 and os.environ.get('CADDY_BIN'):
                return subprocess.run([sys.executable,str(root/'scripts/check_instances.py')],cwd=root,env={**env,'VERIFY_ISOLATED_DATABASE':'1'}).returncode
            return completed.returncode
        finally:
            if started:subprocess.run([binary('pg_ctl'),'-D',str(data),'-m','fast','-w','stop'],stdout=subprocess.DEVNULL,check=True)


if __name__=='__main__':sys.exit(main())
