import csv
import io
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase, Client
from django.urls import reverse
from . import services as s, tests as original
from .forms import RequestForm
from .models import RequestComment, Requirement, TestCase as Scenario, TestExecution


class ExtendedWorkflowTests(TestCase):
    request_data = staticmethod(original.WorkflowTests.request_data)
    req_data = staticmethod(original.WorkflowTests.req_data)
    case_data = staticmethod(original.WorkflowTests.case_data)
    run_result = original.WorkflowTests.run_result
    make_defect = original.WorkflowTests.make_defect

    @classmethod
    def setUpTestData(cls):
        original.WorkflowTests.setUpTestData.__func__(cls)

    def test_analysis_fields_only_visible_in_advanced_form(self):
        fields = ('business_rules', 'assumptions', 'dependencies', 'risks')
        basic, advanced = RequestForm(instance=self.item), RequestForm(instance=self.item, advanced=True)
        for name in fields:
            self.assertNotIn(name, basic.fields)
            self.assertIn(name, advanced.fields)

    def test_requester_cannot_inject_analysis_fields(self):
        item = s.create_request(self.requester, self.request_data())
        s.edit_request(self.requester, item.pk, self.request_data(business_rules='Yetkisiz kural', risks='Yetkisiz risk'), item.revision)
        item.refresh_from_db()
        self.assertEqual((item.business_rules, item.risks), ('', ''))

    def test_each_new_analysis_field_invalidates_latest_result(self):
        for name in ('business_rules', 'assumptions', 'dependencies', 'risks'):
            with self.subTest(name=name):
                self.run_result()
                self.item.refresh_from_db()
                s.edit_request(self.analyst, self.item.pk, self.request_data(assigned_to=self.developer,
                    **{name: 'Yeni analiz ayrıntısı'}), self.item.revision)
                self.assertEqual(s.case_rows(self.item)[0]['state'], 'stale')

    def test_analysis_snapshot_preserved_after_completed_request_edit(self):
        self.item.refresh_from_db()
        s.edit_request(self.analyst, self.item.pk, self.request_data(assigned_to=self.developer,
            business_rules='E-posta boş olamaz.'), self.item.revision)
        run = self.run_result()
        self.assertEqual(run.snapshot['analysis']['business_rules'], 'E-posta boş olamaz.')
        s.change_status(self.analyst, self.item.pk, 'completed')
        self.item.refresh_from_db()
        s.edit_request(self.analyst, self.item.pk, self.request_data(assigned_to=self.developer,
            business_rules='E-posta en az beş karakter olmalı.'), self.item.revision)
        self.item.refresh_from_db(); run.refresh_from_db()
        self.assertEqual(self.item.status, 'testing')
        self.assertEqual(run.snapshot['analysis']['business_rules'], 'E-posta boş olamaz.')
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'stale')

    def test_comment_allowed_for_all_authorized_roles(self):
        for user in (self.requester, self.analyst, self.manager, self.developer):
            comment = s.add_comment(user, self.item.pk, '  Ekip notu  ')
            self.assertEqual(comment.author_id, user.pk)
            self.assertEqual(comment.body, 'Ekip notu')
        self.assertEqual(RequestComment.objects.count(), 4)

    def test_comment_denied_for_unrelated_requester_and_developer(self):
        for user in (self.other, self.developer2):
            with self.assertRaises(PermissionDenied):
                s.add_comment(user, self.item.pk, 'Gizli talebe yorum')
        self.assertFalse(RequestComment.objects.exists())

    def test_comments_do_not_invalidate_or_reopen_completed_request(self):
        self.run_result()
        s.change_status(self.analyst, self.item.pk, 'completed')
        s.add_comment(self.requester, self.item.pk, 'Sonuçları inceledim.')
        self.item.refresh_from_db(); self.req.refresh_from_db()
        self.assertEqual((self.item.status, self.req.version), ('completed', 1))
        self.assertEqual(s.case_rows(self.item)[0]['state'], 'passed')

    def test_comment_validation_is_atomic(self):
        before = self.item.activities.count()
        for text in ('   ', 'x' * 3001):
            with self.assertRaises(ValidationError):
                s.add_comment(self.requester, self.item.pk, text)
        self.assertFalse(RequestComment.objects.exists())
        self.assertEqual(self.item.activities.count(), before)

    def test_comment_history_cannot_be_edited_or_deleted(self):
        comment = s.add_comment(self.requester, self.item.pk, 'İlk yorum')
        comment.body = 'Değiştirildi'
        with self.assertRaises(ValidationError):
            comment.save()
        with self.assertRaises(ValidationError):
            comment.delete()
        comment.refresh_from_db()
        self.assertEqual(comment.body, 'İlk yorum')

    def test_comment_http_csrf_and_author_cannot_be_forged(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.requester)
        url = reverse('workflow:comment_create', args=[self.item.pk])
        self.assertEqual(client.get(url).status_code, 405)
        self.assertEqual(client.post(url, {'body': 'Not'}).status_code, 403)
        client.get(reverse('workflow:request_detail', args=[self.item.pk]))
        response = client.post(url, {'body': 'Not', 'author': self.manager.pk,
            'csrfmiddlewaretoken': client.cookies['csrftoken'].value})
        self.assertRedirects(response, reverse('workflow:request_detail', args=[self.item.pk])+'#yorumlar')
        self.assertEqual(RequestComment.objects.get().author_id, self.requester.pk)

    def test_comment_html_is_escaped(self):
        s.add_comment(self.requester, self.item.pk, '<script>alert("x")</script>')
        self.client.force_login(self.analyst)
        response = self.client.get(reverse('workflow:request_detail', args=[self.item.pk]))
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>alert')

    def test_comments_are_paginated_and_latest_first(self):
        for n in range(21):
            s.add_comment(self.requester, self.item.pk, f'Yorum {n:02}')
        self.client.force_login(self.requester)
        url = reverse('workflow:request_detail', args=[self.item.pk])
        page = self.client.get(url).context['comment_page']
        self.assertEqual(len(page), 20)
        self.assertEqual(page[0].body, 'Yorum 20')
        page = self.client.get(url+'?comments_page=2').context['comment_page']
        self.assertEqual(len(page), 1)
        self.assertEqual(page[0].body, 'Yorum 00')

    def test_comment_does_not_overwrite_an_open_edit_form(self):
        self.item.refresh_from_db()
        old_revision = self.item.revision
        s.add_comment(self.analyst, self.item.pk, 'Yeni bilgi')
        with self.assertRaises(ValidationError):
            s.edit_request(self.analyst, self.item.pk, self.request_data(assigned_to=self.developer), old_revision)

    def test_full_coverage_is_not_test_success(self):
        data = s.traceability_data(self.item)
        self.assertEqual((data['coverage'], data['case_total'], data['passed_count']), (100, 1, 0))
        self.assertEqual(data['trace_requirements'][0]['cases'][0]['state'], 'pending')
        self.assertNotEqual(s.completion_issues(self.item), [])

    def test_report_includes_requirement_without_case(self):
        req = s.save_requirement(self.analyst, self.item.pk, self.req_data(title='Senaryosuz gereksinim'))
        data = s.traceability_data(self.item)
        self.assertEqual((data['requirement_total'], data['covered'], data['coverage']), (2, 1, 50))
        self.assertEqual(data['trace_requirements'][-1]['requirement'].pk, req.pk)
        self.assertEqual(data['trace_requirements'][-1]['cases'], [])
        self.client.force_login(self.analyst)
        self.assertContains(self.client.get(reverse('workflow:traceability_report', args=[self.item.pk])), 'Senaryo eksik')

    def test_empty_report_has_zero_coverage(self):
        item = s.create_request(self.requester, self.request_data())
        data = s.traceability_data(item)
        self.assertEqual((data['coverage'], data['requirement_total'], data['case_total']), (0, 0, 0))

    def test_report_uses_latest_result_once(self):
        self.run_result('passed'); self.run_result('failed')
        data = s.traceability_data(self.item)
        self.assertEqual((data['case_total'], data['passed_count'], data['passed_requirements']), (1, 0, 0))
        self.assertEqual(data['trace_requirements'][0]['cases'][0]['state'], 'failed')

    def test_report_marks_stale_pass(self):
        self.run_result()
        s.save_requirement(self.analyst, self.item.pk, self.req_data(title='Yeni sürüm'), pk=self.req.pk, version=1)
        data = s.traceability_data(self.item)
        self.assertEqual(data['passed_count'], 0)
        self.assertEqual(data['trace_requirements'][0]['cases'][0]['state'], 'stale')

    def test_requirement_success_requires_all_its_cases(self):
        self.run_result()
        case = s.save_case(self.analyst, self.req.pk, self.case_data(title='İkinci senaryo'), requirement_version=1)
        self.assertEqual(s.traceability_data(self.item)['passed_requirements'], 0)
        self.run_result(case=case)
        data = s.traceability_data(self.item)
        self.assertEqual((data['case_total'], data['passed_count'], data['passed_requirements']), (2, 2, 1))

    def test_report_shows_explicit_defect_closure_link(self):
        defect = s.submit_fix(self.developer, self.make_defect().pk, 'Düzeltildi.')
        run = self.run_result(defect=defect)
        data = s.traceability_data(self.item)
        row = data['trace_requirements'][0]['cases'][0]
        self.assertEqual(data['unresolved_total'], 0)
        self.assertEqual(row['defects'][0].closed_by_run_id, run.pk)
        self.client.force_login(self.analyst)
        response = self.client.get(reverse('workflow:traceability_report', args=[self.item.pk]))
        self.assertContains(response, f'/sonuclar/{run.pk}/')

    def test_all_defects_counted_once(self):
        self.make_defect(title='Birinci hata'); self.make_defect(title='İkinci hata')
        data = s.traceability_data(self.item)
        self.assertEqual(data['case_total'], 1)
        self.assertEqual(data['unresolved_total'], 2)
        self.assertEqual(len(data['trace_requirements'][0]['cases'][0]['defects']), 2)

    def test_report_and_csv_denied_for_unrelated_users(self):
        for user in (self.other, self.developer2):
            self.client.force_login(user)
            for name in ('traceability_report', 'traceability_csv'):
                self.assertEqual(self.client.get(reverse('workflow:'+name, args=[self.item.pk])).status_code, 404)

    def test_report_and_csv_available_to_visible_roles(self):
        for user in (self.requester, self.developer, self.analyst, self.manager):
            self.client.force_login(user)
            for name in ('traceability_report', 'traceability_csv'):
                self.assertEqual(self.client.get(reverse('workflow:'+name, args=[self.item.pk])).status_code, 200)

    def test_report_csv_includes_uncovered_requirement_and_escapes_formula(self):
        s.save_requirement(self.analyst, self.item.pk, self.req_data(title='=FORMULA()'))
        self.client.force_login(self.analyst)
        response = self.client.get(reverse('workflow:traceability_csv', args=[self.item.pk]))
        rows = list(csv.reader(io.StringIO(response.content.decode('utf-8-sig'))))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[2][2], "'=FORMULA()")
        self.assertEqual(rows[2][7], 'Senaryo eksik')

    def test_old_execution_snapshot_without_analysis_still_renders(self):
        run = self.run_result()
        old_snapshot = {k: v for k, v in run.snapshot.items() if k != 'analysis'}
        # Simulates historical V1 data; application endpoints cannot rewrite a run.
        TestExecution.objects.filter(pk=run.pk).update(snapshot=old_snapshot)
        self.client.force_login(self.analyst)
        response = self.client.get(reverse('workflow:execution_detail', args=[run.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Bu eski sürüm test kaydında')

    def test_http_analysis_update_and_comment_validation(self):
        self.client.force_login(self.analyst)
        self.item.refresh_from_db()
        response = self.client.post(reverse('workflow:request_edit', args=[self.item.pk]), {
            **self.request_data(assigned_to=self.developer.pk, business_rules='Zorunluluk kuralı',
                assumptions='Test ortamı hazır', dependencies='Kayıt ekranı', risks='Eksik senaryo'),
            'revision': self.item.revision})
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.business_rules, 'Zorunluluk kuralı')
        response = self.client.post(reverse('workflow:comment_create', args=[self.item.pk]), {'body': ' '})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(RequestComment.objects.exists())
