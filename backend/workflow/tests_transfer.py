from contextlib import closing, contextmanager
import os
from pathlib import Path
import sqlite3
import tempfile
from unittest.mock import patch
from django.test import SimpleTestCase
from veri_aktar import copy_existing_data


@contextmanager
def tracked_connections(factory=sqlite3.Connection):
    """Keep real handles alive so leaks are detectable on every platform."""
    opened = []
    real_connect = sqlite3.connect

    def connect(database, *args, **kwargs):
        connection = real_connect(database, *args, factory=factory, **kwargs)
        opened.append((str(database), connection))
        return connection

    with patch('veri_aktar.sqlite3.connect', side_effect=connect):
        try:
            yield opened
        finally:
            # A failed regression assertion must not leave Windows files locked.
            for _, connection in opened:
                connection.close()


class TransferTests(SimpleTestCase):
    def build_source(self, root):
        root.mkdir()
        with closing(sqlite3.connect(root/'db.sqlite3')) as db, db:
            for table in ('auth_user', 'workflow_workrequest', 'workflow_requirement', 'workflow_testcase',
                          'workflow_testexecution', 'workflow_defect', 'workflow_activitylog'):
                db.execute(f'CREATE TABLE {table} (id INTEGER PRIMARY KEY, content TEXT)')
                db.execute(f'INSERT INTO {table} VALUES (?, ?)', (1, 'Korunacak veri'))
            db.execute('CREATE TABLE django_migrations (app TEXT, name TEXT)')
            db.executemany('INSERT INTO django_migrations VALUES (?, ?)', [('workflow','0001_initial'), ('workflow','0002_roles')])
        (root/'.local_secret').write_text('test-fixture-secret')
        (root/'DEMO_HESAPLARI.txt').write_text('test-fixture-account')

    def test_copy_preserves_source_rows_and_local_account_files(self):
        with tempfile.TemporaryDirectory() as temp:
            source, target = Path(temp)/'old', Path(temp)/'new'
            self.build_source(source)
            before = (source/'db.sqlite3').read_bytes()
            result = copy_existing_data(source, target)
            self.assertIn('db.sqlite3', result['copied'])
            self.assertEqual((source/'db.sqlite3').read_bytes(), before)
            with closing(sqlite3.connect(target/'db.sqlite3')) as db:
                self.assertEqual(db.execute('SELECT content FROM workflow_workrequest').fetchone()[0], 'Korunacak veri')
            self.assertEqual((target/'.local_secret').read_text(), (source/'.local_secret').read_text())
            self.assertEqual((target/'DEMO_HESAPLARI.txt').read_text(), (source/'DEMO_HESAPLARI.txt').read_text())

    def test_existing_target_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            source, target = Path(temp)/'old', Path(temp)/'new'
            self.build_source(source)
            target.mkdir(); (target/'db.sqlite3').write_bytes(b'existing-data')
            with self.assertRaises(ValueError):
                copy_existing_data(source, target)
            self.assertEqual((target/'db.sqlite3').read_bytes(), b'existing-data')

    def test_same_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)/'old'; self.build_source(source)
            with self.assertRaises(ValueError):
                copy_existing_data(source, source)

    def test_unrelated_database_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source, target = Path(temp)/'old', Path(temp)/'new'
            source.mkdir()
            with closing(sqlite3.connect(source/'db.sqlite3')) as db, db:
                db.execute('CREATE TABLE unrelated (id INTEGER)')
            with self.assertRaises(ValueError):
                copy_existing_data(source, target)
            self.assertFalse((target/'db.sqlite3').exists())

    def assert_connections_closed(self, opened):
        self.assertTrue(opened)
        for database, connection in opened:
            with self.assertRaises(sqlite3.ProgrammingError,
                                   msg=f'Database connection was not closed: {database}'):
                connection.execute('SELECT 1')

    def test_copy_closes_connections_before_replace_and_return(self):
        with tempfile.TemporaryDirectory() as temp:
            source, target = Path(temp)/'old', Path(temp)/'new'
            self.build_source(source)
            real_replace = os.replace
            moved_databases = []
            with tracked_connections() as opened:
                def replace_only_closed_database(staged, destination):
                    if Path(staged).name == 'db.sqlite3':
                        handles = [(name, db) for name, db in opened if name == str(staged)]
                        self.assert_connections_closed(handles)
                        moved_databases.append(str(destination))
                    return real_replace(staged, destination)

                with patch('veri_aktar.os.replace', side_effect=replace_only_closed_database):
                    copy_existing_data(source, target)
                self.assertEqual(moved_databases, [str(target/'db.sqlite3')])
                self.assertEqual(len(opened), 2)
                self.assert_connections_closed(opened)

    def test_validation_error_closes_source_connection(self):
        with tempfile.TemporaryDirectory() as temp:
            source, target = Path(temp)/'old', Path(temp)/'new'
            source.mkdir()
            with closing(sqlite3.connect(source/'db.sqlite3')) as db, db:
                db.execute('CREATE TABLE unrelated (id INTEGER)')
            with tracked_connections() as opened:
                with self.assertRaises(ValueError):
                    copy_existing_data(source, target)
                self.assertEqual(len(opened), 1)
                self.assert_connections_closed(opened)

    def test_backup_error_closes_connections_and_removes_staging_files(self):
        class FailingBackupConnection(sqlite3.Connection):
            def backup(self, *args, **kwargs):
                raise sqlite3.OperationalError('injected backup error')

        with tempfile.TemporaryDirectory() as temp:
            source, target = Path(temp)/'old', Path(temp)/'new'
            self.build_source(source)
            with tracked_connections(factory=FailingBackupConnection) as opened:
                with self.assertRaisesMessage(sqlite3.OperationalError, 'injected backup error'):
                    copy_existing_data(source, target)
                self.assertEqual(len(opened), 2)
                self.assert_connections_closed(opened)
                self.assertEqual(list(target.iterdir()), [])
