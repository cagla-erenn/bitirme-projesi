from collections import Counter
import hashlib
import json
from pathlib import Path
import tempfile
from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from workflow.models import WorkRequest


class Command(BaseCommand):
    help = 'Doğrulanmış aktarım paketini migration uygulanmış, kullanıcı/veri içermeyen hedefe yükler.'

    def add_arguments(self, parser):parser.add_argument('source')

    @transaction.atomic
    def handle(self, *args, **options):
        if get_user_model().objects.exists() or WorkRequest.objects.exists():
            raise CommandError('Hedef boş değil. Üzerine yazılmadı. Yeni, migration uygulanmış bir veritabanı kullanın.')
        try:
            payload=json.loads(Path(options['source']).read_text(encoding='utf-8'))
            fixture=payload['fixture']
            canonical=json.dumps(fixture,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
            if payload['format']!='talep-test-data-v1' or payload['schema_head']!='0005_backfill_owners':raise ValueError('Desteklenmeyen paket sürümü.')
            if hashlib.sha256(canonical).hexdigest()!=payload['sha256']:raise ValueError('Paket özeti uyuşmuyor.')
            counts=dict(Counter(row['model'] for row in fixture))
            if counts!=payload['counts']:raise ValueError('Kayıt sayıları uyuşmuyor.')
            allowed={'auth.user','auth.group'}|{model._meta.label_lower for model in apps.get_app_config('workflow').get_models()}
            if not set(counts).issubset(allowed):raise ValueError('Paket izin verilmeyen bir model içeriyor.')
        except (KeyError,TypeError,ValueError,OSError) as exc:raise CommandError(f'Paket yüklenmedi: {exc}') from exc
        with tempfile.TemporaryDirectory(prefix='talep-import-') as directory:
            fixture_path=Path(directory)/'fixture.json';fixture_path.write_text(json.dumps(fixture,ensure_ascii=False),encoding='utf-8');fixture_path.chmod(0o600)
            call_command('loaddata',str(fixture_path),verbosity=0)
        for label,expected in counts.items():
            model=apps.get_model(label)
            if model.objects.count()!=expected:raise CommandError(f'{label}: kayıt sayısı uyuşmuyor. İşlem geri alındı.')
        self.stdout.write(self.style.SUCCESS(f'{sum(counts.values())} kayıt yüklendi ve model sayıları doğrulandı.'))
