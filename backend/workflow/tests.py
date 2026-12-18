"""Business-rule, permission, history and HTTP integration tests."""
import csv
import io
import tempfile
from pathlib import Path
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.test import TestCase as DjangoTestCase, Client, override_settings
from django.urls import reverse
from . import services as s
from .forms import UserForm
from .models import ActivityLog, Defect, Requirement, TestCase, TestExecution, WorkRequest
from .permissions import visible_requests

PASSWORD = 'Test-Only-Random-Like-8pZ72!'


class WorkflowTests(DjangoTestCase):
    @classmethod
    def setUpTestData(cls):
        for name in ('manager', 'analyst', 'developer', 'requester'):
            group, _ = Group.objects.get_or_create(name=name)
            user = get_user_model().objects.create_user(username=name, password=PASSWORD)
            user.groups.add(group)
            setattr(cls, name, user)
        cls.other = get_user_model().objects.create_user(username='other', password=PASSWORD)
        cls.other.groups.add(Group.objects.get(name='requester'))
        cls.developer2 = get_user_model().objects.create_user(username='developer2', password=PASSWORD)
        cls.developer2.groups.add(Group.objects.get(name='developer'))
        cls.item = s.create_request(cls.requester, {'title': 'E-posta kontrolü', 'description': 'E-posta zorunlu olsun.', 'priority': 'high'})
        cls.item = s.change_status(cls.analyst, cls.item.pk, 'analysis')
        cls.item = s.edit_request(cls.analyst, cls.item.pk, cls.request_data(assigned_to=cls.developer), cls.item.revision)
        cls.req = s.save_requirement(cls.analyst, cls.item.pk, cls.req_data())
        cls.case = s.save_case(cls.analyst, cls.req.pk, cls.case_data(), requirement_version=cls.req.version)
        cls.item = s.change_status(cls.analyst, cls.item.pk, 'development')
        s.start_work(cls.developer, cls.item.pk, cls.item.revision)
        cls.item = s.change_status(cls.developer, cls.item.pk, 'testing')

    @staticmethod
    def request_data(**changes):
        return {'title': 'E-posta kontrolü', 'description': 'E-posta zorunlu olsun.', 'priority': 'high',
                'assigned_to': None, 'objective': 'E-posta doğrulaması', 'in_scope': 'Kayıt ekranı', 'out_of_scope': '', **changes}

    @staticmethod
    def req_data(**changes):
        return {'title': 'E-posta zorunlu', 'description': 'Boş e-posta ile kayıt engellenmeli.',
                'acceptance_criteria': 'Boş e-postada uyarı verilmeli.', **changes}

    @staticmethod
    def case_data(**changes):
        return {'title': 'Boş e-posta', 'preconditions': 'Kayıt ekranı açık.',
                'steps': '1. E-postayı boş bırak.\n2. Kaydet.', 'expected_result': 'Uyarı görünür.', **changes}

    def run_result(self, result='passed', case=None, defect=None, **changes):
        case = TestCase.objects.select_related('requirement').get(pk=(case or self.case).pk)
        data = {'result': result, 'actual_result': 'Gözlemlenen sonuç.', 'environment': 'Test ortamı', **changes}
        return s.record_execution(self.analyst, case.pk, data, case_version=case.version,
            requirement_version=case.requirement.version, defect_id=defect.pk if defect else None,
            fix_attempt=defect.fix_attempt if defect else None)

    def make_defect(self, **changes):
        run = self.run_result('failed')
        return s.create_defect(self.analyst, run.pk, {'title': 'Kontrol eksik', 'description': 'Kayda izin verildi.',
            'severity': 'high', 'assigned_to': self.developer, **changes})

    def test_complete_happy_path(self):
        self.run_result()
        item = s.change_status(self.analyst, self.item.pk, 'completed')
        self.assertEqual(item.status, 'completed')
        self.assertEqual(s.completion_issues(item), [])

    def test_complete_requires_execution(self):
        with self.assertRaises(ValidationError):
            s.change_status(self.analyst, self.item.pk, 'completed')
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, 'testing')

    def test_complete_requires_case_for_every_requirement(self):
        self.run_result()
        s.save_requirement(self.analyst, self.item.pk, self.req_data(title='İkinci gereksinim'))
        with self.assertRaises(ValidationError):
            s.change_status(self.analyst, self.item.pk, 'completed')

    def test_empty_request_cannot_skip_to_complete(self):
        item = s.create_request(self.requester, self.request_data())
        with self.assertRaises(ValidationError):
            s.change_status(self.analyst, item.pk, 'completed')
        s.change_status(self.analyst, item.pk, 'analysis')
        with self.assertRaises(ValidationError):
            s.change_status(self.analyst, item.pk, 'development')

    def test_test_phase_requires_coverage(self):
        s.save_requirement(self.analyst, self.item.pk, self.req_data(title='Eksik test'))
        item = s.change_status(self.analyst, self.item.pk, 'development')
        s.start_work(self.developer, item.pk, item.revision)
        with self.assertRaises(ValidationError):
            s.change_status(self.developer, self.item.pk, 'testing')

    def test_failed_latest_result_blocks_completion(self):
        self.run_result('passed')
        self.run_result('failed')
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'failed')
        with self.assertRaises(ValidationError):
            s.change_status(self.analyst, self.item.pk, 'completed')

    def test_blocked_latest_result_blocks_completion(self):
        self.run_result('passed')
        self.run_result('blocked')
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'blocked')
        with self.assertRaises(ValidationError):
            s.change_status(self.analyst, self.item.pk, 'completed')

    def test_requirement_change_preserves_snapshot_and_invalidates(self):
        run = self.run_result()
        old = run.snapshot.copy()
        req = s.save_requirement(self.analyst, self.item.pk, self.req_data(description='Yeni doğrulama kuralı.'),
            pk=self.req.pk, version=self.req.version)
        self.assertEqual(req.version, 2)
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'stale')
        run.refresh_from_db()
        self.assertEqual(run.snapshot, old)
        self.assertEqual(run.requirement_version, 1)
        with self.assertRaises(ValidationError):
            s.change_status(self.analyst, self.item.pk, 'completed')

    def test_case_change_preserves_history_and_invalidates(self):
        run = self.run_result()
        s.save_case(self.analyst, self.req.pk, self.case_data(steps='Farklı test adımı'), pk=self.case.pk,
            version=self.case.version, requirement_version=self.req.version)
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'stale')
        self.assertEqual(TestExecution.objects.get(pk=run.pk).snapshot['steps'], self.case.steps)

    def test_noop_edit_keeps_versions_and_results(self):
        self.run_result()
        req = s.save_requirement(self.analyst, self.item.pk, self.req_data(), pk=self.req.pk, version=1)
        case = s.save_case(self.analyst, req.pk, self.case_data(), pk=self.case.pk, version=1, requirement_version=1)
        self.assertEqual((req.version, case.version), (1, 1))
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'passed')

    def test_analysis_edit_invalidates_all_cases(self):
        self.run_result()
        self.item.refresh_from_db()
        s.edit_request(self.analyst, self.item.pk, self.request_data(assigned_to=self.developer, objective='Yeni amaç'), self.item.revision)
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'stale')

    def test_priority_edit_keeps_current_result(self):
        self.run_result()
        self.item.refresh_from_db()
        s.edit_request(self.analyst, self.item.pk, self.request_data(assigned_to=self.developer, priority='low'), self.item.revision)
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'passed')

    def test_completed_request_reopens_on_content_change(self):
        self.run_result()
        s.change_status(self.analyst, self.item.pk, 'completed')
        s.save_requirement(self.analyst, self.item.pk, self.req_data(title='Yeni başlık'), pk=self.req.pk, version=1)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, 'testing')

    def test_manual_reopen_requires_new_tests(self):
        self.run_result()
        s.change_status(self.analyst, self.item.pk, 'completed')
        s.change_status(self.analyst, self.item.pk, 'testing')
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'stale')
        with self.assertRaises(ValidationError):
            s.change_status(self.analyst, self.item.pk, 'completed')

    def test_stale_result_form_rejected(self):
        s.save_requirement(self.analyst, self.item.pk, self.req_data(title='Değişti'), pk=self.req.pk, version=1)
        with self.assertRaises(ValidationError):
            s.record_execution(self.analyst, self.case.pk, {'result': 'passed', 'actual_result': 'OK', 'environment': 'Test'},
                case_version=1, requirement_version=1)
        self.assertEqual(TestExecution.objects.count(), 0)

    def test_stale_edit_forms_rejected(self):
        s.save_requirement(self.analyst, self.item.pk, self.req_data(title='Değişti'), pk=self.req.pk, version=1)
        with self.assertRaises(ValidationError):
            s.save_requirement(self.analyst, self.item.pk, self.req_data(), pk=self.req.pk, version=1)
        with self.assertRaises(ValidationError):
            s.save_case(self.analyst, self.req.pk, self.case_data(), requirement_version=1)
        self.item.refresh_from_db()
        with self.assertRaises(ValidationError):
            s.edit_request(self.analyst, self.item.pk, self.request_data(assigned_to=self.developer), self.item.revision-1)

    def test_execution_requires_testing_phase(self):
        s.change_status(self.analyst, self.item.pk, 'development')
        # In V3 the assigned developer owns Development; the analyst cannot mutate it.
        with self.assertRaises(PermissionDenied):
            self.run_result()

    def test_history_cannot_be_edited_or_deleted(self):
        run = self.run_result()
        run.actual_result = 'Sonradan değiştirildi'
        with self.assertRaises(ValidationError):
            run.save()
        with self.assertRaises(ValidationError):
            run.delete()
        event = ActivityLog.objects.first()
        event.message = 'Değiştir'
        with self.assertRaises(ValidationError):
            event.save()
        with self.assertRaises(ValidationError):
            event.delete()

    def test_defect_requires_failed_execution(self):
        run = self.run_result()
        with self.assertRaises(ValidationError):
            s.create_defect(self.analyst, run.pk, {'title': 'X', 'description': 'Y', 'severity': 'high', 'assigned_to': self.developer})
        self.assertEqual(Defect.objects.count(), 0)

    def test_unresolved_defect_blocks_even_if_new_test_passes(self):
        self.make_defect()
        self.run_result('passed')
        with self.assertRaises(ValidationError):
            s.change_status(self.analyst, self.item.pk, 'completed')

    def test_fix_requires_explicit_passing_retest_to_close(self):
        defect = self.make_defect()
        defect = s.submit_fix(self.developer, defect.pk, 'Zorunluluk kontrolü eklendi.')
        self.assertEqual(defect.status, 'retest')
        self.run_result('passed')
        defect.refresh_from_db()
        self.assertEqual(defect.status, 'retest')
        run = self.run_result('passed', defect=defect)
        defect.refresh_from_db()
        self.assertEqual(defect.status, 'closed')
        self.assertEqual(defect.closed_by_run_id, run.pk)
        self.assertEqual(run.fix_attempt, 1)
        self.assertEqual(s.change_status(self.analyst, self.item.pk, 'completed').status, 'completed')

    def test_failed_retest_reopens(self):
        defect = s.submit_fix(self.developer, self.make_defect().pk, 'Düzeltildi.')
        self.run_result('failed', defect=defect)
        defect.refresh_from_db()
        self.assertEqual(defect.status, 'open')
        self.assertIsNone(defect.closed_by_run_id)

    def test_blocked_retest_does_not_close(self):
        defect = s.submit_fix(self.developer, self.make_defect().pk, 'Düzeltildi.')
        self.run_result('blocked', defect=defect)
        defect.refresh_from_db()
        self.assertEqual(defect.status, 'retest')

    def test_retest_cannot_use_different_case(self):
        defect = s.submit_fix(self.developer, self.make_defect().pk, 'Düzeltildi.')
        case = s.save_case(self.analyst, self.req.pk, self.case_data(title='Başka senaryo'), requirement_version=1)
        with self.assertRaises(ValidationError):
            self.run_result(case=case, defect=defect)

    def test_old_fix_form_cannot_close_new_fix(self):
        defect = s.submit_fix(self.developer, self.make_defect().pk, 'İlk düzeltme.')
        self.run_result('failed', defect=defect)
        s.submit_fix(self.developer, defect.pk, 'İkinci düzeltme.')
        with self.assertRaises(ValidationError):
            self.run_result('passed', defect=defect)  # carries fix_attempt=1
        defect.refresh_from_db()
        self.assertEqual((defect.status, defect.fix_attempt), ('retest', 2))

    def test_content_change_reopens_closed_defect(self):
        defect = s.submit_fix(self.developer, self.make_defect().pk, 'Düzeltildi.')
        self.run_result(defect=defect)
        s.save_case(self.analyst, self.req.pk, self.case_data(expected_result='Farklı kontrol'), pk=self.case.pk,
            version=1, requirement_version=1)
        defect.refresh_from_db()
        self.assertEqual(defect.status, 'open')
        self.assertIsNone(defect.closed_by_run_id)
        self.assertEqual(defect.retests.count(), 1)

    def test_only_assigned_developer_or_manager_can_fix(self):
        defect = self.make_defect()
        for user in (self.analyst, self.requester, self.developer2):
            with self.assertRaises(PermissionDenied):
                s.submit_fix(user, defect.pk, 'Yetkisiz')
        with self.assertRaises(ValidationError):
            s.submit_fix(self.developer, defect.pk, '   ')

    def test_non_developer_assignment_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_defect(assigned_to=self.requester)
        self.item.refresh_from_db()
        with self.assertRaises(ValidationError):
            s.edit_request(self.analyst, self.item.pk, self.request_data(assigned_to=self.requester), self.item.revision)

    def test_requester_only_sees_own_requests(self):
        self.assertTrue(visible_requests(self.requester).filter(pk=self.item.pk).exists())
        self.assertFalse(visible_requests(self.other).filter(pk=self.item.pk).exists())
        self.client.force_login(self.other)
        for url in (reverse('workflow:request_detail', args=[self.item.pk]), reverse('workflow:case_detail', args=[self.case.pk])):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertNotContains(self.client.get(reverse('workflow:request_list')), self.item.title)

    def test_developer_access_is_assignment_scoped(self):
        self.assertTrue(visible_requests(self.developer).filter(pk=self.item.pk).exists())
        self.assertFalse(visible_requests(self.developer2).exists())
        self.make_defect(assigned_to=self.developer2)
        self.assertTrue(visible_requests(self.developer2).filter(pk=self.item.pk).exists())

    def test_backend_rejects_forged_role_operations(self):
        for user in (self.requester, self.developer):
            with self.assertRaises(PermissionDenied):
                s.save_requirement(user, self.item.pk, self.req_data())
            with self.assertRaises(PermissionDenied):
                s.record_execution(user, self.case.pk, {'result': 'passed', 'actual_result': 'X', 'environment': 'Y'},
                    case_version=1, requirement_version=1)
            with self.assertRaises(PermissionDenied):
                s.change_status(user, self.item.pk, 'completed')

    def test_requester_may_only_edit_own_new_request(self):
        item = s.create_request(self.requester, self.request_data())
        s.edit_request(self.requester, item.pk, self.request_data(title='Yeni başlık'), item.revision)
        with self.assertRaises(PermissionDenied):
            s.edit_request(self.requester, self.item.pk, self.request_data(), self.item.revision)

    def test_anonymous_redirect_and_role_restrictions(self):
        self.assertRedirects(self.client.get('/legacy/'), '/giris/?next=/legacy/', fetch_redirect_response=False)
        for user in (self.requester, self.developer, self.analyst):
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse('workflow:user_list')).status_code, 403)
        self.client.force_login(self.requester)
        response = self.client.post(reverse('workflow:requirement_create', args=[self.item.pk]), self.req_data())
        self.assertEqual(response.status_code, 403)

    def test_csrf_and_method_protect_mutations(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.analyst)
        url = reverse('workflow:request_transition', args=[self.item.pk])
        self.assertEqual(client.get(url).status_code, 405)
        self.assertEqual(client.post(url, {'status': 'completed'}).status_code, 403)
        self.assertEqual(client.get(reverse('logout')).status_code, 405)

    def test_csv_scoping_filtering_and_formula_escaping(self):
        item = s.create_request(self.requester, self.request_data(title='=HYPERLINK("x")', priority='low'))
        self.client.force_login(self.requester)
        response = self.client.get(reverse('workflow:export_csv') + '?priority=low')
        rows = list(csv.reader(io.StringIO(response.content.decode('utf-8-sig'))))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][0], str(item.pk))
        self.assertTrue(rows[1][1].startswith("'="))
        self.client.force_login(self.other)
        rows = list(csv.reader(io.StringIO(self.client.get(reverse('workflow:export_csv')).content.decode('utf-8-sig'))))
        self.assertEqual(len(rows), 1)

    def test_dashboard_counts_latest_only(self):
        self.run_result('passed'); self.run_result('failed'); self.run_result('passed')
        self.client.force_login(self.analyst)
        response = self.client.get('/legacy/')
        self.assertEqual((response.context['case_total'], response.context['passed'], response.context['failed']), (1, 1, 0))
        self.assertEqual(response.context['pass_rate'], 100)

    def test_pages_render_for_each_role(self):
        defect = self.make_defect()
        urls = ['/legacy/', reverse('workflow:request_list'), reverse('workflow:request_detail', args=[self.item.pk]),
            reverse('workflow:case_detail', args=[self.case.pk]), reverse('workflow:defect_list'),
            reverse('workflow:defect_detail', args=[defect.pk]), reverse('workflow:execution_detail', args=[defect.execution_id]), reverse('password_change')]
        for user in (self.analyst, self.manager, self.developer, self.requester):
            self.client.force_login(user)
            for url in urls:
                with self.subTest(user=user.username, url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)

    def test_http_full_creation_and_edit_flow(self):
        self.client.force_login(self.requester)
        response = self.client.post(reverse('workflow:request_create'), {'title': 'Form talebi', 'description': 'Açıklama', 'priority': 'normal'})
        item = WorkRequest.objects.get(title='Form talebi')
        self.assertRedirects(response, reverse('workflow:request_detail', args=[item.pk]))
        self.client.force_login(self.analyst)
        self.client.post(reverse('workflow:request_transition', args=[item.pk]), {'status': 'analysis'})
        item.refresh_from_db()
        s.edit_request(self.analyst, item.pk, self.request_data(title='Form talebi', assigned_to=self.developer), item.revision)
        response = self.client.post(reverse('workflow:requirement_create', args=[item.pk]), {**self.req_data(), 'version': 0})
        self.assertEqual(response.status_code, 302)
        req = item.requirements.get()
        response = self.client.post(reverse('workflow:case_create', args=[req.pk]), {**self.case_data(), 'version': 0, 'requirement_version': 1})
        self.assertEqual(response.status_code, 302)
        case = req.test_cases.get()
        self.client.post(reverse('workflow:request_transition', args=[item.pk]), {'status': 'development'})
        item.refresh_from_db()
        s.start_work(self.developer, item.pk, item.revision)
        self.client.force_login(self.developer)
        self.client.post(reverse('workflow:request_transition', args=[item.pk]), {'status': 'testing'})
        self.client.force_login(self.analyst)
        response = self.client.post(reverse('workflow:execution_create', args=[case.pk]), {'result': 'passed', 'actual_result': 'Doğrulandı',
            'environment': 'Entegrasyon testi', 'case_version': 1, 'requirement_version': 1})
        self.assertEqual(response.status_code, 302)
        self.client.post(reverse('workflow:request_transition', args=[item.pk]), {'status': 'completed'})
        item.refresh_from_db()
        self.assertEqual(item.status, 'completed')

    def test_blank_forms_do_not_create_records(self):
        self.client.force_login(self.analyst)
        before = (WorkRequest.objects.count(), Requirement.objects.count(), TestExecution.objects.count())
        response = self.client.post(reverse('workflow:request_create'), {'title': ' ', 'description': '', 'priority': 'high'})
        self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse('workflow:requirement_create', args=[self.item.pk]), {'version': 1})
        self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse('workflow:execution_create', args=[self.case.pk]), {'result': 'passed'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(before, (WorkRequest.objects.count(), Requirement.objects.count(), TestExecution.objects.count()))

    def test_manager_can_create_user_without_elevation(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse('workflow:user_create'), {'username': 'newdeveloper', 'first_name': 'Yeni',
            'last_name': 'Kullanıcı', 'role': 'developer', 'is_active': 'on', 'password': PASSWORD,
            'is_superuser': 'on', 'is_staff': 'on'})
        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.get(username='newdeveloper')
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)
        self.assertEqual(list(user.groups.values_list('name', flat=True)), ['developer'])

    def test_manager_cannot_disable_own_account(self):
        form = UserForm({'username': self.manager.username, 'role': 'requester', 'password': ''}, target=self.manager, actor=self.manager)
        self.assertFalse(form.is_valid())
        self.assertIn('Kendi yönetici', str(form.non_field_errors()))

    def test_inactive_account_cannot_sign_in(self):
        self.requester.is_active = False; self.requester.save()
        self.assertFalse(self.client.login(username='requester', password=PASSWORD))

    def test_demo_seeding_is_idempotent_and_passwords_not_reset(self):
        with tempfile.TemporaryDirectory() as folder, override_settings(BASE_DIR=Path(folder)):
            output = io.StringIO()
            call_command('seed_demo', stdout=output)
            before = (WorkRequest.objects.count(), TestExecution.objects.count(), ActivityLog.objects.count())
            user = get_user_model().objects.get(username='analist')
            password_hash = user.password
            text = (Path(folder) / 'DEMO_HESAPLARI.txt').read_text(encoding='utf-8')
            call_command('seed_demo', stdout=output)
            user.refresh_from_db()
            self.assertEqual(password_hash, user.password)
            self.assertEqual(before, (WorkRequest.objects.count(), TestExecution.objects.count(), ActivityLog.objects.count()))
            self.assertEqual(text, (Path(folder) / 'DEMO_HESAPLARI.txt').read_text(encoding='utf-8'))

    def test_http_fix_and_linked_retest_with_csrf(self):
        defect = self.make_defect()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.developer)
        url = reverse('workflow:defect_fix', args=[defect.pk])
        self.assertEqual(client.get(url).status_code, 200)
        response = client.post(url, {'fix_notes': 'Kontrol eklendi.', 'csrfmiddlewaretoken': client.cookies['csrftoken'].value})
        self.assertEqual(response.status_code, 302)
        defect.refresh_from_db()
        self.assertEqual(defect.status, 'retest')
        client.force_login(self.analyst)
        url = reverse('workflow:defect_retest', args=[defect.pk, self.case.pk])
        self.assertEqual(client.get(url).status_code, 200)
        response = client.post(url, {'result': 'passed', 'actual_result': 'Uyarı görüntülendi.', 'environment': 'HTTP testi',
            'case_version': 1, 'requirement_version': 1, 'fix_attempt': defect.fix_attempt,
            'csrfmiddlewaretoken': client.cookies['csrftoken'].value})
        self.assertEqual(response.status_code, 302)
        defect.refresh_from_db()
        self.assertEqual(defect.status, 'closed')
        self.assertEqual(defect.closed_by_run.retested_defect_id, defect.pk)

    def test_management_and_edit_forms_render(self):
        defect = self.make_defect()
        self.client.force_login(self.manager)
        urls = [reverse('workflow:request_edit', args=[self.item.pk]),
            reverse('workflow:requirement_edit', args=[self.item.pk, self.req.pk]),
            reverse('workflow:case_edit', args=[self.req.pk, self.case.pk]),
            reverse('workflow:defect_create', args=[defect.execution_id]),
            reverse('workflow:defect_assign', args=[defect.pk]),
            reverse('workflow:defect_fix', args=[defect.pk]),
            reverse('workflow:user_list'), reverse('workflow:user_create'),
            reverse('workflow:user_edit', args=[self.developer.pk])]
        for url in urls:
            with self.subTest(url=url):
                # Administration belongs to managers; domain forms belong to the stage owner.
                self.client.force_login(self.manager if url.startswith('/kullanicilar/') else self.developer if url == reverse('workflow:defect_fix', args=[defect.pk]) else self.analyst)
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_readonly_admin_blocks_workflow_bypass(self):
        user = get_user_model().objects.create_superuser(username='root', password=PASSWORD)
        self.client.force_login(user)
        for label, pk in [('workrequest', self.item.pk), ('requirement', self.req.pk), ('testcase', self.case.pk)]:
            self.assertEqual(self.client.get(f'/admin/workflow/{label}/add/').status_code, 403)
            self.assertEqual(self.client.post(f'/admin/workflow/{label}/{pk}/change/', {'title': 'Bypass'}).status_code, 403)
            self.assertEqual(self.client.post(f'/admin/workflow/{label}/{pk}/delete/', {'post': 'yes'}).status_code, 403)

    def test_request_edit_http_version_validation(self):
        self.client.force_login(self.analyst)
        self.item.refresh_from_db()
        response = self.client.post(reverse('workflow:request_edit', args=[self.item.pk]),
            {**self.request_data(assigned_to=str(self.developer.pk), objective='Yeni analiz'), 'revision': self.item.revision})
        self.assertEqual(response.status_code, 302)
        response = self.client.post(reverse('workflow:request_edit', args=[self.item.pk]),
            {**self.request_data(assigned_to=str(self.developer.pk)), 'revision': self.item.revision})
        self.assertContains(response, 'Talep değişmiş.')

    def test_password_change_with_session_preserved(self):
        self.client.force_login(self.requester)
        new_password = 'New-Test-Secret-3Vn89!'
        response = self.client.post(reverse('password_change'), {'old_password': PASSWORD,
            'new_password1': new_password, 'new_password2': new_password})
        self.assertRedirects(response, '/legacy/')
        self.requester.refresh_from_db()
        self.assertTrue(self.requester.check_password(new_password))
        self.assertEqual(self.client.get('/legacy/').status_code, 200)
