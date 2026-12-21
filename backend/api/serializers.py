from rest_framework import serializers
from workflow.models import WorkRequest, TestExecution, Defect
from django.utils.translation import gettext as _


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if not isinstance(data, dict):
            raise serializers.ValidationError(_('JSON nesnesi bekleniyor.'))
        unknown = set(data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError({k: [_('Bu alan kabul edilmiyor.')] for k in unknown})
        return super().to_internal_value(data)


class LoginInput(StrictSerializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(trim_whitespace=False, write_only=True)


class RequestCreateInput(StrictSerializer):
    title = serializers.CharField(max_length=150)
    description = serializers.CharField(max_length=20000)
    priority = serializers.ChoiceField(choices=WorkRequest.Priority.choices, default='normal')


class RequestEditInput(RequestCreateInput):
    revision = serializers.IntegerField(min_value=1)
    assigned_to = serializers.IntegerField(min_value=1, allow_null=True, required=False, default=None)
    assigned_tester = serializers.IntegerField(min_value=1, allow_null=True, required=False)
    objective = serializers.CharField(allow_blank=True, required=False, default='', max_length=10000)
    in_scope = serializers.CharField(allow_blank=True, required=False, default='', max_length=10000)
    out_of_scope = serializers.CharField(allow_blank=True, required=False, default='', max_length=10000)
    business_rules = serializers.CharField(allow_blank=True, required=False, default='', max_length=10000)
    assumptions = serializers.CharField(allow_blank=True, required=False, default='', max_length=10000)
    dependencies = serializers.CharField(allow_blank=True, required=False, default='', max_length=10000)
    risks = serializers.CharField(allow_blank=True, required=False, default='', max_length=10000)

    def __init__(self, *args, advanced=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not advanced:
            for name in ('assigned_to', 'assigned_tester', 'objective', 'in_scope', 'out_of_scope', 'business_rules', 'assumptions', 'dependencies', 'risks'):
                self.fields.pop(name)


class RequirementInput(StrictSerializer):
    title = serializers.CharField(max_length=150)
    description = serializers.CharField(max_length=20000)
    acceptance_criteria = serializers.CharField(max_length=10000)
    version = serializers.IntegerField(min_value=1, required=False)


class CaseInput(StrictSerializer):
    title = serializers.CharField(max_length=150)
    preconditions = serializers.CharField(allow_blank=True, required=False, default='', max_length=10000)
    steps = serializers.CharField(max_length=20000)
    expected_result = serializers.CharField(max_length=10000)
    requirement_version = serializers.IntegerField(min_value=1)
    version = serializers.IntegerField(min_value=1, required=False)


class ExecutionInput(StrictSerializer):
    result = serializers.ChoiceField(choices=TestExecution.Result.choices)
    actual_result = serializers.CharField(max_length=20000)
    environment = serializers.CharField(max_length=120)
    case_version = serializers.IntegerField(min_value=1)
    requirement_version = serializers.IntegerField(min_value=1)
    defect_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    fix_attempt = serializers.IntegerField(min_value=1, required=False, allow_null=True)


class DefectInput(StrictSerializer):
    title = serializers.CharField(max_length=150)
    description = serializers.CharField(max_length=20000)
    severity = serializers.ChoiceField(choices=Defect.Severity.choices, default='medium')
    assigned_to = serializers.IntegerField(min_value=1, required=False, default=None, allow_null=True)


class StatusInput(StrictSerializer):
    status = serializers.ChoiceField(choices=WorkRequest.Status.choices)
    revision = serializers.IntegerField(min_value=1)


class AssignmentInput(StrictSerializer):
    assigned_to = serializers.IntegerField(min_value=1, allow_null=True)
    revision = serializers.IntegerField(min_value=1)

class RevisionInput(StrictSerializer):
    revision = serializers.IntegerField(min_value=1)

class ReassignmentInput(StrictSerializer):
    person_id = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=1000)
    revision = serializers.IntegerField(min_value=1)


class FixInput(StrictSerializer):
    fix_notes = serializers.CharField(max_length=20000)
    revision = serializers.IntegerField(min_value=1)


class CommentInput(StrictSerializer):
    body = serializers.CharField(max_length=3000)


class PasswordInput(StrictSerializer):
    old_password = serializers.CharField(trim_whitespace=False)
    new_password1 = serializers.CharField(trim_whitespace=False)
    new_password2 = serializers.CharField(trim_whitespace=False)


class UserInput(StrictSerializer):
    username = serializers.CharField(max_length=150)
    first_name = serializers.CharField(max_length=150, allow_blank=True, default='')
    last_name = serializers.CharField(max_length=150, allow_blank=True, default='')
    role = serializers.ChoiceField(choices=['requester', 'analyst', 'developer', 'manager'])
    is_active = serializers.BooleanField(default=True)
    password = serializers.CharField(required=False, allow_blank=True, trim_whitespace=False, write_only=True)
