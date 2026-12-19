"""Sunum için zengin, kurgusal demo verisi.

Her talep, durum alanına doğrudan yazılarak değil sistemin kendi iş akışı servisleri
(analiz → gereksinim → test senaryosu → geliştirme → test → hata → düzeltme → yeniden test →
tamamlama) çağrılarak ilerletilir; böylece tüm kurallar, aktivite geçmişi ve izlenebilirlik
gerçek kullanımla aynıdır. Kayıtlar "[DEMO]" önekiyle işaretlidir ve komut tekrar
çalıştırıldığında mevcut kayıtları değiştirmez.

Ana ekrandaki 14 günlük trendin anlamlı görünmesi için demo kayıtlarının zaman damgaları
(oluşturma, aktivite, test ve hata zamanları) son 14 güne yayılır; bu yalnızca bu komutun
oluşturduğu kurgusal kayıtlara uygulanır (--no-spread ile kapatılabilir).
"""
import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from workflow import services as s
from workflow.models import ActivityLog, Defect, TestExecution, WorkRequest

EXTRA_PEOPLE = [
    ('analist2', 'analyst', 'Elif', 'Kaya'),
    ('gelistirici2', 'developer', 'Mert', 'Aydın'),
    ('gelistirici3', 'developer', 'Zeynep', 'Arslan'),
    ('talep_sahibi2', 'requester', 'Satış', 'Ekibi'),
]

ANALYSIS = {
    'objective': 'Kullanıcının ilgili işlemi hatasız ve hızlı tamamlayabilmesi.',
    'in_scope': 'Belirtilen ekran, doğrulama kuralları ve manuel kabul testleri.',
    'out_of_scope': 'Üçüncü taraf servislerin iç işleyişi ve performans testleri.',
    'assumptions': 'Kayıtlar kurgusaldır. Test eden kişinin ilgili ekrana erişim yetkisi vardır.',
    'dependencies': 'İlgili ekranın geliştirme ortamında hazır olması.',
    'risks': 'Eksik senaryolar hatalı kabule yol açabilir; olumlu ve olumsuz durumlar test edilmelidir.',
}

# (başlık, açıklama, öncelik, hedef, analist, geliştirici, talep sahibi, kaç gün önce, gereksinimler, senaryo)
# senaryo: new | analysis | analysis_req | dev | dev_started | test_pending | test_failed |
#          test_retest | test_mixed | done | done_after_fix
CATALOG = [
    ('Raporlarda Excel dışa aktarma', 'Satış raporu ekranındaki tablo Excel dosyası olarak indirilebilmeli.', 'high', 'talep_sahibi2', 0, 'new'),
    ('Fatura PDF çıktısına şirket logosu', 'Oluşturulan fatura PDF dosyasının üst kısmında şirket logosu yer almalı.', 'low', 'talep_sahibi', 1, 'new'),
    ('Mobil uygulamada karanlık mod', 'Kullanıcı ayarlardan karanlık temayı seçebilmeli ve tercih hatırlanmalı.', 'normal', 'talep_sahibi2', 2, 'new'),
    ('Müşteri listesinde sayfalama', 'Müşteri listesi 25 kayıtlık sayfalara bölünmeli ve sayfa geçişi yapılabilmeli.', 'normal', 'talep_sahibi', 3, 'analysis_req'),
    ('Stok kritik seviye uyarısı', 'Ürün stoğu tanımlı kritik seviyenin altına düştüğünde sorumluya uyarı gösterilmeli.', 'normal', 'talep_sahibi2', 4, 'analysis'),
    ('Şifre sıfırlama e-postası', 'Kullanıcı şifresini unuttuğunda e-posta ile tek kullanımlık sıfırlama bağlantısı almalı.', 'high', 'talep_sahibi', 5, 'analysis'),
    ('Ürün aramada otomatik tamamlama', 'Arama kutusuna en az üç harf yazıldığında eşleşen ürün adları önerilmeli.', 'low', 'talep_sahibi2', 6, 'dev_started'),
    ('Kullanıcı rol yetkilendirme ekranı', 'Yönetici, kullanıcılara rol atayıp kaldırabileceği bir ekran kullanabilmeli.', 'normal', 'talep_sahibi', 7, 'dev'),
    ('Sipariş durumunda SMS bildirimi', 'Sipariş kargoya verildiğinde müşteriye SMS ile bilgilendirme gönderilmeli.', 'high', 'talep_sahibi2', 9, 'dev_started'),
    ('Kargo takip numarası gösterimi', 'Sipariş detayında kargo firması ve takip numarası görünmeli.', 'normal', 'talep_sahibi', 6, 'test_mixed'),
    ('Fatura listesinde tarih filtresi', 'Faturalar başlangıç ve bitiş tarihine göre filtrelenebilmeli.', 'normal', 'talep_sahibi2', 8, 'test_retest'),
    ('Sepette indirim kodu uygulama', 'Geçerli indirim kodu girildiğinde sepet tutarı kurala göre düşmeli.', 'high', 'talep_sahibi', 10, 'test_failed'),
    ('Haftalık satış özeti e-postası', 'Her pazartesi yöneticilere önceki haftanın satış özeti e-postayla gönderilmeli.', 'normal', 'talep_sahibi2', 9, 'done'),
    ('Müşteri adres doğrulama', 'Adres kaydında posta kodu ve il bilgisi tutarlı değilse kayıt engellenmeli.', 'high', 'talep_sahibi', 11, 'done_after_fix'),
    ('Ürün görsellerinin sıkıştırılması', 'Yüklenen ürün görselleri kaliteyi bozmadan 500 KB altına sıkıştırılmalı.', 'low', 'talep_sahibi2', 12, 'done'),
    ('Giriş ekranında beni hatırla', 'Kullanıcı "beni hatırla" seçeneğiyle 30 gün boyunca oturumunu açık tutabilmeli.', 'normal', 'talep_sahibi', 13, 'done'),
]

