"""Portable logical export for a fresh migrated SQLite or PostgreSQL database."""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = 'Verileri ve parola hashlerini taşınabilir özel bir JSON dosyasına aktarır. Oturumlar dışarı aktarılmaz.'

    def add_arguments(self, parser):
        parser.add_argument('destination')

    @transaction.atomic
    def handle(self, *args, **options):
        buffer=io.StringIO()
        call_command('dumpdata','auth.group','auth.user','workflow','--natural-foreign','--natural-primary',stdout=buffer,verbosity=0)
        fixture=json.loads(buffer.getvalue())
        canonical=json.dumps(fixture,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        payload={'format':'talep-test-data-v1','schema_head':'0005_backfill_owners','counts':dict(Counter(row['model'] for row in fixture)),
                 'sha256':hashlib.sha256(canonical).hexdigest(),'fixture':fixture}
        path=Path(options['destination']).resolve()
        # Export cannot silently overwrite a previous backup.
        with path.open('x',encoding='utf-8') as handle:json.dump(payload,handle,ensure_ascii=False,indent=2)
        try:path.chmod(0o600)
        except OSError:pass
        self.stdout.write(self.style.SUCCESS(f'Aktarım paketi oluşturuldu: {path}. Özel veriler ve parola hashleri içerir.'))
