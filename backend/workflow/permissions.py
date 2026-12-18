from django.utils.translation import gettext_lazy as _
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from .models import WorkRequest
ROLES = {'manager': _('Yönetici'), 'analyst': _('Analist / Test sorumlusu'), 'developer': _('Geliştirici'), 'requester': _('Talep sahibi')}

def role(user):
    if not user.is_authenticated or not user.is_active:
        return ''
    if user.is_superuser:
        return 'manager'
    names = set(user.groups.values_list('name', flat=True))
    return next((r for r in ROLES if r in names), '')

def require_role(user, *roles):
    if role(user) not in roles:
        raise PermissionDenied(_('Bu işlem için yetkiniz yok.'))

def visible_requests(user):
    r = role(user)
    qs = WorkRequest.objects.select_related('created_by', 'assigned_to', 'analyst', 'assigned_tester')
    if r in ('manager', 'analyst'):
        return qs
    if r == 'requester':
        return qs.filter(created_by=user)
    if r == 'developer':
        return qs.filter(Q(assigned_to=user) | Q(requirements__test_cases__executions__defects__assigned_to=user)).distinct()
    return qs.none()

def can_edit_request(user, item):
    r = role(user)
    return (r in ('manager', 'analyst') and item.owner_id == user.pk) or (r == 'requester' and item.created_by_id == user.pk and item.status == 'new')

def require_owner(user, item):
    if item.owner_id != user.pk:
        raise PermissionDenied(_('Bu aşama başka bir kullanıcıya atanmış. Kaydı yalnızca sorumlu kişi değiştirebilir.'))

def role_context(request):
    r = role(request.user)
    return {'current_role': r, 'role_label': ROLES.get(r, _('Rol atanmamış')), 'is_analyst': r in ('manager', 'analyst'), 'is_manager': r == 'manager'}
