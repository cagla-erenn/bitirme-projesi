"""Ana ekran analitiklerinin canlı veriden hesaplandığını doğrular."""
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APIClient
from django.test import TestCase
from workflow.models import WorkRequest
from .tests import person


class DashboardAnalyticsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.analyst = person('dash_analyst', 'analyst')
        cls.developer = person('dash_dev', 'developer')
        cls.requester = person('dash_requester', 'requester')

    def setUp(self):
        self.client = APIClient()

    def get(self, user):
        self.client.force_authenticate(user)
        r = self.client.get('/api/v1/dashboard/')
        self.assertEqual(r.status_code, 200)
        return r.data

    def make(self, title, priority='normal', **kw):
        return WorkRequest.objects.create(title=title, description='x', priority=priority, created_by=self.requester, **kw)

    def test_empty_dashboard_has_zeroed_series(self):
        d = self.get(self.analyst)
        self.assertEqual(len(d['trend']), 14)
        self.assertTrue(all(row['created'] == 0 for row in d['trend']))
        self.assertEqual([b['count'] for b in d['aging']['buckets']], [0, 0, 0, 0])
        self.assertIsNone(d['aging']['oldest'])
        self.assertEqual(d['workload'], [])

    def test_trend_priority_and_aging_follow_database(self):
        self.make('Bugün', 'high')
        old = self.make('Eski talep', 'low')
        WorkRequest.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=20))
        d = self.get(self.analyst)
        self.assertEqual(d['trend'][-1]['created'], 1)
        self.assertEqual(d['priority_counts'], {'low': 1, 'normal': 0, 'high': 1})
        self.assertEqual({b['label']: b['count'] for b in d['aging']['buckets']}['15+'], 1)
        self.assertEqual(d['aging']['oldest']['id'], old.pk)

    def test_workload_counts_stage_owner(self):
        item = self.make('Geliştirme işi')
        WorkRequest.objects.filter(pk=item.pk).update(status='development', assigned_to=self.developer, analyst=self.analyst)
        d = self.get(self.analyst)
        row = next(r for r in d['workload'] if r['id'] == self.developer.pk)
        self.assertEqual((row['development'], row['total']), (1, 1))
