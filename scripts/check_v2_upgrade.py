"""Verify an old V2 release upgrades without modifying its original database.

Run with the V3 backend environment: python scripts/check_v2_upgrade.py path/to/V2.zip
Only creates temporary demo databases; never uses your existing project database.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import zipfile


def main():
    if len(sys.argv)!=2:raise SystemExit('Provide the verified V2 ZIP path.')
    root=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='v2-upgrade-') as directory:
        temp=Path(directory);old=temp/'old';old.mkdir()
        with zipfile.ZipFile(sys.argv[1]) as archive:
            for name in archive.namelist():
                if not (old/name).resolve().is_relative_to(old):raise ValueError('Unsafe ZIP path')
            archive.extractall(old)
        candidates=list(old.rglob('manage.py'))
        if len(candidates)!=1:raise ValueError('Expected exactly one V2 project.')
        source=candidates[0].parent
        env={**os.environ,'DJANGO_SECRET_KEY':'ephemeral-v2-upgrade-verification'};env.pop('DATABASE_URL',None);env.pop('SQLITE_PATH',None)
        for args in [['migrate','--noinput'],['seed_demo']]:subprocess.run([sys.executable,'manage.py',*args],cwd=source,env=env,check=True,stdout=subprocess.DEVNULL)
        database=source/'db.sqlite3';before=hashlib.sha256(database.read_bytes()).hexdigest()
        def counts(path):
            names=['auth_user','workflow_workrequest','workflow_requirement','workflow_testcase','workflow_testexecution','workflow_defect','workflow_activitylog','workflow_requestcomment']
            with sqlite3.connect(path) as db:return {name:db.execute('SELECT COUNT(*) FROM '+name).fetchone()[0] for name in names}
        initial=counts(database);destination=temp/'new'
        spec=importlib.util.spec_from_file_location('v3_transfer',root/'backend/veri_aktar.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        module.copy_existing_data(source,destination)
        subprocess.run([sys.executable,'manage.py','migrate','--noinput'],cwd=root/'backend',env={**env,'SQLITE_PATH':str(destination/'db.sqlite3')},check=True,stdout=subprocess.DEVNULL)
        assert counts(destination/'db.sqlite3')==initial
        assert hashlib.sha256(database.read_bytes()).hexdigest()==before
        with sqlite3.connect(destination/'db.sqlite3') as db:
            backfilled=db.execute("SELECT COUNT(*) FROM workflow_workrequest WHERE status != 'new' AND analyst_id IS NOT NULL AND assigned_tester_id IS NOT NULL").fetchone()[0]
            assert backfilled==2
        out=root/'docs/verification/v2-upgrade';out.mkdir(parents=True,exist_ok=True)
        (out/'result.json').write_text(json.dumps({'passed':True,'source_unchanged':True,'all_original_counts_preserved':True,'counts':initial,'existing_active_records_owners_backfilled':backfilled},indent=2)+'\n')
        print('V2 copy, V3 migration, owner backfill and source preservation passed.')


if __name__=='__main__':main()
