"""Copy an existing project's data to this new folder without modifying the source."""
from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile


def copy_existing_data(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination:
        raise ValueError('Eski ve yeni proje klasörleri farklı olmalıdır.')
    source_db, target_db = source / 'db.sqlite3', destination / 'db.sqlite3'
    if not source_db.is_file():
        raise ValueError('Seçilen klasörde db.sqlite3 bulunamadı. Eski BASLAT dosyasının bulunduğu klasörü seçin.')
    if target_db.exists() and target_db.stat().st_size:
        raise ValueError('Yeni klasörde zaten bir veritabanı var. Üzerine yazılmadı. Aktarımı V3 ilk çalıştırılmadan önce yapın.')
    destination.mkdir(parents=True, exist_ok=True)
    # sqlite3's transaction context manager does not close its file handle.
    with closing(sqlite3.connect(source_db.as_uri() + '?mode=ro', uri=True, timeout=20)) as src:
        tables = {row[0] for row in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        required = {'auth_user', 'django_migrations', 'workflow_workrequest', 'workflow_requirement',
                    'workflow_testcase', 'workflow_testexecution', 'workflow_defect', 'workflow_activitylog'}
        if not required.issubset(tables):
            raise ValueError('Bu dosya beklenen Talep ve Test projesinin veritabanı değil. Kopyalanmadı.')
        migrations = {row[0] for row in src.execute("SELECT name FROM django_migrations WHERE app='workflow'")}
        if not {'0001_initial', '0002_roles'}.issubset(migrations):
            raise ValueError('Eski veritabanının başlangıç migration kayıtları eksik.')
        if src.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Kaynak veritabanı bütünlük kontrolünden geçmedi.')
        with tempfile.TemporaryDirectory(prefix='v3_aktar_', dir=destination) as temp:
            temporary = Path(temp)
            staged_db = temporary / 'db.sqlite3'
            # Close before replacing the staged file: Windows locks open files.
            with closing(sqlite3.connect(staged_db)) as dst, dst:
                src.backup(dst)
                if dst.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    raise ValueError('Kopya veritabanı doğrulanamadı.')
            copied = []
            for name in ('.local_secret', 'DEMO_HESAPLARI.txt'):
                if (source / name).is_file():
                    shutil.copyfile(source / name, temporary / name)
                    copied.append(name)
            for name in ('db.sqlite3', *copied):
                try:
                    (temporary / name).chmod(0o600)
                except OSError:
                    pass
            # Never replaces an existing populated V3 database.
            if target_db.exists() and target_db.stat().st_size:
                raise ValueError('Hedefte veritabanı oluşmuş. Aktarım durduruldu.')
            for name in copied:
                os.replace(temporary / name, destination / name)
            os.replace(staged_db, target_db)
    return {'copied': ['db.sqlite3', *copied]}


def main():
    print('Eski projenin verilerini bu yeni V3 klasörüne kopyalayacağız.')
    print('Önce uygulamayı çalıştıran komut penceresini Ctrl+C ile durdurun.')
    print('Eski klasör ve içindeki veriler bu işlemde değiştirilmez.')
    value = input('Eski BASLAT dosyasının bulunduğu klasörün tam yolunu yapıştırın: ').strip().strip('"')
    if not value:
        print('Klasör girilmedi; aktarım yapılmadı.')
        return 1
    try:
        receipt = copy_existing_data(Path(value), Path(__file__).resolve().parent)
    except (ValueError, OSError, sqlite3.Error) as error:
        print(f'Aktarım yapılamadı: {error}')
        return 1
    print('Aktarılan dosyalar: ' + ', '.join(receipt['copied']))
    print('Şimdi bu V3 klasöründeki BASLAT.bat dosyasını çalıştırın. Migration otomatik uygulanır.')
    print('Eski kullanıcı adları ve parolalar korunmuştur.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
