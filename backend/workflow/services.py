from django.utils.translation import gettext as _
'All application writes go through these validated, transactional operations.'
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.db.models import OuterRef, Subquery
from .models import ActivityLog, Defect, Requirement, TestCase, TestExecution, WorkRequest, RequestComment
from .permissions import can_edit_request, require_role, role, visible_requests, require_owner

class StaleUpdate(ValidationError):
    """A conflict, rather than a field error; API maps it to HTTP 409."""

def check_revision(item, expected_revision):
    if expected_revision is not None and item.revision != expected_revision:
        raise StaleUpdate(_('Talep başka bir kullanıcı tarafından güncellendi. Yeni veriyi yükleyin.'))

def locked_request(user, pk):
    if not visible_requests(user).filter(pk=pk).exists():
        raise PermissionDenied(_('Bu talebe erişiminiz yok.'))
    return WorkRequest.objects.select_for_update().get(pk=pk)

def log(item, user, text):
    ActivityLog.objects.create(work_request=item, actor=user, message=text)
    item.revision += 1
    item.save(update_fields=['revision', 'updated_at'])

def validate_developer(user):
    if user is not None and (not user.is_active or role(user) != 'developer'):
        raise ValidationError(_('Atanacak kişi aktif bir geliştirici olmalıdır.'))

def validate_tester(user):
    if user is not None and (not user.is_active or role(user) not in ('analyst', 'manager')):
        raise ValidationError(_('Test sorumlusu aktif bir analist veya yönetici olmalıdır.'))

def invalidate(item, user, *, requirement=None, case=None):
    defects = Defect.objects.filter(execution__test_case__requirement__work_request=item)
    if requirement:
        defects = defects.filter(execution__test_case__requirement=requirement)
    if case:
        defects = defects.filter(execution__test_case=case)
    for defect in defects.exclude(status=Defect.Status.OPEN):
        defect.status = Defect.Status.OPEN
        defect.closed_by_run = None
        defect.save(update_fields=['status', 'closed_by_run'])
        ActivityLog.objects.create(work_request=item, actor=user, message=_('H-{v0}: İçerik değişikliği nedeniyle yeniden açıldı.').format(v0=defect.pk))
    if item.status == WorkRequest.Status.COMPLETED:
        item.status = WorkRequest.Status.TESTING
        item.save(update_fields=['status', 'updated_at'])
        ActivityLog.objects.create(work_request=item, actor=user, message=_('İçerik değişikliği nedeniyle talep yeniden Testte durumuna alındı.'))

@transaction.atomic
def create_request(user, data):
    require_role(user, 'requester', 'analyst', 'manager')
    allowed = {k: data[k] for k in ('title', 'description', 'priority')}
    item = WorkRequest(created_by=user, **allowed)
    item.title = item.title.strip()
    item.description = item.description.strip()
    item.full_clean()
    item.save()
    log(item, user, _('İş talebi oluşturuldu.'))
    return item

@transaction.atomic
def edit_request(user, pk, data, revision):
    item = locked_request(user, pk)
    if not can_edit_request(user, item):
        raise PermissionDenied(_('Talep bu aşamada sizin tarafınızdan değiştirilemez.'))
    if item.revision != revision:
        raise StaleUpdate(_('Talep değişmiş. Sayfayı yenileyip tekrar deneyin.'))
    fields = ['title', 'description', 'priority']
    if role(user) in ('manager', 'analyst'):
        fields += ['assigned_to', 'assigned_tester', 'objective', 'in_scope', 'out_of_scope', 'business_rules', 'assumptions', 'dependencies', 'risks']
        data = {**data, 'assigned_tester': data.get('assigned_tester', item.assigned_tester)}
        validate_developer(data.get('assigned_to'))
        validate_tester(data.get('assigned_tester'))
    semantic_change = any((getattr(item, k) != data.get(k, '') for k in fields if k not in ('priority', 'assigned_to', 'assigned_tester')))
    changed = any((getattr(item, k) != data.get(k, '') for k in fields))
    for k in fields:
        setattr(item, k, data.get(k, ''))
    item.title = item.title.strip()
    item.description = item.description.strip()
    item.full_clean()
    item.save()
    if semantic_change:
        for req in item.requirements.all():
            req.version += 1
            req.save(update_fields=['version', 'updated_at'])
        invalidate(item, user)
    if changed:
        log(item, user, _('Talep / analiz bilgileri güncellendi.') + (_(' Eski test sonuçları geçersiz kılındı.') if semantic_change else ''))
    return item

