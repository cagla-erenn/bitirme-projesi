import csv
import io
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.db.models import Q, Count, OuterRef, Subquery, F
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import AuthenticationFailed
from workflow import services
from workflow.forms import UserForm
from workflow.models import WorkRequest, Requirement, TestCase, TestExecution, Defect, ActivityLog
from workflow.permissions import visible_requests, require_role, role, can_edit_request
from . import analytics, serializers as inputs
from .presentation import user_data, request_data, requirement_data, case_data, execution_data, defect_data
from .security import mutation
from django.utils.translation import gettext as _

User = get_user_model()
ANALYSIS_FIELDS = ('objective', 'in_scope', 'out_of_scope', 'business_rules', 'assumptions', 'dependencies', 'risks')


def validate(cls, data, **kwargs):
    serializer = cls(data=data, **kwargs)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def developer(pk):
    person = get_object_or_404(User, pk=pk) if pk is not None else None
    services.validate_developer(person)
    return person


def visible_item(request, pk):
    return get_object_or_404(visible_requests(request.user), pk=pk)


def visible_case(request, pk):
    return get_object_or_404(TestCase.objects.select_related('requirement__work_request').filter(
        requirement__work_request__in=visible_requests(request.user)), pk=pk)


def visible_run(request, pk):
    return get_object_or_404(TestExecution.objects.select_related('executed_by', 'test_case__requirement__work_request').filter(
        test_case__requirement__work_request__in=visible_requests(request.user)), pk=pk)


def visible_defect(request, pk):
    return get_object_or_404(Defect.objects.select_related('assigned_to', 'created_by', 'execution__test_case__requirement__work_request').filter(
        execution__test_case__requirement__work_request__in=visible_requests(request.user)), pk=pk)


