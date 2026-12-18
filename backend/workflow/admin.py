from django.utils.translation import gettext_lazy as _
from django.contrib import admin
from .models import ActivityLog, Defect, Requirement, RequestComment, TestCase, TestExecution, WorkRequest

class ReadOnlyAdmin(admin.ModelAdmin):
    """Süreç kurallarının admin üzerinden atlanmasını engeller."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(WorkRequest)
class RequestAdmin(ReadOnlyAdmin):
    list_display = ('id', 'title', 'priority', 'status', 'created_by', 'assigned_to')
    list_filter = ('status', 'priority')
    search_fields = ('title',)
for model in (Requirement, TestCase, TestExecution, Defect, ActivityLog, RequestComment):
    admin.site.register(model, ReadOnlyAdmin)
admin.site.site_header = _('Talep ve Test Yönetimi · Sistem yönetimi')