@transaction.atomic
def add_comment(user, request_id, body):
    require_role(user, 'manager', 'analyst', 'developer', 'requester')
    item = locked_request(user, request_id)
    if len(body.strip()) > 3000:
        raise ValidationError(_('Yorum en fazla 3000 karakter olmalıdır.'))
    comment = RequestComment(work_request=item, author=user, body=body.strip())
    comment.full_clean()
    comment.save()
    log(item, user, _('Y-{v0}: Talebe yorum eklendi.').format(v0=comment.pk))
    return comment

def traceability_data(item):
    """Requirement coverage includes empty requirements and only the latest result per case."""
    rows = case_rows(item)
    defects = list(Defect.objects.filter(execution__test_case__requirement__work_request=item).select_related('execution__test_case', 'assigned_to', 'closed_by_run'))
    defects_by_case = {}
    for defect in defects:
        defects_by_case.setdefault(defect.execution.test_case_id, []).append(defect)
    rows_by_requirement = {}
    for row in rows:
        row['defects'] = defects_by_case.get(row['case'].pk, [])
        row['unresolved_count'] = sum((d.status != 'closed' for d in row['defects']))
        rows_by_requirement.setdefault(row['case'].requirement_id, []).append(row)
    requirements = []
    for req in item.requirements.all():
        related_rows = rows_by_requirement.get(req.pk, [])
        requirements.append({'requirement': req, 'cases': related_rows, 'all_passed': bool(related_rows) and all((r['state'] == 'passed' for r in related_rows))})
    covered = sum((bool(r['cases']) for r in requirements))
    total = len(requirements)
    return {'trace_requirements': requirements, 'requirement_total': total, 'covered': covered, 'coverage': round(100 * covered / total) if total else 0, 'case_total': len(rows), 'passed_count': sum((r['state'] == 'passed' for r in rows)), 'unresolved_total': sum((d.status != 'closed' for d in defects)), 'passed_requirements': sum((r['all_passed'] for r in requirements))}

@transaction.atomic
def save_requirement(user, request_id, data, *, pk=None, version=None):
    require_role(user, 'manager', 'analyst')
    item = locked_request(user, request_id)
    require_owner(user, item)
    req = Requirement.objects.get(pk=pk, work_request=item) if pk else Requirement(work_request=item)
    if pk and req.version != version:
        raise StaleUpdate(_('Gereksinim değişmiş. Sayfayı yenileyin.'))
    fields = ['title', 'description', 'acceptance_criteria']
    changed = not pk or any((getattr(req, k) != data[k] for k in fields))
    for k in fields:
        setattr(req, k, data[k].strip())
    if pk and changed:
        req.version += 1
    req.full_clean()
    req.save()
    if changed:
        invalidate(item, user, requirement=req)
        log(item, user, _('G-{v0}: Gereksinim {v1} (v{v2}).').format(v0=req.pk, v1=_('güncellendi') if pk else _('eklendi'), v2=req.version))
    return req

@transaction.atomic
def save_case(user, requirement_id, data, *, pk=None, version=None, requirement_version=None):
    require_role(user, 'manager', 'analyst')
    req = Requirement.objects.get(pk=requirement_id)
    item = locked_request(user, req.work_request_id)
    require_owner(user, item)
    req.refresh_from_db()
    if req.version != requirement_version:
        raise StaleUpdate(_('Gereksinim değişmiş. Sayfayı yenileyin.'))
    case = TestCase.objects.get(pk=pk, requirement=req) if pk else TestCase(requirement=req)
    if pk and case.version != version:
        raise StaleUpdate(_('Test senaryosu değişmiş. Sayfayı yenileyin.'))
    fields = ['title', 'preconditions', 'steps', 'expected_result']
    changed = not pk or any((getattr(case, k) != data[k] for k in fields))
    for k in fields:
        setattr(case, k, data[k].strip())
    if pk and changed:
        case.version += 1
    case.full_clean()
    case.save()
    if changed:
        invalidate(item, user, case=case)
        log(item, user, _('TS-{v0}: Test senaryosu {v1} (v{v2}).').format(v0=case.pk, v1=_('güncellendi') if pk else _('eklendi'), v2=case.version))
    return case

