"""API hata mesajları seçilen dilde döner (Accept-Language: en)."""
from django.test import TestCase
from rest_framework.test import APIClient
from workflow import services as s
from .tests import person


class EnglishApiMessagesTests(TestCase):
    def setUp(self):
        self.analyst = person('i18n_analyst', 'analyst')
        self.requester = person('i18n_requester', 'requester')
        self.client = APIClient(HTTP_ACCEPT_LANGUAGE='en')

    def test_transition_rejection_lists_every_issue_in_english(self):
        item = s.create_request(self.requester, {'title': 'I18n', 'description': 'x', 'priority': 'normal'})
        item = s.change_status(self.analyst, item.pk, 'analysis')
        self.client.force_authenticate(self.analyst)
        r = self.client.post(f'/api/v1/requests/{item.pk}/status/', {'status': 'development', 'revision': item.revision}, format='json')
        self.assertEqual(r.status_code, 400)
        message = r.json()['error']['message']
        for text in ('Add a requirement', 'Fill in the analysis objective', 'Fill in the in-scope items', 'Assign a developer'):
            self.assertIn(text, message)
        self.assertNotRegex(message, '[ğışçöüĞİŞÇÖÜ]')

    def test_validation_and_idempotency_messages_in_english(self):
        self.client.force_authenticate(self.analyst)
        r = self.client.post('/api/v1/requests/', {'title': 'A', 'description': 'B', 'status': 'completed'}, format='json')
        self.assertEqual(r.json()['error']['fields']['status'], ['This field is not accepted.'])
        key = 'i18n-idempotency-key-01'
        self.client.post('/api/v1/requests/', {'title': 'A', 'description': 'B'}, format='json', HTTP_IDEMPOTENCY_KEY=key)
        r = self.client.post('/api/v1/requests/', {'title': 'Other', 'description': 'B'}, format='json', HTTP_IDEMPOTENCY_KEY=key)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()['error']['message'], 'The same idempotency key was used for a different request.')
