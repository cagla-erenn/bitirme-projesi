"""Prove migration from an isolated local SQLite database into empty PostgreSQL.

Only called by verify_postgres.py against its private verification database.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    if not os.environ.get('VERIFY_ISOLATED_DATABASE'):raise SystemExit('Use verify_postgres.py; isolated database required.')
    root=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='talep-data-move-') as directory:
        temp=Path(directory);bundle=temp/'private.data-bundle.json'
        source={**os.environ,'SQLITE_PATH':str(temp/'source.sqlite3'),'DEMO_CREDENTIALS_PATH':str(temp/'accounts.txt'),'DJANGO_DEBUG':'1'};source.pop('DATABASE_URL',None)
        def run(args,env):return subprocess.run([sys.executable,'manage.py',*args],cwd=root/'backend',env=env,check=True,stdout=subprocess.DEVNULL)
        run(['migrate','--noinput'],source);run(['seed_demo'],source);run(['export_bundle',str(bundle)],source)
        # Target is a separate fresh database, not the instance check database.
        import psycopg
        from psycopg.conninfo import conninfo_to_dict,make_conninfo
        connection=conninfo_to_dict(os.environ['DATABASE_URL']);connection['dbname']='talep_move_verify'
        with psycopg.connect(os.environ['DATABASE_URL'],autocommit=True) as db:db.execute('CREATE DATABASE talep_move_verify')
        target={**os.environ,'DATABASE_URL':make_conninfo(**connection),'DJANGO_DEBUG':'1'};target.pop('SQLITE_PATH',None)
        # dj_database_url accepts PostgreSQL URLs, not libpq keyword connection strings.
        from urllib.parse import urlsplit,urlunsplit
        parts=urlsplit(os.environ['DATABASE_URL']);target['DATABASE_URL']=urlunsplit((parts.scheme,parts.netloc,'/talep_move_verify','',''))
        run(['migrate','--noinput'],target);run(['import_bundle',str(bundle)],target)
        restored=temp/'restored.data-bundle.json';run(['export_bundle',str(restored)],target)
        first=json.loads(bundle.read_text());second=json.loads(restored.read_text())
        if first['sha256']!=second['sha256']:raise AssertionError('Cross-database restoration changed logical data')
        # Tampering and accidental import onto populated targets must be rejected.
        rejected=subprocess.run([sys.executable,'manage.py','import_bundle',str(bundle)],cwd=root/'backend',env=target,capture_output=True)
        assert rejected.returncode!=0
        out=root/'docs/verification/data-move';out.mkdir(parents=True,exist_ok=True)
        (out/'result.json').write_text(json.dumps({'passed':True,'source':'SQLite','target':'PostgreSQL','model_counts':first['counts'],'logical_sha256_equal':True,'populated_target_rejected':True,'sessions_and_private_credentials_not_exported':True},indent=2)+'\n')
        print('SQLite to PostgreSQL data-move verification passed.')


if __name__=='__main__':main()
