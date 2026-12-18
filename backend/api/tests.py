"""API contracts, person-specific ownership and real database concurrency."""
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest import skipUnless
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection, close_old_connections, connections
from django.test import TestCase, TransactionTestCase, Client, override_settings
from rest_framework.test import APIClient
from workflow import services as s
from workflow.models import WorkRequest, TestExecution, ActivityLog

PASSWORD = 'Verification-only-M8z!Qw29'


def person(name, role):
    group, _ = Group.objects.get_or_create(name=role)
    user = get_user_model().objects.create_user(name, password=PASSWORD)
    user.groups.add(group)
    return user


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.requester = person('owner_requester', 'requester')
        cls.analyst = person('owner_analyst', 'analyst')
        cls.other_analyst = person('other_analyst', 'analyst')
        cls.developer = person('owner_developer', 'developer')
        cls.other_developer = person('other_developer', 'developer')
        cls.manager = person('owner_manager', 'manager')

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(self.requester)

    def send(self, path, data, method='post', **headers):
        return getattr(self.client, method)('/api/v1/' + path, data, format='json', **headers)

    def new(self):
        response = self.send('requests/', {'title': 'API doğrulama', 'description': 'Gerekli değişiklik', 'priority': 'high'})
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def prepare(self):
        x = self.new()
        self.client.force_authenticate(self.analyst)
        r = self.send(f"requests/{x['id']}/status/", {'status': 'analysis', 'revision': x['revision']})
        self.assertEqual(r.status_code, 200, r.data)
        x = r.data
        r = self.send(f"requests/{x['id']}/", {'title': x['title'], 'description': x['description'], 'priority': 'high',
            'assigned_to': self.developer.pk, 'assigned_tester': self.analyst.pk, 'objective': 'Kontrollü iş akışı',
            'in_scope': 'API doğrulaması', 'revision': x['revision']}, 'patch')
        self.assertEqual(r.status_code, 200, r.data)
        req = self.send(f"requests/{x['id']}/requirements/", {'title': 'Doğrulama', 'description': 'Gerekli alan', 'acceptance_criteria': 'Eksik alan reddedilir'}).data
        case = self.send(f"requirements/{req['id']}/cases/", {'title': 'Alan kontrolü', 'steps': '1. Alanı boş bırak\n2. Kaydet', 'expected_result': 'Uyarı', 'requirement_version': req['version']}).data
        item = WorkRequest.objects.get(pk=x['id'])
        s.change_status(self.analyst, item.pk, 'development', expected_revision=item.revision)
        item.refresh_from_db()
        s.start_work(self.developer, item.pk, item.revision)
        s.change_status(self.developer, item.pk, 'testing')
        return WorkRequest.objects.get(pk=item.pk), req, case

    def test_full_api_failure_fix_retest_completion_and_invalidation(self):
        item, req, case = self.prepare()
        def run(result, **extra):
            r = self.send(f"cases/{case['id']}/executions/", {'result': result, 'actual_result': 'Gözlenen sonuç', 'environment': 'API integration',
                'case_version': case['version'], 'requirement_version': req['version'], **extra})
            self.assertEqual(r.status_code, 201, r.data)
            return r.data
        failed = run('failed')
        defect = self.send(f"executions/{failed['id']}/defects/", {'title': 'Eksik kontrol', 'description': 'Alan boş kabul edildi', 'severity': 'high', 'assigned_to': self.developer.pk}).data
        item.refresh_from_db()
        self.client.force_authenticate(self.developer)
        fix = self.send(f"defects/{defect['id']}/fix/", {'fix_notes': 'Gerekli alan doğrulaması eklendi', 'revision': item.revision})
        self.assertEqual(fix.status_code, 200, fix.data)
        self.assertEqual(fix.data['status'], 'retest')
        self.client.force_authenticate(self.analyst)
        passed = run('passed', defect_id=defect['id'], fix_attempt=fix.data['fix_attempt'])
        item.refresh_from_db()
        completed = self.send(f'requests/{item.pk}/status/', {'status': 'completed', 'revision': item.revision})
        self.assertEqual(completed.status_code, 200, completed.data)
        changed = self.send(f"requirements/{req['id']}/", {'title': 'Doğrulama güncellendi', 'description': 'Ek kural', 'acceptance_criteria': 'Boş alan reddedilir', 'version': req['version']}, 'patch')
        self.assertEqual(changed.status_code, 200, changed.data)
        trace = self.client.get(f'/api/v1/requests/{item.pk}/traceability/').data
        self.assertEqual(trace['rows'][0]['state'], 'stale')
        self.assertEqual(trace['rows'][0]['defects'][0]['status'], 'open')
        self.assertEqual(trace['request']['status'], 'testing')
        original = self.client.get(f"/api/v1/executions/{passed['id']}/").data
        self.assertEqual(original['snapshot']['requirement_title'], req['title'])

    def test_same_role_cannot_edit_someone_elses_request(self):
        item, _, _ = self.prepare()
        self.client.force_authenticate(self.other_analyst)
        self.assertEqual(self.client.get(f'/api/v1/requests/{item.pk}/').status_code, 200)
        r = self.send(f'requests/{item.pk}/requirements/', {'title': 'İzinsiz', 'description': 'İzinsiz', 'acceptance_criteria': 'İzinsiz'})
        self.assertEqual(r.status_code, 403)

    def test_other_developer_cannot_submit_fix(self):
        item, _, case = self.prepare()
        run = s.record_execution(self.analyst, case['id'], {'result': 'failed', 'actual_result': 'Olmadı', 'environment': 'Test'}, case_version=1, requirement_version=1)
        defect = s.create_defect(self.analyst, run.pk, {'title': 'Hata', 'description': 'Hata', 'severity': 'high', 'assigned_to': self.developer})
        self.client.force_authenticate(self.other_developer)
        self.assertEqual(self.send(f'defects/{defect.pk}/fix/', {'fix_notes': 'İzinsiz', 'revision': item.revision}).status_code, 404)

    def test_stale_revision_is_409_and_does_not_overwrite(self):
        x = self.new()
        a = {'title': 'Birinci değişiklik', 'description': x['description'], 'priority': 'high', 'revision': x['revision']}
        self.assertEqual(self.send(f"requests/{x['id']}/", a, 'patch').status_code, 200)
        r = self.send(f"requests/{x['id']}/", {**a, 'title': 'Eski sekme'}, 'patch')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(WorkRequest.objects.get(pk=x['id']).title, a['title'])

    def test_idempotent_create_replay_and_conflicting_payload(self):
        key = 'api-test-idempotency-key-1234'
        payload = {'title': 'Tek kayıt', 'description': 'Tekrarlanan istek', 'priority': 'normal'}
        first = self.send('requests/', payload, HTTP_IDEMPOTENCY_KEY=key)
        second = self.send('requests/', payload, HTTP_IDEMPOTENCY_KEY=key)
        self.assertEqual(first.data['id'], second.data['id'])
        self.assertEqual(second['Idempotency-Replayed'], 'true')
        self.assertEqual(WorkRequest.objects.filter(title='Tek kayıt').count(), 1)
        self.assertEqual(self.send('requests/', {**payload, 'title': 'Farklı'}, HTTP_IDEMPOTENCY_KEY=key).status_code, 409)

    def test_workflow_requires_analysis_assignment_and_developer_start(self):
        x = self.new();self.client.force_authenticate(self.analyst)
        x = self.send(f"requests/{x['id']}/status/", {'status': 'analysis', 'revision': x['revision']}).data
        r = self.send(f"requests/{x['id']}/status/", {'status': 'development', 'revision': x['revision']})
        self.assertEqual(r.status_code, 400)
        self.assertIn('gereksinim', str(r.json()).lower())
        item, _, _ = self.prepare_from_new_user()
        self.client.force_authenticate(self.analyst)
        item = s.change_status(self.analyst, item.pk, 'development')
        self.client.force_authenticate(self.developer)
        self.assertEqual(self.send(f'requests/{item.pk}/status/', {'status': 'testing', 'revision': item.revision}).status_code, 400)
        r = self.send(f'requests/{item.pk}/start/', {'revision': item.revision})
        self.assertEqual(r.status_code, 200, r.data)
        self.assertIsNotNone(r.data['development_started_at'])

    def prepare_from_new_user(self):
        self.client.force_authenticate(self.requester)
        return self.prepare()

    def test_audited_manager_reassignment_is_explicit(self):
        item, _, _ = self.prepare()
        self.client.force_authenticate(self.manager)
        r = self.send(f'requests/{item.pk}/owner/', {'person_id': self.other_analyst.pk, 'reason': 'İzin nedeniyle devir', 'revision': item.revision})
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['owner_id'], self.other_analyst.pk)
        self.assertTrue(ActivityLog.objects.filter(work_request=item, message__contains='İzin nedeniyle devir').exists())
        self.client.force_authenticate(self.analyst)
        self.assertEqual(self.send(f'requests/{item.pk}/requirements/', {'title': 'Eski sahip', 'description': 'Eski', 'acceptance_criteria': 'Eski'}).status_code, 403)

    def test_anonymous_data_access_denied(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/app/')
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/v1/dashboard/').status_code, 401)

    def test_required_and_unknown_fields_rejected(self):
        self.assertEqual(self.send('requests/', {'title': ' ', 'description': 'Açıklama'}).status_code, 400)
        self.assertEqual(self.send('requests/', {'title': 'Başlık', 'description': 'Açıklama', 'status': 'completed'}).status_code, 400)
        self.assertFalse(WorkRequest.objects.exists())

    def test_csrf_protects_login_and_authenticated_mutations(self):
        client = Client(enforce_csrf_checks=True)
        data = {'username': self.requester.username, 'password': PASSWORD}
        self.assertEqual(client.post('/api/v1/auth/login/', data, content_type='application/json').status_code, 403)
        token = client.get('/api/v1/auth/csrf/').json()['csrf_token']
        logged = client.post('/api/v1/auth/login/', data, content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(logged.status_code, 200)
        self.assertEqual(client.post('/api/v1/requests/', {'title':'A','description':'B'}, content_type='application/json').status_code, 403)
        self.assertEqual(client.post('/api/v1/requests/', {'title':'A','description':'B'}, content_type='application/json', HTTP_X_CSRFTOKEN=logged.json()['csrf_token']).status_code, 201)

    def test_paginated_queries_and_csv_formula_escape(self):
        x = self.new()
        WorkRequest.objects.filter(pk=x['id']).update(title='=SUM(A1:A9)')
        response = self.client.get('/api/v1/requests/export/')
        self.assertIn("'=SUM(A1:A9)", response.content.decode('utf-8-sig'))
        self.assertEqual(self.client.get('/api/v1/requests/?page=0').status_code, 400)


@skipUnless(connection.vendor == 'postgresql', 'Row-lock concurrency is verified against PostgreSQL, not SQLite.')
class PostgresConcurrencyTests(TransactionTestCase):
    def test_two_analysts_cannot_both_claim_request(self):
        requester = person('concurrent_requester', 'requester')
        first = person('concurrent_first', 'analyst');second = person('concurrent_second', 'analyst')
        item = s.create_request(requester, {'title': 'Eş zamanlı talep', 'description': 'Tek sorumlu', 'priority': 'high'})
        barrier = threading.Barrier(2)
        def claim(user_id):
            close_old_connections()
            user = get_user_model().objects.get(pk=user_id)
            client = APIClient();client.force_authenticate(user)
            barrier.wait(timeout=10)
            response = client.post(f'/api/v1/requests/{item.pk}/status/', {'status': 'analysis', 'revision': item.revision}, format='json')
            result = response.status_code
            connections.close_all()
            return result
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(claim, [first.pk, second.pk]))
        self.assertEqual(sorted(outcomes), [200, 409])
        item.refresh_from_db()
        self.assertIn(item.analyst_id, [first.pk, second.pk])
        self.assertEqual(ActivityLog.objects.filter(work_request=item).count(), 2)

    def test_two_same_idempotency_keys_create_only_once(self):
        user = person('concurrent_creator', 'requester');barrier = threading.Barrier(2)
        def create(_):
            close_old_connections();client=APIClient();client.force_authenticate(get_user_model().objects.get(pk=user.pk))
            barrier.wait(timeout=10)
            response=client.post('/api/v1/requests/', {'title':'Bir kez','description':'Çift gönderim','priority':'normal'},format='json',HTTP_IDEMPOTENCY_KEY='concurrent-repeat-key-12345')
            result=(response.status_code,response.data.get('id'));connections.close_all();return result
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes=list(pool.map(create, range(2)))
        self.assertEqual([v[0] for v in outcomes], [201,201])
        self.assertEqual(outcomes[0][1],outcomes[1][1])
        self.assertEqual(WorkRequest.objects.filter(title='Bir kez').count(),1)
