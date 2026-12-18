import csv
import io
from django.core.exceptions import ValidationError
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import translation
from . import tests as original, services as s
from .forms import RequestForm, UserForm
from .models import RequestComment, WorkRequest


class LanguageTests(TestCase):
    request_data = staticmethod(original.WorkflowTests.request_data)
    req_data = staticmethod(original.WorkflowTests.req_data)
    case_data = staticmethod(original.WorkflowTests.case_data)
    run_result = original.WorkflowTests.run_result
    make_defect = original.WorkflowTests.make_defect

    @classmethod
    def setUpTestData(cls):
        original.WorkflowTests.setUpTestData.__func__(cls)

    def english(self, user=None):
        self.client.force_login(user or self.analyst)
        self.client.cookies['django_language'] = 'en'

    def test_english_dashboard_and_language_attribute(self):
        self.english()
        response = self.client.get('/legacy/')
        self.assertContains(response, 'Track your workflow')
        self.assertContains(response, '<html lang="en">')
        self.assertContains(response, 'Work requests')
        self.assertNotContains(response, 'Süreçlerinizi takip edin')

    def test_language_switch_csrf_and_persistence(self):
        client = Client(enforce_csrf_checks=True)
        client.get(reverse('login'))
        self.assertEqual(client.post(reverse('set_language'), {'language':'en','next':'/giris/'}).status_code, 403)
        response = client.post(reverse('set_language'), {'language':'en','next':'/giris/',
            'csrfmiddlewaretoken':client.cookies['csrftoken'].value})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(client.cookies['django_language'].value, 'en')
        self.assertContains(client.get(reverse('login')), 'Sign in to your account')
        client.post(reverse('set_language'), {'language':'tr','next':'/giris/',
            'csrfmiddlewaretoken':client.cookies['csrftoken'].value})
        self.assertContains(client.get(reverse('login')), 'Hesabınıza giriş yapın')

    def test_english_forms_and_model_choices(self):
        with translation.override('en'):
            form = RequestForm(instance=self.item, advanced=True)
            self.assertEqual(str(form.fields['business_rules'].label), 'Business rules')
            self.assertEqual(str(form.fields['risks'].label), 'Risks and mitigations')
            self.assertEqual(str(WorkRequest.Priority.HIGH.label), 'High')
            self.assertEqual(str(WorkRequest.Status.TESTING.label), 'Testing')

    def test_english_workflow_errors(self):
        with translation.override('en'):
            with self.assertRaises(ValidationError) as error:
                s.change_status(self.analyst, self.item.pk, 'completed')
            self.assertIn('Not executed', str(error.exception))
            with self.assertRaises(ValidationError) as error:
                s.add_comment(self.analyst, self.item.pk, 'x'*3001)
            self.assertIn('3000 characters', str(error.exception))

    def test_english_custom_user_validation(self):
        with translation.override('en'):
            form = UserForm({'username':self.manager.username,'role':'requester','password':''},
                target=self.manager, actor=self.manager)
            self.assertFalse(form.is_valid())
            self.assertIn('cannot remove your own administrator', str(form.non_field_errors()))

    def test_english_traceability_and_csv(self):
        self.english()
        response = self.client.get(reverse('workflow:traceability_report', args=[self.item.pk]))
        self.assertContains(response, 'Traceability report')
        self.assertContains(response, 'Test case coverage')
        response = self.client.get(reverse('workflow:traceability_csv', args=[self.item.pk]))
        rows = list(csv.reader(io.StringIO(response.content.decode('utf-8-sig'))))
        self.assertEqual(rows[0][2], 'Requirement')
        self.assertEqual(rows[1][7], 'Not executed')

    def test_user_content_is_not_automatically_translated(self):
        s.add_comment(self.requester, self.item.pk, 'Bu yorum Türkçe kalmalıdır.')
        self.english()
        response = self.client.get(reverse('workflow:request_detail', args=[self.item.pk]))
        self.assertContains(response, 'Team comments')
        self.assertContains(response, 'Bu yorum Türkçe kalmalıdır.')
        self.assertContains(response, self.item.title)
        self.assertEqual(RequestComment.objects.get().body, 'Bu yorum Türkçe kalmalıdır.')

    def test_all_main_and_edit_pages_render_in_english(self):
        defect = self.make_defect()
        self.english(self.manager)
        urls = ['/legacy/', '/talepler/', '/hatalar/', '/kullanicilar/', '/kullanicilar/yeni/', '/sifre/',
            reverse('workflow:request_detail', args=[self.item.pk]), reverse('workflow:request_edit', args=[self.item.pk]),
            reverse('workflow:requirement_edit', args=[self.item.pk,self.req.pk]),
            reverse('workflow:case_edit', args=[self.req.pk,self.case.pk]),
            reverse('workflow:case_detail', args=[self.case.pk]),
            reverse('workflow:execution_detail', args=[defect.execution_id]),
            reverse('workflow:execution_create', args=[self.case.pk]),
            reverse('workflow:defect_detail', args=[defect.pk]), reverse('workflow:defect_fix', args=[defect.pk])]
        for url in urls:
            with self.subTest(url=url):
                self.english(self.manager if url.startswith('/kullanicilar/') else self.developer if url == reverse('workflow:defect_fix', args=[defect.pk]) else self.analyst)
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, '<html lang="en">')

    def test_language_switch_does_not_change_permissions(self):
        self.english(self.other)
        self.assertEqual(self.client.get(reverse('workflow:traceability_report', args=[self.item.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('workflow:user_list')).status_code, 403)

    def test_english_success_message_and_comment_author(self):
        self.english(self.requester)
        response = self.client.post(reverse('workflow:comment_create', args=[self.item.pk]), {'body':'My review note'}, follow=True)
        self.assertContains(response, 'The comment was added.')
        self.assertEqual(RequestComment.objects.get().author_id, self.requester.pk)
