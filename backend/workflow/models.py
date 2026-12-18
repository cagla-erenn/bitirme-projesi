from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

class WorkRequest(models.Model):

    class Priority(models.TextChoices):
        LOW = ('low', _('Düşük'))
        NORMAL = ('normal', _('Normal'))
        HIGH = ('high', _('Yüksek'))

    class Status(models.TextChoices):
        NEW = ('new', _('Yeni'))
        ANALYSIS = ('analysis', _('Analizde'))
        DEVELOPMENT = ('development', _('Geliştirmede'))
        TESTING = ('testing', _('Testte'))
        COMPLETED = ('completed', _('Tamamlandı'))
    title = models.CharField(_('Başlık'), max_length=150)
    description = models.TextField(_('Açıklama'))
    priority = models.CharField(_('Öncelik'), max_length=10, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(_('Durum'), max_length=20, choices=Status.choices, default=Status.NEW, editable=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='work_requests', verbose_name=_('Oluşturan'))
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='assigned_requests', verbose_name=_('Geliştirici'))
    analyst = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='analysis_requests', verbose_name=_('Analiz sorumlusu'))
    assigned_tester = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='testing_requests', verbose_name=_('Test sorumlusu'))
    development_started_at = models.DateTimeField(null=True, blank=True, editable=False)
    objective = models.TextField(_('Amaç'), blank=True)
    in_scope = models.TextField(_('Kapsam içi'), blank=True)
    out_of_scope = models.TextField(_('Kapsam dışı'), blank=True)
    business_rules = models.TextField(_('İş kuralları'), blank=True, help_text=_('Örnek: E-posta boşsa kayıt oluşturulamaz; hata alanın altında gösterilir.'))
    assumptions = models.TextField(_('Varsayımlar'), blank=True)
    dependencies = models.TextField(_('Bağımlılıklar'), blank=True)
    risks = models.TextField(_('Riskler ve önlemler'), blank=True)
    revision = models.PositiveIntegerField(default=1, editable=False)
    created_at = models.DateTimeField(_('Oluşturulma tarihi'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Güncellenme tarihi'), auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = _('İş talebi')
        verbose_name_plural = _('İş talepleri')

    def __str__(self):
        return f'#{self.pk} {self.title}'

    @property
    def owner_id(self):
        if self.status == self.Status.NEW:
            return self.created_by_id
        if self.status == self.Status.ANALYSIS:
            return self.analyst_id
        if self.status == self.Status.DEVELOPMENT:
            return self.assigned_to_id
        return self.assigned_tester_id or self.analyst_id

class RequestComment(models.Model):
    work_request = models.ForeignKey(WorkRequest, on_delete=models.PROTECT, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    body = models.TextField(_('Yorum'), max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError(_('Yorum geçmişi değiştirilemez; yeni yorum ekleyin.'))
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(_('Yorum geçmişi silinemez.'))

    def __str__(self):
        return f'Y-{self.pk}: {self.author}'

class Requirement(models.Model):
    work_request = models.ForeignKey(WorkRequest, on_delete=models.PROTECT, related_name='requirements')
    title = models.CharField(_('Başlık'), max_length=150)
    description = models.TextField(_('Gereksinim açıklaması'))
    acceptance_criteria = models.TextField(_('Kabul kriterleri'))
    version = models.PositiveIntegerField(default=1, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'G-{self.pk}: {self.title}'

class TestCase(models.Model):
    requirement = models.ForeignKey(Requirement, on_delete=models.PROTECT, related_name='test_cases')
    title = models.CharField(_('Senaryo başlığı'), max_length=150)
    preconditions = models.TextField(_('Ön koşullar'), blank=True)
    steps = models.TextField(_('Test adımları'), help_text=_('Her adımı ayrı satıra yazın.'))
    expected_result = models.TextField(_('Beklenen sonuç'))
    version = models.PositiveIntegerField(default=1, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'TS-{self.pk}: {self.title}'

class TestExecution(models.Model):

    class Result(models.TextChoices):
        PASSED = ('passed', _('Geçti'))
        FAILED = ('failed', _('Kaldı'))
        BLOCKED = ('blocked', _('Engellendi'))
    test_case = models.ForeignKey(TestCase, on_delete=models.PROTECT, related_name='executions')
    result = models.CharField(_('Sonuç'), max_length=10, choices=Result.choices)
    actual_result = models.TextField(_('Gerçekleşen sonuç'))
    environment = models.CharField(_('Test ortamı'), max_length=120, default='Yerel demo')
    case_version = models.PositiveIntegerField()
    requirement_version = models.PositiveIntegerField()
    snapshot = models.JSONField(editable=False)
    executed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    executed_at = models.DateTimeField(auto_now_add=True)
    retested_defect = models.ForeignKey('Defect', on_delete=models.PROTECT, null=True, blank=True, related_name='retests')
    fix_attempt = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ['-id']

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError(_('Geçmiş test sonuçları değiştirilemez. Yeni sonuç kaydedin.'))
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(_('Test geçmişi silinemez.'))

    def __str__(self):
        return f'TÇ-{self.pk}: {self.get_result_display()}'

class Defect(models.Model):

    class Status(models.TextChoices):
        OPEN = ('open', _('Açık'))
        RETEST = ('retest', _('Yeniden test bekliyor'))
        CLOSED = ('closed', _('Kapalı'))

    class Severity(models.TextChoices):
        LOW = ('low', _('Düşük'))
        MEDIUM = ('medium', _('Orta'))
        HIGH = ('high', _('Yüksek'))
        CRITICAL = ('critical', _('Kritik'))
    execution = models.ForeignKey(TestExecution, on_delete=models.PROTECT, related_name='defects')
    title = models.CharField(_('Hata başlığı'), max_length=150)
    description = models.TextField(_('Hata açıklaması ve tekrar adımları'))
    severity = models.CharField(_('Önem derecesi'), max_length=10, choices=Severity.choices, default=Severity.MEDIUM)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='assigned_defects', verbose_name=_('Atanan geliştirici'))
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    fix_notes = models.TextField(_('Düzeltme açıklaması'), blank=True)
    fix_attempt = models.PositiveIntegerField(default=0)
    fix_submitted_at = models.DateTimeField(null=True, blank=True)
    closed_by_run = models.ForeignKey(TestExecution, on_delete=models.PROTECT, null=True, blank=True, related_name='closed_defects')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return f'H-{self.pk}: {self.title}'

class ActivityLog(models.Model):
    work_request = models.ForeignKey(WorkRequest, on_delete=models.PROTECT, related_name='activities')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    message = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError(_('İşlem geçmişi değiştirilemez.'))
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(_('İşlem geçmişi silinemez.'))
