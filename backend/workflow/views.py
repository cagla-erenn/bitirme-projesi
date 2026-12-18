from django.utils.translation import gettext as _
import csv
from collections import Counter
from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from . import services
from .forms import AssignForm, CaseForm, CommentForm, DefectForm, ExecutionForm, FixForm, RequestForm, RequirementForm, UserForm
from .models import Defect, Requirement, TestCase, TestExecution, WorkRequest
from .permissions import ROLES, can_edit_request, require_role, role, visible_requests

def scoped_request(user, pk):
    return get_object_or_404(visible_requests(user), pk=pk)

def scoped_case(user, pk):
    return get_object_or_404(TestCase.objects.select_related('requirement__work_request'), pk=pk, requirement__work_request__in=visible_requests(user))

def scoped_run(user, pk):
    return get_object_or_404(TestExecution.objects.select_related('test_case__requirement__work_request', 'executed_by'), pk=pk, test_case__requirement__work_request__in=visible_requests(user))

def scoped_defect(user, pk):
    return get_object_or_404(Defect.objects.select_related('execution__test_case__requirement__work_request', 'assigned_to', 'created_by', 'closed_by_run'), pk=pk, execution__test_case__requirement__work_request__in=visible_requests(user))

def error_on(form, exc):
    for message in exc.messages:
        form.add_error(None, message)

def form_page(request, form, title, item=None, note='', cancel=None):
    return render(request, 'workflow/form.html', {'form': form, 'title': title, 'item': item, 'note': note, 'cancel': cancel or (f'/talepler/{item.pk}/' if item else '/')})

def filtered_requests(request):
    qs = visible_requests(request.user)
    q = request.GET.get('q', '').strip()[:150]
    if q:
        condition = Q(title__icontains=q)
        if q.lstrip('#').isdigit():
            condition |= Q(pk=int(q.lstrip('#')))
        qs = qs.filter(condition)
    status, priority = (request.GET.get('status', ''), request.GET.get('priority', ''))
    if status in WorkRequest.Status.values:
        qs = qs.filter(status=status)
    if priority in WorkRequest.Priority.values:
        qs = qs.filter(priority=priority)
    return qs

@login_required
def dashboard(request):
    qs = visible_requests(request.user)
    counts = Counter()
    for item in qs:
        counts.update((row['state'] for row in services.case_rows(item)))
    defects = Defect.objects.filter(execution__test_case__requirement__work_request__in=qs)
    return render(request, 'workflow/dashboard.html', {'request_count': qs.count(), 'completed_count': qs.filter(status='completed').count(), 'open_defects': defects.exclude(status='closed').count(), 'case_total': sum(counts.values()), 'passed': counts['passed'], 'failed': counts['failed'], 'blocked': counts['blocked'], 'pending': counts['pending'] + counts['stale'], 'recent': qs[:6], 'pass_rate': round(100 * counts['passed'] / sum(counts.values())) if counts else 0})

@login_required
def request_list(request):
    page = Paginator(filtered_requests(request), 20).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'workflow/request_list.html', {'page': page, 'statuses': WorkRequest.Status.choices, 'priorities': WorkRequest.Priority.choices, 'params': params.urlencode()})

@login_required
def request_create(request):
    require_role(request.user, 'requester', 'analyst', 'manager')
    form = RequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            item = services.create_request(request.user, form.cleaned_data)
        except ValidationError as exc:
            error_on(form, exc)
        else:
            messages.success(request, _('İş talebi oluşturuldu.'))
            return redirect('workflow:request_detail', pk=item.pk)
    return form_page(request, form, _('Yeni iş talebi'))

@login_required
def request_edit(request, pk):
    item = scoped_request(request.user, pk)
    if not can_edit_request(request.user, item):
        raise PermissionDenied
    form = RequestForm(request.POST or None, instance=item, advanced=role(request.user) in ('manager', 'analyst'))
    if request.method == 'POST' and form.is_valid():
        try:
            services.edit_request(request.user, pk, form.cleaned_data, form.cleaned_data.get('revision'))
        except ValidationError as exc:
            error_on(form, exc)
        else:
            messages.success(request, _('Talep güncellendi.'))
            return redirect('workflow:request_detail', pk=pk)
    return form_page(request, form, _('Talep ve analiz bilgileri'), item, _('Başlık, açıklama veya analiz kapsamı değişirse eski test sonuçları güncel kabul edilmez.'))

