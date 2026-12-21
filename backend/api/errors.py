from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404, JsonResponse
from rest_framework.exceptions import APIException
from workflow.services import StaleUpdate
from django.utils.translation import gettext as _


class ConflictError(ValidationError):
    """The submitted revision no longer matches the locked database record."""


def api_exception_handler(exc, context):
    from rest_framework.views import exception_handler
    if isinstance(exc, ValidationError):
        fields = exc.message_dict if hasattr(exc, 'message_dict') else {}
        message = ' '.join(str(x) for x in exc.messages)
        is_conflict = isinstance(exc, (ConflictError, StaleUpdate))
        return JsonResponse({'error': {'code': 'conflict' if is_conflict else 'validation_error',
                                     'message': message, 'fields': fields}}, status=409 if is_conflict else 400)
    response = exception_handler(exc, context)
    if response is not None:
        data = response.data
        message = str(data.get('detail', _('Alanları kontrol edin.'))) if isinstance(data, dict) else _('İstek geçersiz.')
        response.data = {'error': {'code': getattr(exc, 'default_code', 'request_error'), 'message': message,
                                  'fields': data if isinstance(data, dict) and 'detail' not in data else {}}}
    return response


def csrf_failure(request, reason=''):
    if request.path.startswith('/api/'):
        return JsonResponse({'error': {'code': 'csrf_failed', 'message': _('Güvenlik doğrulaması geçersiz. Sayfayı yenileyin.'), 'fields': {}}}, status=403)
    from django.views.csrf import csrf_failure as default_failure
    return default_failure(request, reason=reason)
