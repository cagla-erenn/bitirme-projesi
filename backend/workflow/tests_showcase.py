import io
from collections import Counter
from unittest import mock
from django.core.management import call_command
from django.test import TestCase
from workflow import services as s
from workflow.models import Defect, WorkRequest


class ShowcaseSeedTests(TestCase):
    def run_seed(self):
        with mock.patch.dict('os.environ', {'DEMO_PASSWORD': 'Test-Demo-Parola-2026'}):
            call_command('seed_showcase', stdout=io.StringIO())

    def test_every_stage_is_populated_through_workflow_rules(self):
        self.run_seed()
        counts = Counter(WorkRequest.objects.values_list('status', flat=True))
        self.assertEqual(counts, {'new': 4, 'analysis': 3, 'development': 3, 'testing': 4, 'completed': 5})
        self.assertEqual(Counter(Defect.objects.values_list('status', flat=True)), {'open': 2, 'retest': 1, 'closed': 1})
        for item in WorkRequest.objects.filter(status='completed'):
            self.assertEqual(s.completion_issues(item), [], item.title)
        for item in WorkRequest.objects.exclude(status='new'):
            self.assertTrue(item.activities.exists(), item.title)

    def test_is_idempotent(self):
        self.run_seed()
        before = WorkRequest.objects.count()
        self.run_seed()
        self.assertEqual(WorkRequest.objects.count(), before)
