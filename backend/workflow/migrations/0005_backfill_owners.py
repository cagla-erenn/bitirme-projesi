from django.db import migrations


def backfill(apps, schema_editor):
    Request = apps.get_model('workflow', 'WorkRequest')
    Log = apps.get_model('workflow', 'ActivityLog')
    Run = apps.get_model('workflow', 'TestExecution')
    User = apps.get_model('auth', 'User')
    allowed = set(User.objects.filter(groups__name__in=['analyst', 'manager']).values_list('pk', flat=True))
    allowed.update(User.objects.filter(is_superuser=True).values_list('pk', flat=True))
    for item in Request.objects.exclude(status='new').iterator():
        analyst = Log.objects.filter(work_request_id=item.pk, actor_id__in=allowed).order_by('created_at', 'pk').values_list('actor_id', flat=True).first()
        tester = Run.objects.filter(test_case__requirement__work_request_id=item.pk, executed_by_id__in=allowed).order_by('-executed_at', '-pk').values_list('executed_by_id', flat=True).first()
        item.analyst_id = analyst
        item.assigned_tester_id = tester or analyst
        item.save(update_fields=['analyst', 'assigned_tester'])


class Migration(migrations.Migration):
    dependencies = [('workflow', '0004_workrequest_analyst_workrequest_assigned_tester_and_more')]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
