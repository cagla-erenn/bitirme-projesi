from django.db import migrations


def create_roles(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    for name in ('manager', 'analyst', 'developer', 'requester'):
        Group.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [('workflow', '0001_initial')]
    operations = [migrations.RunPython(create_roles, migrations.RunPython.noop)]