def case_rows(item):
    """One row per case; latest execution wins, including blocked/stale results."""
    rows = []
    last_id = TestExecution.objects.filter(test_case_id=OuterRef('pk')).order_by('-id').values('id')[:1]
    cases = list(TestCase.objects.filter(requirement__work_request=item).select_related('requirement').annotate(latest_id=Subquery(last_id)))
    latest_by_id = TestExecution.objects.filter(pk__in=[c.latest_id for c in cases if c.latest_id]).select_related('executed_by').in_bulk()
    for case in cases:
        latest = latest_by_id.get(case.latest_id)
        current = bool(latest and latest.case_version == case.version and (latest.requirement_version == case.requirement.version))
        state = latest.result if current else 'stale' if latest else 'pending'
        labels = {'passed': _('Geçti'), 'failed': _('Kaldı'), 'blocked': _('Engellendi'), 'stale': _('Yeniden test gerekli'), 'pending': _('Çalıştırılmadı')}
        rows.append({'case': case, 'latest': latest, 'state': state, 'label': labels[state], 'current': current})
    return rows

def completion_issues(item):
    issues = []
    reqs = list(item.requirements.prefetch_related('test_cases'))
    if not reqs:
        issues.append(_('En az bir gereksinim tanımlanmalı.'))
    for req in reqs:
        if not req.test_cases.all():
            issues.append(_('G-{v0}: En az bir test senaryosu gerekli.').format(v0=req.pk))
    rows = case_rows(item)
    for row in rows:
        if row['state'] != 'passed':
            issues.append(_('TS-{v0}: {v1}.').format(v0=row['case'].pk, v1=row['label']))
    if Defect.objects.filter(execution__test_case__requirement__work_request=item).exclude(status='closed').exists():
        issues.append(_('Açık veya yeniden test bekleyen hatalar var.'))
    return issues
TRANSITIONS = {'new': ['analysis'], 'analysis': ['development'], 'development': ['testing'], 'testing': ['development', 'completed'], 'completed': ['testing']}

def transition_issues(item, target):
    """One rule source for the API, HTML views and every status mutation."""
    if target not in TRANSITIONS.get(item.status, []):
        return [_('Bu durum geçişine izin verilmiyor.')]
    issues = []
    if target == 'development':
        if not item.requirements.exists():
            issues.append(_('Geliştirmeye geçmeden önce gereksinim ekleyin.'))
        if not item.objective.strip():
            issues.append(_('Geliştirmeye geçmeden önce analiz amacını doldurun.'))
        if not item.in_scope.strip():
            issues.append(_('Geliştirmeye geçmeden önce kapsam içini doldurun.'))
        if not item.assigned_to_id:
            issues.append(_('Geliştirmeye geçmeden önce geliştirici atayın.'))
        else:
            try:
                validate_developer(item.assigned_to)
            except ValidationError as error:
                issues.extend(error.messages)
        if not item.assigned_tester_id:
            issues.append(_('Geliştirmeye geçmeden önce test sorumlusu atayın.'))
        else:
            try:
                validate_tester(item.assigned_tester)
            except ValidationError as error:
                issues.extend(error.messages)
    if target == 'testing':
        if item.status == 'development' and not item.development_started_at:
            issues.append(_('Atanan geliştirici önce çalışmaya başlamalı.'))
        reqs = item.requirements.prefetch_related('test_cases')
        if not reqs.exists() or any(not req.test_cases.all() for req in reqs):
            issues.append(_('Teste geçmeden önce her gereksinime test senaryosu ekleyin.'))
    if target == 'completed':
        issues.extend(completion_issues(item))
    return issues