def page_data(request, queryset, mapper, *, size=20):
    try:
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', size))
    except (ValueError, TypeError):
        raise ValidationError(_('Sayfa ve sayfa boyutu sayı olmalıdır.'))
    if page < 1 or not 1 <= page_size <= 100:
        raise ValidationError(_('Sayfa en az 1, sayfa boyutu 1–100 arasında olmalıdır.'))
    count = queryset.count()
    start = (page - 1) * page_size
    return {'results': [mapper(x) for x in queryset[start:start + page_size]],
            'count': count, 'page': page, 'page_size': page_size,
            'pages': max(1, (count + page_size - 1) // page_size)}


def request_query(request):
    qs = visible_requests(request.user)
    term = request.query_params.get('search', '').strip()[:150]
    if term:
        query = Q(title__icontains=term) | Q(description__icontains=term)
        if term.removeprefix('İT-').removeprefix('IT-').isdigit():
            query |= Q(pk=int(term.removeprefix('İT-').removeprefix('IT-')))
        qs = qs.filter(query)
    for name, choices in [('status', WorkRequest.Status.values), ('priority', WorkRequest.Priority.values)]:
        value = request.query_params.get(name)
        if value:
            if value not in choices:
                raise ValidationError({name: [_('Geçersiz filtre.')]})
            qs = qs.filter(**{name: value})
    return qs


class CsrfView(APIView):
    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({'csrf_token': get_token(request), 'instance': settings.INSTANCE_ID})


@method_decorator(csrf_protect, name='dispatch')
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        data = validate(inputs.LoginInput, request.data)
        user = authenticate(request, username=data['username'], password=data['password'])
        if user is None or not role(user):
            raise AuthenticationFailed(_('Kullanıcı adı veya parola geçersiz.'))
        login(request, user)
        return Response({'user': user_data(user), 'csrf_token': get_token(request)})


class MeView(APIView):
    def get(self, request):
        return Response({'user': user_data(request.user), 'csrf_token': get_token(request),
                         'instance': settings.INSTANCE_ID, 'database': settings.DATABASES['default']['ENGINE'].split('.')[-1]})


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({'ok': True})


class PasswordView(APIView):
    def post(self, request):
        data = validate(inputs.PasswordInput, request.data)
        form = PasswordChangeForm(request.user, data=data)
        if not form.is_valid():
            raise ValidationError(dict(form.errors))
        user = form.save()
        update_session_auth_hash(request, user)
        return Response({'ok': True})


class WorkflowView(APIView):
    def get(self, request):
        return Response({'stages': [{'id': key, 'label': str(label)} for key, label in WorkRequest.Status.choices],
                         'transitions': services.TRANSITIONS,
                         'gates': {'development': ['requirements', 'analysis', 'developer', 'tester'],
                                   'testing': ['assigned_developer_started', 'case_per_requirement'],
                                   'completed': ['current_latest_pass_per_case', 'no_unresolved_defects']}})


class DashboardView(APIView):
    def get(self, request):
        items = visible_requests(request.user)
        ids = items.values('pk')
        cases = TestCase.objects.filter(requirement__work_request__in=ids)
        last = TestExecution.objects.filter(test_case_id=OuterRef('pk')).order_by('-id')
        cases = cases.annotate(last_result=Subquery(last.values('result')[:1]),
                               last_case_version=Subquery(last.values('case_version')[:1]),
                               last_requirement_version=Subquery(last.values('requirement_version')[:1]))
        current = Q(last_case_version=F('version'), last_requirement_version=F('requirement__version'))
        totals = cases.aggregate(total=Count('id'), passed=Count('id', filter=current & Q(last_result='passed')),
                                 failed=Count('id', filter=current & Q(last_result='failed')),
                                 blocked=Count('id', filter=current & Q(last_result='blocked')),
                                 pending=Count('id', filter=Q(last_result__isnull=True)))
        totals['stale'] = totals['total'] - sum(totals[k] for k in ('passed', 'failed', 'blocked', 'pending'))
        defects = Defect.objects.filter(execution__test_case__requirement__work_request__in=ids)
        status_counts = {key: 0 for key in WorkRequest.Status.values}
        status_counts.update({x['status']: x['n'] for x in items.values('status').annotate(n=Count('id'))})
        owned = Q(status='new') if role(request.user) in ('analyst', 'manager') else Q(status='new', created_by=request.user)
        owned |= Q(status='analysis', analyst=request.user) | Q(status='development', assigned_to=request.user)
        owned |= Q(status='testing', assigned_tester=request.user) | Q(status='testing', assigned_tester__isnull=True, analyst=request.user)
        actions = list(items.filter(owned).exclude(status='completed').order_by('-updated_at')[:6])
        events = ActivityLog.objects.filter(work_request__in=ids).select_related('actor', 'work_request')[:10]
        return Response({'requests': items.count(), 'completed': status_counts['completed'],
                         'status_counts': status_counts, 'test_counts': totals,
                         'pass_rate': round(100 * totals['passed'] / totals['total']) if totals['total'] else 0,
                         'unresolved': defects.exclude(status='closed').count(),
                         'retest_waiting': defects.filter(status='retest').count(),
                         'recent_requests': [request_data(x, request.user) for x in items.order_by('-updated_at')[:6]],
                         'action_queue': [request_data(x, request.user) for x in actions],
                         'recent_activities': [{'id': x.pk, 'request_id': x.work_request_id, 'request_title': x.work_request.title,
                                                'actor': user_data(x.actor), 'message': x.message, 'created_at': x.created_at.isoformat()} for x in events],
                         'my_defects': [defect_data(x) for x in defects.filter(assigned_to=request.user).exclude(status='closed').select_related(
                             'assigned_to', 'created_by', 'execution__test_case__requirement')[:6]],
                         **analytics.summary(items, ids, defects),
                         'instance': settings.INSTANCE_ID})


class RequestListView(APIView):
    def get(self, request):
        return Response(page_data(request, request_query(request), lambda x: request_data(x, request.user)))

    def post(self, request):
        require_role(request.user, 'requester', 'analyst', 'manager')
        data = validate(inputs.RequestCreateInput, request.data)
        return mutation(request, lambda: request_data(services.create_request(request.user, data), request.user, detail=True), success_status=201)


class RequestDetailView(APIView):
    def get(self, request, pk):
        item = visible_item(request, pk)
        return Response(request_data(item, request.user, detail=True), headers={'ETag': f'"{item.revision}"'})

    def patch(self, request, pk):
        item = visible_item(request, pk)
        if not can_edit_request(request.user, item):
            raise PermissionDenied(_('Bu talebi düzenleme yetkiniz yok.'))
        advanced = role(request.user) in ('analyst', 'manager')
        data = validate(inputs.RequestEditInput, request.data, advanced=advanced)
        revision = data.pop('revision')
        if advanced:
            data['assigned_to'] = developer(data['assigned_to'])
            if 'assigned_tester' in data:
                person = get_object_or_404(User, pk=data['assigned_tester']) if data['assigned_tester'] is not None else None
                services.validate_tester(person)
                data['assigned_tester'] = person
        return mutation(request, lambda: request_data(services.edit_request(request.user, pk, data, revision), request.user, detail=True))


class StatusView(APIView):
    def post(self, request, pk):
        visible_item(request, pk)
        data = validate(inputs.StatusInput, request.data)
        # Role checks also run on receipt replay.
        r = role(request.user)
        if r not in ('analyst', 'manager', 'developer'):
            raise PermissionDenied(_('Durum değiştirme yetkiniz yok.'))
        return mutation(request, lambda: request_data(services.change_status(request.user, pk, data['status'],
                                                                            expected_revision=data['revision']), request.user, detail=True))


class StartWorkView(APIView):
    def post(self, request, pk):
        visible_item(request, pk)
        require_role(request.user, 'developer')
        data = validate(inputs.RevisionInput, request.data)
        return mutation(request, lambda: request_data(services.start_work(request.user, pk, data['revision']), request.user, detail=True))


class ReassignOwnerView(APIView):
    def post(self, request, pk):
        visible_item(request, pk)
        require_role(request.user, 'manager')
        data = validate(inputs.ReassignmentInput, request.data)
        person = get_object_or_404(User, pk=data['person_id'])
        return mutation(request, lambda: request_data(services.reassign_owner(request.user, pk, person, data['reason'], data['revision']), request.user, detail=True))


class AssigneeView(APIView):
    def get(self, request):
        require_role(request.user, 'analyst', 'manager')
        return Response({'results': [user_data(x) for x in User.objects.filter(is_active=True).filter(
            Q(groups__name__in=['analyst', 'manager', 'developer']) | Q(is_superuser=True)).distinct().order_by('username')]})


class RequirementListView(APIView):
    def post(self, request, pk):
        visible_item(request, pk)
        require_role(request.user, 'analyst', 'manager')
        data = validate(inputs.RequirementInput, request.data)
        data.pop('version', None)
        return mutation(request, lambda: requirement_data(services.save_requirement(request.user, pk, data)), success_status=201)


class RequirementDetailView(APIView):
    def patch(self, request, pk):
        require_role(request.user, 'analyst', 'manager')
        req = get_object_or_404(Requirement.objects.filter(work_request__in=visible_requests(request.user)), pk=pk)
        data = validate(inputs.RequirementInput, request.data)
        version = data.pop('version', None)
        if version is None:
            raise ValidationError({'version': [_('Sürüm zorunludur.')]})
        return mutation(request, lambda: requirement_data(services.save_requirement(request.user, req.work_request_id, data, pk=pk, version=version)))


class CaseListView(APIView):
    def post(self, request, pk):
        require_role(request.user, 'analyst', 'manager')
        req = get_object_or_404(Requirement.objects.filter(work_request__in=visible_requests(request.user)), pk=pk)
        data = validate(inputs.CaseInput, request.data)
        version = data.pop('requirement_version')
        data.pop('version', None)
        return mutation(request, lambda: case_data(services.save_case(request.user, req.pk, data, requirement_version=version)), success_status=201)


class CaseDetailView(APIView):
    def get(self, request, pk):
        case = visible_case(request, pk)
        item = case.requirement.work_request
        owns = item.owner_id == request.user.pk and role(request.user) in ('analyst', 'manager')
        return Response(dict(case_data(case, include_history=True), request_status=case.requirement.work_request.status,
                             request_revision=item.revision, can_edit=owns, can_record_test=owns and item.status == 'testing'))

    def patch(self, request, pk):
        require_role(request.user, 'analyst', 'manager')
        case = visible_case(request, pk)
        data = validate(inputs.CaseInput, request.data)
        version = data.pop('version', None)
        if version is None:
            raise ValidationError({'version': [_('Sürüm zorunludur.')]})
        req_version = data.pop('requirement_version')
        return mutation(request, lambda: case_data(services.save_case(request.user, case.requirement_id, data,
                                                                     pk=pk, version=version, requirement_version=req_version)))


class ExecutionListView(APIView):
    def get(self, request, pk):
        case = visible_case(request, pk)
        return Response(page_data(request, case.executions.select_related('executed_by'), lambda x: execution_data(x)))

    def post(self, request, pk):
        require_role(request.user, 'analyst', 'manager')
        visible_case(request, pk)
        data = validate(inputs.ExecutionInput, request.data)
        args = {key: data.pop(key, None) for key in ('case_version', 'requirement_version', 'defect_id', 'fix_attempt')}
        if args['defect_id']:
            visible_defect(request, args['defect_id'])
        return mutation(request, lambda: execution_data(services.record_execution(request.user, pk, data, **args)), success_status=201)


class ExecutionDetailView(APIView):
    def get(self, request, pk):
        run = visible_run(request, pk)
        return Response(dict(execution_data(run), title=run.snapshot.get('title', run.test_case.title),
                             work_request_id=run.test_case.requirement.work_request_id,
                             can_create_defect=run.test_case.requirement.work_request.owner_id == request.user.pk and role(request.user) in ('analyst', 'manager') and run.result == 'failed',
                             defects=[defect_data(x) for x in run.defects.select_related('assigned_to', 'created_by', 'execution__test_case__requirement')]))


class DefectListView(APIView):
    def get(self, request):
        qs = Defect.objects.filter(execution__test_case__requirement__work_request__in=visible_requests(request.user)).select_related(
            'assigned_to', 'created_by', 'execution__test_case__requirement')
        status = request.query_params.get('status')
        if status:
            if status not in Defect.Status.values:
                raise ValidationError({'status': [_('Geçersiz durum.')]})
            qs = qs.filter(status=status)
        return Response(page_data(request, qs, defect_data))


class CreateDefectView(APIView):
    def post(self, request, pk):
        require_role(request.user, 'analyst', 'manager')
        visible_run(request, pk)
        data = validate(inputs.DefectInput, request.data)
        data['assigned_to'] = developer(data['assigned_to'])
        return mutation(request, lambda: defect_data(services.create_defect(request.user, pk, data)), success_status=201)


class DefectDetailView(APIView):
    def get(self, request, pk):
        defect = visible_defect(request, pk)
        item = defect.execution.test_case.requirement.work_request
        return Response(dict(defect_data(defect), request_revision=item.revision,
                             case=case_data(defect.execution.test_case), request_status=item.status,
                             can_manage=item.owner_id == request.user.pk and role(request.user) in ('analyst', 'manager'),
                             can_retest=item.owner_id == request.user.pk and role(request.user) in ('analyst', 'manager') and item.status == 'testing',
                             can_submit_fix=role(request.user) == 'developer' and defect.assigned_to_id == request.user.pk))


class DefectAssignmentView(APIView):
    def post(self, request, pk):
        require_role(request.user, 'analyst', 'manager')
        visible_defect(request, pk)
        data = validate(inputs.AssignmentInput, request.data)
        target = developer(data['assigned_to'])
        return mutation(request, lambda: defect_data(services.assign_defect(request.user, pk, target, expected_revision=data['revision'])))


class FixView(APIView):
    def post(self, request, pk):
        defect = visible_defect(request, pk)
        if not (role(request.user) == 'developer' and defect.assigned_to_id == request.user.pk):
            raise PermissionDenied(_('Düzeltme bildirme yetkiniz yok.'))
        data = validate(inputs.FixInput, request.data)
        return mutation(request, lambda: defect_data(services.submit_fix(request.user, pk, data['fix_notes'], expected_revision=data['revision'])))


class CommentView(APIView):
    def get(self, request, pk):
        item = visible_item(request, pk)
        return Response(page_data(request, item.comments.select_related('author'), lambda x: {
            'id': x.pk, 'body': x.body, 'author': user_data(x.author), 'created_at': x.created_at.isoformat()}))

    def post(self, request, pk):
        visible_item(request, pk)
        require_role(request.user, 'requester', 'developer', 'analyst', 'manager')
        data = validate(inputs.CommentInput, request.data)
        def operation():
            comment = services.add_comment(request.user, pk, data['body'])
            return {'id': comment.pk, 'body': comment.body, 'author': user_data(comment.author), 'created_at': comment.created_at.isoformat()}
        return mutation(request, operation, success_status=201)


class ActivityView(APIView):
    def get(self, request, pk):
        item = visible_item(request, pk)
        return Response(page_data(request, item.activities.select_related('actor'), lambda x: {
            'id': x.pk, 'message': x.message, 'actor': user_data(x.actor), 'created_at': x.created_at.isoformat()}))


class TraceabilityView(APIView):
    def get(self, request, pk):
        item = visible_item(request, pk)
        trace = services.traceability_data(item)
        rows = []
        for entry in trace['trace_requirements']:
            for row in entry['cases'] or [None]:
                rows.append({'requirement': requirement_data(entry['requirement']),
                             'case': case_data(row['case']) if row else None,
                             'state': row['state'] if row else 'missing',
                             'latest_execution': execution_data(row['latest'], snapshot=False) if row and row['latest'] else None,
                             'defects': [defect_data(x) for x in row['defects']] if row else []})
        return Response({'request': request_data(item, request.user), 'rows': rows,
                         'metrics': {k: trace[k] for k in ('requirement_total', 'covered', 'coverage', 'case_total', 'passed_count', 'unresolved_total', 'passed_requirements')},
                         'completion_issues': services.completion_issues(item)})


def csv_response(name, rows):
    output = io.StringIO(newline='')
    writer = csv.writer(output)
    def safe(value):
        value = str(value if value is not None else '')
        return "'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value
    for row in rows:
        writer.writerow([safe(x) for x in row])
    response = HttpResponse('\ufeff' + output.getvalue(), content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{name}.csv"'
    return response


class RequestCsvView(APIView):
    def get(self, request):
        rows = [[_('Talep'), _('Başlık'), _('Öncelik'), _('Durum'), _('Oluşturan'), _('Geliştirici'), _('Tarih')]]
        rows += [[f'İT-{x.pk}', x.title, x.priority, x.status, x.created_by.username,
                  x.assigned_to.username if x.assigned_to else '', x.created_at.isoformat()] for x in request_query(request)[:10000]]
        return csv_response('talepler', rows)


class TraceCsvView(TraceabilityView):
    def get(self, request, pk):
        data = super().get(request, pk).data
        rows = [[_('Talep'), _('Gereksinim'), _('G sürümü'), _('Senaryo'), _('TS sürümü'), _('Güncel durum'), _('Son test'), _('Hatalar')]]
        for row in data['rows']:
            case = row['case'];run = row['latest_execution']
            rows.append([f'İT-{pk}', row['requirement']['title'], row['requirement']['version'],
                         case['title'] if case else '', case['version'] if case else '', row['state'],
                         run['id'] if run else '', '; '.join(f"H-{x['id']}: {x['status']}" for x in row['defects'])])
        return csv_response(f'izlenebilirlik-{pk}', rows)


class DeveloperView(APIView):
    def get(self, request):
        require_role(request.user, 'analyst', 'manager')
        return Response({'results': [user_data(x) for x in User.objects.filter(is_active=True, groups__name='developer').distinct().order_by('username')]})


class UserListView(APIView):
    def get(self, request):
        require_role(request.user, 'manager')
        return Response(page_data(request, User.objects.order_by('id'), user_data))

    def post(self, request):
        require_role(request.user, 'manager')
        data = validate(inputs.UserInput, request.data)
        with transaction.atomic():
            form = UserForm(data, actor=request.user)
            if not form.is_valid():
                raise ValidationError(dict(form.errors))
            cleaned = form.cleaned_data
            user = User.objects.create_user(username=cleaned['username'], password=cleaned['password'],
                                            first_name=cleaned['first_name'], last_name=cleaned['last_name'], is_active=cleaned['is_active'])
            user.groups.set([Group.objects.get(name=cleaned['role'])])
        return Response(user_data(user), status=201)


class UserDetailView(APIView):
    def patch(self, request, pk):
        require_role(request.user, 'manager')
        data = validate(inputs.UserInput, request.data)
        with transaction.atomic():
            user = get_object_or_404(User.objects.select_for_update(), pk=pk)
            form = UserForm(data, target=user, actor=request.user)
            if not form.is_valid():
                raise ValidationError(dict(form.errors))
            cleaned = form.cleaned_data
            for name in ('username', 'first_name', 'last_name', 'is_active'):
                setattr(user, name, cleaned[name])
            if cleaned.get('password'):
                user.set_password(cleaned['password'])
            user.save()
            user.groups.set([Group.objects.get(name=cleaned['role'])])
            if user.pk == request.user.pk and cleaned.get('password'):
                update_session_auth_hash(request, user)
        return Response(user_data(user))
