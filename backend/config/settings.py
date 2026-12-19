"""Local capstone settings. See README before deployment."""
import os
import dj_database_url
from pathlib import Path
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.environ.get('DJANGO_DEBUG', '1') == '1'
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    if not DEBUG:
        raise RuntimeError('DJANGO_SECRET_KEY must be set when DEBUG is disabled.')
    secret_file = BASE_DIR / '.local_secret'
    try:
        SECRET_KEY = secret_file.read_text(encoding='utf-8').strip()
    except FileNotFoundError:
        SECRET_KEY = get_random_secret_key()
        secret_file.write_text(SECRET_KEY, encoding='utf-8')
ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]').split(',')
# Render gibi PaaS ortamları dış alan adını ortam değişkeniyle verir (ör. uygulama.onrender.com).
PUBLIC_HOSTNAME = os.environ.get('RENDER_EXTERNAL_HOSTNAME', '')
if PUBLIC_HOSTNAME:
    ALLOWED_HOSTS.append(PUBLIC_HOSTNAME)
FRONTEND_DIST = BASE_DIR.parent / 'frontend' / 'dist'
INSTALLED_APPS = [
    'django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes',
    'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles',
    'workflow.apps.WorkflowConfig', 'rest_framework', 'corsheaders', 'api.apps.ApiConfig',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'api.middleware.SecurityHeadersMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'], 'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages',
        'workflow.permissions.role_context',
    ]},
}]
WSGI_APPLICATION = 'config.wsgi.application'
# IMMEDIATE transactions serialize writers for the single-machine SQLite demo.
DATABASES = {'default': {
    'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'db.sqlite3',
    'ATOMIC_REQUESTS': True,
    'OPTIONS': {'timeout': 20, 'transaction_mode': 'IMMEDIATE'},
}}
if os.environ.get('DATABASE_URL'):
    DATABASES['default'] = dj_database_url.parse(os.environ['DATABASE_URL'], conn_max_age=60)
    DATABASES['default']['ATOMIC_REQUESTS'] = True
    DATABASES['default']['CONN_HEALTH_CHECKS'] = True
elif not DEBUG:
    raise RuntimeError('Production mode requires DATABASE_URL pointing to PostgreSQL.')
if not DEBUG and DATABASES['default']['ENGINE'] != 'django.db.backends.postgresql':
    raise RuntimeError('Production concurrency requires PostgreSQL; SQLite is development-only.')
if os.environ.get('SQLITE_PATH'):
    if DATABASES['default']['ENGINE'] != 'django.db.backends.sqlite3':
        raise RuntimeError('SQLITE_PATH cannot be combined with a PostgreSQL DATABASE_URL.')
    DATABASES['default']['NAME'] = os.environ['SQLITE_PATH']

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['api.security.SessionAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'EXCEPTION_HANDLER': 'api.errors.api_exception_handler',
    'UNAUTHENTICATED_USER': 'django.contrib.auth.models.AnonymousUser',
}
CSRF_FAILURE_VIEW = 'api.errors.csrf_failure'
CORS_ALLOWED_ORIGINS = [x.strip() for x in os.environ.get('CORS_ALLOWED_ORIGINS', '').split(',') if x.strip()]
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = [x.strip() for x in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',') if x.strip()]
if PUBLIC_HOSTNAME:
    CSRF_TRUSTED_ORIGINS.append(f'https://{PUBLIC_HOSTNAME}')
if os.environ.get('TRUST_PROXY', '0') == '1':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
INSTANCE_ID = os.environ.get('INSTANCE_ID', os.environ.get('HOSTNAME', 'local'))
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
LANGUAGE_CODE = 'tr'
LANGUAGES = [('tr', 'Türkçe'), ('en', 'English')]
LOCALE_PATHS = [BASE_DIR / 'locale']
LANGUAGE_COOKIE_AGE = 60 * 60 * 24 * 365
LANGUAGE_COOKIE_HTTPONLY = True
LANGUAGE_COOKIE_SAMESITE = 'Lax'
TIME_ZONE = 'Europe/Istanbul'
USE_I18N = True
USE_TZ = True
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
# Tek container dağıtımında (Render) /assets/* dosyalarını Caddy yerine WhiteNoise sunar.
if os.environ.get('SERVE_FRONTEND_ASSETS', '0') == '1':
    WHITENOISE_ROOT = FRONTEND_DIST
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'workflow:dashboard'
LOGOUT_REDIRECT_URL = 'login'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REDIRECT_EXEMPT = [r'^health/live/$', r'^health/ready/$']

