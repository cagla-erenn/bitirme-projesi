from django.utils.translation import gettext_lazy as _
from django.apps import AppConfig

class WorkflowConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'workflow'
    verbose_name = _('İş ve test yönetimi')
