"""Create a fictional demo without resetting existing accounts or project data."""
import secrets
import os
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from workflow import services as s
from workflow.models import WorkRequest
from workflow.permissions import ROLES, role


class Command(BaseCommand):
    help = 'Kurgusal demo hesaplarını ve üç örnek talebi oluşturur; mevcut verileri sıfırlamaz.'

    def handle(self, *args, **options):
        created_accounts = []
        accounts = {}
        with transaction.atomic():
            for name in ROLES:
                group, _ = Group.objects.get_or_create(name=name)
                username = {'manager': 'yonetici', 'analyst': 'analist', 'developer': 'gelistirici', 'requester': 'talep_sahibi'}[name]
                user = get_user_model().objects.filter(username=username).first()
                if user:
                    if role(user) != name or not user.is_active:
                        raise CommandError(f'{username} hesabı beklenen aktif demo rolünde değil. Mevcut hesap değiştirilmedi.')
                else:
                    password = os.environ.get('DEMO_PASSWORD') or secrets.token_urlsafe(15)
                    user = get_user_model().objects.create_user(username=username, password=password,
                        first_name=ROLES[name])
                    user.groups.add(group)
                    created_accounts.append((username, password, ROLES[name]))
                accounts[name] = user

            analyst, manager, developer, requester = (accounts[r] for r in ('analyst', 'manager', 'developer', 'requester'))

            def basic(title, description, priority='normal'):
                return s.create_request(requester, {'title': title, 'description': description, 'priority': priority})

            def testing(item, requirement_title, acceptance, steps, expected):
                item = s.change_status(analyst, item.pk, 'analysis')
                item = s.edit_request(analyst, item.pk, {
                    'title': item.title, 'description': item.description, 'priority': item.priority,
                    'assigned_to': developer, 'objective': 'Kullanıcının beklenen davranışı doğrulayabilmesi.',
                    'in_scope': 'Belirtilen ekran ve manuel kabul testleri.', 'out_of_scope': 'Üçüncü taraf servisler ve otomatik test çalıştırma.',
                    'business_rules': acceptance,
                    'assumptions': 'Örnek hedef uygulama ve test kayıtları kurgusaldır. Test eden kişinin ilgili ekranı kullanma yetkisi vardır.',
                    'dependencies': 'İlgili ekranın geliştirilmesi ve manuel test ortamının hazır olması.',
                    'risks': 'Eksik senaryolar hatalı kabule yol açabilir. Kabul kriterleri için olumlu ve olumsuz testler hazırlanmalıdır.'}, item.revision)
                s.add_comment(requester, item.pk, 'Kurgusal örnek ekip notu: Analizdeki kabul kriterlerinin test senaryolarına bağlanmasını rica ediyorum.')
                req = s.save_requirement(analyst, item.pk, {'title': requirement_title,
                    'description': item.description, 'acceptance_criteria': acceptance})
                case = s.save_case(analyst, req.pk, {'title': requirement_title, 'preconditions': 'Kurgusal hedef uygulamada ilgili ekran açık.',
                    'steps': steps, 'expected_result': expected}, requirement_version=req.version)
                item = s.change_status(analyst, item.pk, 'development')
                s.start_work(developer, item.pk, item.revision)
                s.change_status(developer, item.pk, 'testing')
                return req, case

            title = '[DEMO] Müşteri kaydında e-posta zorunluluğu'
            if not WorkRequest.objects.filter(title=title).exists():
                item = basic(title, 'Müşteri kayıt ekranında e-posta boş bırakıldığında kayıt engellenmelidir.', 'high')
                req, case = testing(item, 'E-posta boşken kaydetme', 'E-posta girilmeden müşteri kaydı oluşturulamaz.',
                    '1. Müşteri kayıt ekranını aç.\n2. Ad ve soyadı gir.\n3. E-postayı boş bırak.\n4. Kaydet butonuna bas.',
                    'Kayıt oluşmaz; e-posta alanında zorunluluk mesajı görünür.')
                run = s.record_execution(analyst, case.pk, {'result': 'failed', 'actual_result': 'Kurgusal örnek: E-posta boş olmasına rağmen kayıt oluştu.',
                    'environment': 'Kurgusal demo / Windows'}, case_version=case.version, requirement_version=req.version)
                s.create_defect(analyst, run.pk, {'title': 'Boş e-posta ile kayıt yapılabiliyor',
                    'description': 'E-posta boş bırakılarak Kaydet seçildiğinde kayıt oluşuyor. Zorunluluk kontrolü eklenmeli.',
                    'severity': 'high', 'assigned_to': developer})

            title = '[DEMO] Talep listesinde öncelik filtresi'
            if not WorkRequest.objects.filter(title=title).exists():
                item = basic(title, 'Kullanıcı yalnızca yüksek öncelikli talepleri listeleyebilmelidir.')
                req, case = testing(item, 'Yüksek önceliğe göre filtreleme', 'Yüksek seçildiğinde diğer öncelikteki kayıtlar gösterilmez.',
                    '1. Talep listesini aç.\n2. Öncelik: Yüksek seç.\n3. Filtrele butonuna bas.',
                    'Listede yalnızca yüksek öncelikli kayıtlar bulunur.')
                s.record_execution(analyst, case.pk, {'result': 'passed', 'actual_result': 'Kurgusal örnek: Yalnızca yüksek öncelikli kayıtlar listelendi.',
                    'environment': 'Kurgusal demo'}, case_version=case.version, requirement_version=req.version)
                s.change_status(analyst, item.pk, 'completed')

            title = '[DEMO] Listeye oluşturulma tarihi ekleme'
            if not WorkRequest.objects.filter(title=title).exists():
                basic(title, 'Talep listesinde her kaydın oluşturulma tarihi gösterilsin.', 'low')

        if created_accounts and os.environ.get('DEMO_PASSWORD'):
            self.stdout.write(self.style.SUCCESS('Demo hazır. Hesaplar DEMO_PASSWORD ortam değişkenindeki ortak parolayı kullanır; parola dosyaya yazılmadı.'))
        elif created_accounts:
            path = Path(os.environ.get('DEMO_CREDENTIALS_PATH', Path(settings.BASE_DIR) / 'DEMO_HESAPLARI.txt'))
            header = '\nYeni demo hesapları (parolalar yalnızca bu bilgisayarda oluşturuldu):\n'
            with path.open('a', encoding='utf-8') as handle:
                handle.write(header)
                for username, password, label in created_accounts:
                    handle.write(f'{label}: Kullanıcı adı = {username} | Parola = {password}\n')
            try:
                path.chmod(0o600)
            except OSError:
                pass
            self.stdout.write(self.style.SUCCESS('Demo hazır. Yeni hesap parolaları DEMO_HESAPLARI.txt dosyasına yazıldı.'))
        else:
            self.stdout.write('Demo kayıtları kontrol edildi. Mevcut hesapların parolaları ve kayıtları korundu.')