# Senaryoya göre hangi analist/geliştirici çalışır (iş yükü dağılımı için dönüşümlü)
ANALYSTS = ['analist', 'analist2']
DEVELOPERS = ['gelistirici', 'gelistirici2', 'gelistirici3']


class Command(BaseCommand):
    help = 'Sunum için tüm aşamalarda kurgusal [DEMO] talepleri iş akışı kurallarıyla oluşturur.'

    def add_arguments(self, parser):
        parser.add_argument('--no-spread', action='store_true', help='Zaman damgalarını son 14 güne yayma.')

    def handle(self, *args, no_spread=False, **options):
        call_command('seed_demo', stdout=self.stdout)
        people = self.people()
        created = 0
        for index, (title, description, priority, requester, days_ago, scenario) in enumerate(CATALOG):
            full_title = f'[DEMO] {title}'
            if WorkRequest.objects.filter(title=full_title).exists():
                continue
            analyst = people[ANALYSTS[index % len(ANALYSTS)]]
            developer = people[DEVELOPERS[index % len(DEVELOPERS)]]
            with transaction.atomic():
                item = self.build(full_title, description, priority, people[requester], analyst, developer, scenario)
                if not no_spread:
                    self.spread(item, days_ago)
            created += 1
        self.stdout.write(self.style.SUCCESS(f'Sunum demosu hazır: {created} yeni talep eklendi, toplam {WorkRequest.objects.count()} talep.'))

    def people(self):
        User = get_user_model()
        password = os.environ.get('DEMO_PASSWORD')
        result = {u.username: u for u in User.objects.filter(username__in=['analist', 'gelistirici', 'talep_sahibi', 'yonetici'])}
        for username, role_name, first, last in EXTRA_PEOPLE:
            user = User.objects.filter(username=username).first()
            if not user:
                user = User(username=username, first_name=first, last_name=last)
                if password:
                    user.set_password(password)
                else:
                    user.set_unusable_password()
                user.save()
                user.groups.add(Group.objects.get_or_create(name=role_name)[0])
            result[username] = user
        return result

    # --- iş akışı adımları (yalnızca servis katmanı) ---
    def build(self, title, description, priority, requester, analyst, developer, scenario):
        item = s.create_request(requester, {'title': title, 'description': description, 'priority': priority})
        if scenario == 'new':
            return item
        item = s.change_status(analyst, item.pk, 'analysis')
        s.add_comment(requester, item.pk, 'Kurgusal not: Bu talep ekibimiz için öncelikli, kabul kriterlerini birlikte netleştirelim.')
        if scenario == 'analysis':
            return item
        acceptance = self.acceptance(title)
        item.refresh_from_db()
        item = s.edit_request(analyst, item.pk, {'title': item.title, 'description': item.description, 'priority': item.priority,
                                                 'assigned_to': developer, 'business_rules': acceptance, **ANALYSIS}, item.revision)
        req = s.save_requirement(analyst, item.pk, {'title': title.replace('[DEMO] ', ''), 'description': description,
                                                    'acceptance_criteria': acceptance})
        if scenario == 'analysis_req':
            return item
        case = s.save_case(analyst, req.pk, {'title': 'Olumlu senaryo: ' + req.title, 'preconditions': 'Kurgusal test ortamında ilgili ekran açık.',
                                             'steps': '1. İlgili ekranı aç.\n2. Geçerli verilerle işlemi yap.\n3. Sonucu kontrol et.',
                                             'expected_result': acceptance}, requirement_version=req.version)
        cases = [case]
        if scenario == 'test_mixed':
            cases.append(s.save_case(analyst, req.pk, {'title': 'Olumsuz senaryo: ' + req.title, 'preconditions': 'Kurgusal test ortamında ilgili ekran açık.',
                                                       'steps': '1. İlgili ekranı aç.\n2. Geçersiz veri gir.\n3. Kaydet.',
                                                       'expected_result': 'İşlem engellenir ve anlaşılır bir uyarı gösterilir.'}, requirement_version=req.version))
        item = s.change_status(analyst, item.pk, 'development')
        if scenario == 'dev':
            return item
        item.refresh_from_db()
        item = s.start_work(developer, item.pk, item.revision)
        s.add_comment(developer, item.pk, 'Kurgusal not: Geliştirme başladı, test ortamına çıkınca haber vereceğim.')
        if scenario == 'dev_started':
            return item
        item = s.change_status(developer, item.pk, 'testing')
        if scenario == 'test_pending':
            return item
        if scenario == 'test_mixed':
            self.run(analyst, cases[0], req, 'passed')
            return item
        if scenario in ('done', ):
            self.run(analyst, case, req, 'passed')
            return s.change_status(analyst, item.pk, 'completed')
        failed = self.run(analyst, case, req, 'failed')
        severity = 'critical' if priority == 'high' and scenario == 'test_failed' else 'medium'
        defect = s.create_defect(analyst, failed.pk, {'title': 'Beklenen sonuç alınamadı: ' + req.title,
                                                       'description': 'Kurgusal örnek: Adımlar uygulandığında kabul kriteri sağlanmadı.',
                                                       'severity': severity, 'assigned_to': developer})
        if scenario == 'test_failed':
            return item
        defect = s.submit_fix(developer, defect.pk, 'Kurgusal örnek: Doğrulama kuralı düzeltildi ve birim testi eklendi.')
        if scenario == 'test_retest':
            return item
        self.run(analyst, case, req, 'passed', defect=defect)
        return s.change_status(analyst, item.pk, 'completed')

    def run(self, analyst, case, req, result, defect=None):
        case.refresh_from_db()
        req.refresh_from_db()
        actual = {'passed': 'Kurgusal örnek: Beklenen sonuç alındı.', 'failed': 'Kurgusal örnek: Beklenen sonuç alınamadı.'}[result]
        return s.record_execution(analyst, case.pk, {'result': result, 'actual_result': actual, 'environment': 'Kurgusal demo / Chrome'},
                                  case_version=case.version, requirement_version=req.version,
                                  defect_id=defect.pk if defect else None, fix_attempt=defect.fix_attempt if defect else None)

    @staticmethod
    def acceptance(title):
        return f'"{title.replace("[DEMO] ", "")}" işlemi tanımlı kurallara uygun tamamlanır ve sonuç kullanıcıya gösterilir.'

    # --- demo zaman çizelgesi ---
    @staticmethod
    def spread(item, days_ago):
        """Kurgusal talebin geçmişini 'days_ago' gün önce başlayıp bugüne doğru ilerleyen bir zaman çizelgesine yayar."""
        now = timezone.now()
        start = now - timedelta(days=days_ago, hours=3)
        logs = list(ActivityLog.objects.filter(work_request=item).order_by('created_at', 'pk').values_list('pk', flat=True))
        runs = list(TestExecution.objects.filter(test_case__requirement__work_request=item).order_by('executed_at', 'pk').values_list('pk', flat=True))
        span = max(timedelta(hours=2), (now - start) * 0.85)
        step = span / max(len(logs), 1)
        for i, pk in enumerate(logs):
            ActivityLog.objects.filter(pk=pk).update(created_at=start + step * (i + 1))
        for i, pk in enumerate(runs):
            when = start + span * ((i + 1) / (len(runs) + 1)) + span * 0.1
            TestExecution.objects.filter(pk=pk).update(executed_at=min(when, now))
        for defect in Defect.objects.filter(execution__test_case__requirement__work_request=item):
            Defect.objects.filter(pk=defect.pk).update(created_at=min(defect.execution.executed_at + timedelta(minutes=20), now))
            if defect.fix_submitted_at:
                Defect.objects.filter(pk=defect.pk).update(fix_submitted_at=min(defect.execution.executed_at + timedelta(hours=6), now))
        WorkRequest.objects.filter(pk=item.pk).update(created_at=start)
