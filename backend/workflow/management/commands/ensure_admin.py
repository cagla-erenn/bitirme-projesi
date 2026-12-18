"""Yönetici hesabını oluşturur/günceller. Parola yalnızca standart girişten okunur
(komut satırına, loglara veya ortam değişkenine yazılmaz).

Kullanım: printf '%s\n' "$PAROLA" | python manage.py ensure_admin yonetici
"""
import sys
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Yönetici hesabını oluşturur veya parolasını günceller; parola stdin ile verilir.'

    def add_arguments(self, parser):
        parser.add_argument('username')

    def handle(self, *args, username, **options):
        password = sys.stdin.readline().rstrip('\r\n')
        if not password:
            raise CommandError('Parola standart girişten verilmelidir.')
        user, created = get_user_model().objects.get_or_create(username=username)
        try:
            validate_password(password, user)
        except ValidationError as error:
            if created:
                user.delete()
            raise CommandError(' '.join(error.messages))
        user.is_staff = user.is_superuser = user.is_active = True
        user.set_password(password)
        user.save()
        self.stdout.write(self.style.SUCCESS(f"Yönetici {'oluşturuldu' if created else 'güncellendi'}: {username}"))
