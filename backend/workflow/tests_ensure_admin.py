import io
from unittest import mock
from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import TestCase


class EnsureAdminTests(TestCase):
    def run_cmd(self, password, name='canli_yonetici'):
        with mock.patch('sys.stdin', io.StringIO(password + '\n')):
            call_command('ensure_admin', name, stdout=io.StringIO())

    def test_creates_then_updates_superuser(self):
        self.run_cmd('Guclu-Parola-2026!x')
        user = get_user_model().objects.get(username='canli_yonetici')
        self.assertTrue(user.is_superuser and user.check_password('Guclu-Parola-2026!x'))
        self.run_cmd('Baska-Parola-2026!y')
        user.refresh_from_db()
        self.assertTrue(user.check_password('Baska-Parola-2026!y'))

    def test_rejects_empty_and_weak_password(self):
        with self.assertRaises(CommandError):
            self.run_cmd('')
        with self.assertRaises(CommandError):
            self.run_cmd('123')
        self.assertFalse(get_user_model().objects.filter(username='canli_yonetici').exists())