@login_required
def request_detail(request, pk):
    item = scoped_request(request.user, pk)
    reqs = item.requirements.prefetch_related('test_cases')
    transitions = []
    r = role(request.user)
    if r in ('analyst', 'manager'):
        transitions = services.TRANSITIONS.get(item.status, [])
    elif r == 'developer' and item.assigned_to_id == request.user.pk and (item.status == 'development'):
        transitions = ['testing']
    labels = dict(WorkRequest.Status.choices)
    return render(request, 'workflow/request_detail.html', {'item': item, 'requirements': reqs, 'rows': services.case_rows(item), 'issues': services.completion_issues(item), 'can_edit': can_edit_request(request.user, item), 'transitions': [(s, labels[s]) for s in transitions], 'defects': Defect.objects.filter(execution__test_case__requirement__work_request=item).select_related('assigned_to', 'execution'), 'activities': item.activities.select_related('actor')[:100], 'comment_form': CommentForm(), 'comment_page': Paginator(item.comments.select_related('author'), 20).get_page(request.GET.get('comments_page'))})

@login_required
@require_POST
def comment_create(request, pk):
    item = scoped_request(request.user, pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        try:
            services.add_comment(request.user, pk, form.cleaned_data['body'])
        except ValidationError as exc:
            error_on(form, exc)
        else:
            messages.success(request, _('Yorum eklendi.'))
            return redirect(reverse('workflow:request_detail', args=[pk]) + '#yorumlar')
    return form_page(request, form, _('Yorum ekle'), item, _('Yorumlar ekip iletişimi içindir. İş kuralı değişiklikleri analiz veya gereksinim alanlarından yapılmalıdır.'))

@login_required
def traceability_report(request, pk):
    item = scoped_request(request.user, pk)
    return render(request, 'workflow/traceability.html', {'item': item, 'generated_at': timezone.now(), 'issues': services.completion_issues(item), **services.traceability_data(item)})

@login_required
def traceability_csv(request, pk):
    item = scoped_request(request.user, pk)
    data = services.traceability_data(item)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="izlenebilirlik_{item.pk}.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow([_('Talep'), _('Gereksinim no'), _('Gereksinim'), _('G sürümü'), _('Senaryo no'), _('Senaryo'), _('TS sürümü'), _('Güncel durum'), _('Son çalıştırma'), _('Sonuç G sürümü'), _('Sonuç TS sürümü'), _('Hata kayıtları'), _('Kapatılmamış hata')])
    for entry in data['trace_requirements']:
        req = entry['requirement']
        for row in entry['cases'] or [None]:
            case = row['case'] if row else None
            run = row['latest'] if row else None
            values = [f'İT-{item.pk}', f'G-{req.pk}', req.title, req.version, _('TS-{v0}').format(v0=case.pk) if case else '', case.title if case else '', case.version if case else '', row['label'] if row else _('Senaryo eksik'), _('TÇ-{v0}').format(v0=run.pk) if run else '', run.requirement_version if run else '', run.case_version if run else '', '; '.join((f'H-{d.pk}: {d.get_status_display()}' for d in row['defects'])) if row else '', row['unresolved_count'] if row else 0]
            writer.writerow([csv_cell(v) for v in values])
    return response

@login_required
@require_POST
def request_transition(request, pk):
    scoped_request(request.user, pk)
    try:
        services.change_status(request.user, pk, request.POST.get('status'))
    except ValidationError as exc:
        for message in exc.messages:
            messages.error(request, message)
    else:
        messages.success(request, _('Talep durumu güncellendi.'))
    return redirect('workflow:request_detail', pk=pk)

@login_required
def requirement_form(request, request_id, pk=None):
    require_role(request.user, 'analyst', 'manager')
    item = scoped_request(request.user, request_id)
    req = get_object_or_404(Requirement, pk=pk, work_request=item) if pk else None
    form = RequirementForm(request.POST or None, instance=req, initial={'version': req.version if req else 0})
    if request.method == 'POST' and form.is_valid():
        try:
            services.save_requirement(request.user, item.pk, form.cleaned_data, pk=pk, version=form.cleaned_data['version'])
        except ValidationError as exc:
            error_on(form, exc)
        else:
            messages.success(request, _('Gereksinim kaydedildi.'))
            return redirect('workflow:request_detail', pk=item.pk)
    return form_page(request, form, _('Gereksinimi düzenle') if pk else _('Yeni gereksinim'), item, _('Gereksinim güncellendiğinde sürümü artar; ilişkili senaryolar yeniden test edilmelidir.'))

@login_required
def case_form(request, requirement_id, pk=None):
    require_role(request.user, 'analyst', 'manager')
    req = get_object_or_404(Requirement.objects.select_related('work_request'), pk=requirement_id, work_request__in=visible_requests(request.user))
    case = get_object_or_404(TestCase, pk=pk, requirement=req) if pk else None
    form = CaseForm(request.POST or None, instance=case, initial={'version': case.version if case else 0, 'requirement_version': req.version})
    if request.method == 'POST' and form.is_valid():
        try:
            case = services.save_case(request.user, req.pk, form.cleaned_data, pk=pk, version=form.cleaned_data['version'], requirement_version=form.cleaned_data['requirement_version'])
        except ValidationError as exc:
            error_on(form, exc)
        else:
            messages.success(request, _('Test senaryosu kaydedildi.'))
            return redirect('workflow:case_detail', pk=case.pk)
    return form_page(request, form, _('Senaryoyu düzenle') if pk else _('Yeni test senaryosu'), req.work_request, _('G-{v0}: {v1}. Beklenen sonuç, testin geçip geçmediğini değerlendirmek için kullanılır.').format(v0=req.pk, v1=req.title))

@login_required
def case_detail(request, pk):
    case = scoped_case(request.user, pk)
    rows = services.case_rows(case.requirement.work_request)
    row = next((r for r in rows if r['case'].pk == pk))
    return render(request, 'workflow/case_detail.html', {'case': case, 'item': case.requirement.work_request, 'row': row, 'runs': case.executions.select_related('executed_by', 'retested_defect')})

@login_required
def execution_create(request, case_id, defect_id=None):
    require_role(request.user, 'analyst', 'manager')
    case = scoped_case(request.user, case_id)
    defect = scoped_defect(request.user, defect_id) if defect_id else None
    if defect and (defect.execution.test_case_id != case.pk or defect.status != 'retest'):
        raise PermissionDenied(_('Hata bu senaryo için yeniden test beklemiyor.'))
    form = ExecutionForm(request.POST or None, initial={'case_version': case.version, 'requirement_version': case.requirement.version, 'fix_attempt': defect.fix_attempt if defect else None})
    if request.method == 'POST' and form.is_valid():
        try:
            run = services.record_execution(request.user, case.pk, form.cleaned_data, case_version=form.cleaned_data['case_version'], requirement_version=form.cleaned_data['requirement_version'], defect_id=defect_id, fix_attempt=form.cleaned_data.get('fix_attempt'))
        except ValidationError as exc:
            error_on(form, exc)
        else:
            messages.success(request, _('Test sonucu kaydedildi.'))
            return redirect('workflow:execution_detail', pk=run.pk)
    note = _('TS-{v0}: {v1}. Testi hedef uygulamada manuel uygulayın. Sonuç geçmişi değiştirilemez.').format(v0=case.pk, v1=case.title)
    if defect:
        note += _(' H-{v0} için düzeltme #{v1}: {v2}').format(v0=defect.pk, v1=defect.fix_attempt, v2=defect.fix_notes)
    return render(request, 'workflow/execution_form.html', {'form': form, 'title': _('Yeniden test') if defect else _('Test sonucu kaydet'), 'note': note, 'item': case.requirement.work_request, 'case': case, 'cancel': f'/senaryolar/{case.pk}/'})

@login_required
def execution_detail(request, pk):
    run = scoped_run(request.user, pk)
    return render(request, 'workflow/execution_detail.html', {'run': run, 'item': run.test_case.requirement.work_request, 'current': run.case_version == run.test_case.version and run.requirement_version == run.test_case.requirement.version})

@login_required
def defect_create(request, execution_id):
    require_role(request.user, 'analyst', 'manager')
    run = scoped_run(request.user, execution_id)
    if run.result != 'failed':
        raise PermissionDenied(_('Yalnızca başarısız sonuçtan hata oluşturulabilir.'))
    form = DefectForm(request.POST or None, initial={'title': run.snapshot['title'], 'description': run.actual_result})
    if request.method == 'POST' and form.is_valid():
        try:
            defect = services.create_defect(request.user, run.pk, form.cleaned_data)
        except ValidationError as exc:
            error_on(form, exc)
        else:
            messages.success(request, _('Hata kaydı oluşturuldu.'))
            return redirect('workflow:defect_detail', pk=defect.pk)
    return form_page(request, form, _('Yeni hata kaydı'), run.test_case.requirement.work_request, _('Hata, başarısız TÇ-{v0} sonucuna bağlanacak.').format(v0=run.pk))

@login_required
def defect_list(request):
    qs = Defect.objects.filter(execution__test_case__requirement__work_request__in=visible_requests(request.user)).select_related('assigned_to', 'execution__test_case__requirement__work_request')
    state = request.GET.get('status', '')
    if state in Defect.Status.values:
        qs = qs.filter(status=state)
    return render(request, 'workflow/defect_list.html', {'defects': qs, 'statuses': Defect.Status.choices})

@login_required
def defect_detail(request, pk):
    defect = scoped_defect(request.user, pk)
    return render(request, 'workflow/defect_detail.html', {'defect': defect, 'item': defect.execution.test_case.requirement.work_request, 'can_fix': role(request.user) == 'manager' or (role(request.user) == 'developer' and defect.assigned_to_id == request.user.pk)})

@login_required
def defect_fix(request, pk):
    defect = scoped_defect(request.user, pk)
    if not (role(request.user) == 'manager' or (role(request.user) == 'developer' and defect.assigned_to_id == request.user.pk)):
        raise PermissionDenied
    form = FixForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.submit_fix(request.user, pk, form.cleaned_data['fix_notes'])
        except ValidationError as exc:
            error_on(form, exc)
        else:
            messages.success(request, _('Düzeltme yeniden teste gönderildi. Hata testten sonra kapatılabilir.'))
            return redirect('workflow:defect_detail', pk=pk)
    return form_page(request, form, _('H-{v0}: Düzeltme bildir').format(v0=pk), defect.execution.test_case.requirement.work_request)

@login_required
def defect_assign(request, pk):
    require_role(request.user, 'manager', 'analyst')
    defect = scoped_defect(request.user, pk)
    form = AssignForm(request.POST or None, initial={'assigned_to': defect.assigned_to_id})
    if request.method == 'POST' and form.is_valid():
        try:
            services.assign_defect(request.user, pk, form.cleaned_data['assigned_to'])
        except ValidationError as exc:
            error_on(form, exc)
        else:
            return redirect('workflow:defect_detail', pk=pk)
    return form_page(request, form, _('H-{v0}: Geliştirici ata').format(v0=pk), defect.execution.test_case.requirement.work_request)

@login_required
def user_list(request):
    require_role(request.user, 'manager')
    users = get_user_model().objects.prefetch_related('groups').order_by('username')
    return render(request, 'workflow/user_list.html', {'user_rows': [(u, ROLES.get(role(u), _('Rol yok'))) for u in users]})

@login_required
def user_form(request, pk=None):
    require_role(request.user, 'manager')
    User = get_user_model()
    target = get_object_or_404(User, pk=pk) if pk else None
    if target and target.is_superuser and (not request.user.is_superuser):
        raise PermissionDenied(_('Süper kullanıcı hesabını yalnızca süper kullanıcı düzenleyebilir.'))
    initial = {n: getattr(target, n) for n in ('username', 'first_name', 'last_name', 'is_active')} if target else {}
    if target:
        initial['role'] = role(target)
    form = UserForm(request.POST or None, initial=initial, target=target, actor=request.user)
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        user = target or User()
        for k in ('username', 'first_name', 'last_name', 'is_active'):
            setattr(user, k, data[k])
        if data['password']:
            user.set_password(data['password'])
        user.save()
        user.groups.set([Group.objects.get(name=data['role'])])
        if user.pk == request.user.pk and data['password']:
            update_session_auth_hash(request, user)
        messages.success(request, _('Kullanıcı kaydedildi.'))
        return redirect('workflow:user_list')
    return form_page(request, form, _('Kullanıcıyı düzenle') if target else _('Yeni kullanıcı'), cancel='/kullanicilar/')

def csv_cell(value):
    value = str(value)
    return "'" + value if value.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')) else value

@login_required
def export_csv(request):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="talepler.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow([_('No'), _('Başlık'), _('Öncelik'), _('Durum'), _('Oluşturan'), _('Oluşturulma')])
    for item in filtered_requests(request):
        writer.writerow([item.pk, csv_cell(item.title), item.get_priority_display(), item.get_status_display(), csv_cell(item.created_by.username), item.created_at.isoformat()])
    return response
