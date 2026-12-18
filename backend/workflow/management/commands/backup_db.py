import sqlite3
from pathlib import Path
from datetime import datetime
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'SQLite veritabanını tutarlı bir yedek dosyasına kopyalar.'

    def handle(self, *args, **options):
        if settings.DATABASES['default']['ENGINE'] != 'django.db.backends.sqlite3':
            raise CommandError('PostgreSQL için pg_dump veya export_bundle kullanın. Bu komut yalnızca SQLite yedeğidir.')
        source = Path(settings.DATABASES['default']['NAME'])
        if not source.is_file():
            raise CommandError('Veritabanı yok. Önce migrate çalıştırın.')
        directory = Path(settings.BASE_DIR) / 'yedekler'
        directory.mkdir(exist_ok=True)
        target = directory / f'db_{datetime.now():%Y%m%d_%H%M%S_%f}.sqlite3'
        with sqlite3.connect(str(source)) as src, sqlite3.connect(str(target)) as dst:
            src.backup(dst)
        self.stdout.write(self.style.SUCCESS(f'Yedek oluşturuldu: {target}'))