@transaction.atomic
def change_status(user, pk, target, *, expected_revision=None):
    item = locked_request(user, pk)
    check_revision(item, expected_revision)
    r = role(user)
    if target not in TRANSITIONS.get(item.status, []):
        raise ValidationError(_('Bu durum geçişine izin verilmiyor.'))
    if item.status == 'new' and target == 'analysis':
        require_role(user, 'manager', 'analyst')
        if item.analyst_id not in (None, user.pk):
            raise PermissionDenied(_('Talebin analiz sorumlusu başka bir kullanıcı.'))
        item.analyst = user
        if not item.assigned_tester_id:
            item.assigned_tester = user
        item.save(update_fields=['analyst', 'assigned_tester'])
    else:
        require_owner(user, item)
    if r not in ('manager', 'analyst'):
        if not (r == 'developer' and item.assigned_to_id == user.pk and (item.status == 'development') and (target == 'testing')):
            raise PermissionDenied(_('Bu durum değişikliği için yetkiniz yok.'))
    problems = transition_issues(item, target)
    if problems:
        raise ValidationError(problems)
    if item.status == 'completed' and target == 'testing':
        for req in item.requirements.all():
            req.version += 1
            req.save(update_fields=['version', 'updated_at'])
        invalidate(item, user)
    old = item.get_status_display()
    item.status = target
    if target == 'development':
        item.development_started_at = None
        item.save(update_fields=['development_started_at'])
    item.save(update_fields=['status', 'updated_at'])
    log(item, user, _('Durum: {v0} → {v1}.').format(v0=old, v1=item.get_status_display()))
    return item

@transaction.atomic
def record_execution(user, case_id, data, *, case_version, requirement_version, defect_id=None, fix_attempt=None):
    require_role(user, 'manager', 'analyst')
    case = TestCase.objects.select_related('requirement').get(pk=case_id)
    item = locked_request(user, case.requirement.work_request_id)
    require_owner(user, item)
    case.refresh_from_db()
    req = Requirement.objects.get(pk=case.requirement_id)
    if item.status != 'testing':
        raise ValidationError(_('Test sonucu kaydetmek için talep Testte durumunda olmalı.'))
    if case.version != case_version or req.version != requirement_version:
        raise StaleUpdate(_('Senaryo veya gereksinim değişmiş. Sayfayı yenileyip testi tekrar uygulayın.'))
    defect = None
    if defect_id:
        defect = Defect.objects.select_related('execution').get(pk=defect_id)
        if defect.execution.test_case_id != case.pk or defect.status != 'retest' or (not defect.fix_submitted_at):
            raise ValidationError(_('Bu hata için geçerli bir yeniden test isteği yok.'))
        if defect.fix_attempt != fix_attempt:
            raise StaleUpdate(_('Düzeltme güncellenmiş. Sayfayı yenileyip güncel düzeltmeyi test edin.'))
    run = TestExecution(test_case=case, executed_by=user, result=data['result'], actual_result=data['actual_result'].strip(), environment=data['environment'].strip(), case_version=case.version, requirement_version=req.version, retested_defect=defect, fix_attempt=defect.fix_attempt if defect else None, snapshot={'requirement_id': req.pk, 'requirement_title': req.title, 'requirement_description': req.description, 'acceptance_criteria': req.acceptance_criteria, 'title': case.title, 'preconditions': case.preconditions, 'steps': case.steps, 'expected_result': case.expected_result, 'analysis': {name: getattr(item, name) for name in ('title', 'description', 'objective', 'in_scope', 'out_of_scope', 'business_rules', 'assumptions', 'dependencies', 'risks')}})
    run.full_clean()
    run.save()
    if defect:
        if run.result == 'passed':
            defect.status = 'closed'
            defect.closed_by_run = run
        elif run.result == 'failed':
            defect.status = 'open'
            defect.closed_by_run = None
        defect.save(update_fields=['status', 'closed_by_run'])
        log(item, user, _('H-{v0}: Yeniden test {v1}, hata {v2}.').format(v0=defect.pk, v1=run.get_result_display(), v2=defect.get_status_display()))
    log(item, user, _('TS-{v0}: {v1} (TÇ-{v2}, senaryo v{v3}, gereksinim v{v4}).').format(v0=case.pk, v1=run.get_result_display(), v2=run.pk, v3=case.version, v4=req.version))
    return run

