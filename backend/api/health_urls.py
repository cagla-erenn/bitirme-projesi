from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.urls import path


def live(request):
    return JsonResponse({'status': 'ok', 'instance': settings.INSTANCE_ID})


def ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except Exception:
        return JsonResponse({'status': 'unavailable'}, status=503)
    return JsonResponse({'status': 'ready', 'instance': settings.INSTANCE_ID, 'database': connection.vendor})


urlpatterns = [path('live/', live), path('ready/', ready)]
