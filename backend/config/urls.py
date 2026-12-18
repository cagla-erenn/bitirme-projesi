from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.conf import settings
from django.views.static import serve
from django.views.generic import RedirectView
from api.frontend import index

urlpatterns = [
    path('', RedirectView.as_view(url='/app/', permanent=False)),
    path('app/', index, name='frontend'),
    path('api/v1/', include('api.urls')),
    path('health/', include('api.health_urls')),
    path('dil/', include('django.conf.urls.i18n')),
    path('admin/', admin.site.urls),
    path('giris/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('cikis/', auth_views.LogoutView.as_view(), name='logout'),
    path('sifre/', auth_views.PasswordChangeView.as_view(
        template_name='workflow/form.html', success_url='/legacy/'), name='password_change'),
    path('', include('workflow.urls')),
]
if settings.DEBUG:
    urlpatterns.insert(0, path('assets/<path:path>', serve, {'document_root': settings.BASE_DIR.parent / 'frontend' / 'dist' / 'assets'}))
