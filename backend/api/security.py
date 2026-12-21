import hashlib
import json
import re
from django.db import transaction
from rest_framework.authentication import SessionAuthentication as BaseSessionAuthentication
from rest_framework.response import Response
from .errors import ConflictError
from .models import MutationReceipt
from django.utils.translation import gettext as _


class SessionAuthentication(BaseSessionAuthentication):
    def authenticate_header(self, request):
        return 'Session'


def mutation(request, operation, *, success_status=200):
    """Unique DB key serialises retries across workers; errors roll the receipt back."""
    key = request.headers.get('Idempotency-Key')
    if not key:
        return Response(operation(), status=success_status)
    if not re.fullmatch(r'[A-Za-z0-9_-]{16,80}', key):
        from django.core.exceptions import ValidationError
        raise ValidationError('Idempotency-Key must contain 16–80 letters, digits, _ or -.')
    fingerprint = hashlib.sha256(json.dumps({'path': request.path, 'method': request.method,
                                            'data': request.data}, sort_keys=True, default=str).encode()).hexdigest()
    with transaction.atomic():
        receipt, created = MutationReceipt.objects.get_or_create(actor=request.user, key=key,
                                                                 defaults={'fingerprint': fingerprint})
        if not created:
            if receipt.fingerprint != fingerprint:
                raise ConflictError(_('Aynı işlem anahtarı farklı bir istek için kullanılmış.'))
            return Response(receipt.response, status=receipt.response_status,
                            headers={'Idempotency-Replayed': 'true'})
        data = operation()
        receipt.response = data
        receipt.response_status = success_status
        receipt.save(update_fields=['response', 'response_status'])
        return Response(data, status=success_status)