@transaction.atomic
def create_defect(user, execution_id, data):
    require_role(user, 'manager', 'analyst')
    run = TestExecution.objects.select_related('test_case__requirement').get(pk=execution_id)
    item = locked_request(user, run.test_case.requirement.work_request_id)
    require_owner(user, item)
    if run.result != 'failed':
        raise ValidationError(_('Yalnızca başarısız test sonucuna hata bağlanabilir.'))
    validate_developer(data.get('assigned_to'))
    defect = Defect(execution=run, created_by=user, **{k: data[k] for k in ('title', 'description', 'severity', 'assigned_to')})
    defect.title = defect.title.strip()
    defect.description = defect.description.strip()
    defect.full_clean()
    defect.save()
    if item.status == 'completed':
        item.status = 'testing'
        item.save(update_fields=['status', 'updated_at'])
    log(item, user, _('H-{v0}: Hata oluşturuldu: {v1}.').format(v0=defect.pk, v1=defect.title))
    return defect

@transaction.atomic
def assign_defect(user, pk, developer, *, expected_revision=None):
    require_role(user, 'manager', 'analyst')
    defect = Defect.objects.select_related('execution__test_case__requirement').get(pk=pk)
    item = locked_request(user, defect.execution.test_case.requirement.work_request_id)
    check_revision(item, expected_revision)
    require_owner(user, item)
    defect.refresh_from_db()
    validate_developer(developer)
    defect.assigned_to = developer
    defect.full_clean()
    defect.save(update_fields=['assigned_to'])
    log(item, user, _('H-{v0}: Geliştirici ataması güncellendi.').format(v0=defect.pk))
    return defect

@transaction.atomic
def submit_fix(user, pk, notes, *, expected_revision=None):
    defect = Defect.objects.select_related('execution__test_case__requirement').get(pk=pk)
    item = locked_request(user, defect.execution.test_case.requirement.work_request_id)
    check_revision(item, expected_revision)
    defect.refresh_from_db()
    if role(user) != 'developer' or defect.assigned_to_id != user.pk:
        raise PermissionDenied(_('Düzeltmeyi yalnızca hatanın atandığı geliştirici bildirebilir.'))
    if defect.status != 'open':
        raise ValidationError(_('Yalnızca açık hataya düzeltme gönderilebilir.'))
    if not notes.strip():
        raise ValidationError(_('Düzeltme açıklaması zorunludur.'))
    defect.fix_notes = notes.strip()
    defect.fix_attempt += 1
    defect.fix_submitted_at = timezone.now()
    defect.closed_by_run = None
    defect.status = 'retest'
    defect.full_clean()
    defect.save()
    log(item, user, _('H-{v0}: Düzeltme #{v1} yeniden teste gönderildi. Açıklama: {v2}').format(v0=defect.pk, v1=defect.fix_attempt, v2=notes.strip()[:300]))
    return defect

@transaction.atomic
def start_work(user, pk, expected_revision):
    require_role(user, 'developer')
    item = locked_request(user, pk)
    check_revision(item, expected_revision)
    require_owner(user, item)
    if item.status != 'development':
        raise ValidationError(_('Çalışma yalnızca Geliştirmede aşamasında başlatılabilir.'))
    if item.development_started_at:
        raise StaleUpdate(_('Bu çalışma zaten başlatılmış.'))
    item.development_started_at = timezone.now()
    item.save(update_fields=['development_started_at'])
    log(item, user, _('Atanan geliştirici çalışmaya başladı.'))
    return item

@transaction.atomic
def reassign_owner(user, pk, person, reason, expected_revision):
    require_role(user, 'manager')
    item = locked_request(user, pk)
    check_revision(item, expected_revision)
    if not reason.strip():
        raise ValidationError(_('Sorumlu değişikliği gerekçesi zorunludur.'))
    previous = item.owner_id
    if item.status == 'new':
        raise ValidationError(_('Yeni talep, analist tarafından Analizi üstlen işlemiyle alınmalıdır.'))
    if item.status == 'development':
        validate_developer(person)
        if person is None:
            raise ValidationError(_('Bir geliştirici seçin.'))
        item.assigned_to = person
        item.development_started_at = None
        fields = ['assigned_to', 'development_started_at']
    else:
        validate_tester(person)
        if person is None:
            raise ValidationError(_('Bir sorumlu seçin.'))
        field = 'analyst' if item.status == 'analysis' else 'assigned_tester'
        setattr(item, field, person)
        fields = [field]
    item.save(update_fields=fields)
    log(item, user, _('Sorumlu değiştirildi: kullanıcı #{v0} → #{v1}. Gerekçe: {v2}').format(v0=previous, v1=person.pk, v2=reason.strip()[:300]))
    return item
