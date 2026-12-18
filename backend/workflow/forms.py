from django.utils.translation import gettext_lazy as _
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import Defect, Requirement, TestCase, WorkRequest, TestExecution
from .permissions import ROLES
User = get_user_model()
ANALYSIS_FIELDS = ['objective', 'in_scope', 'out_of_scope', 'business_rules', 'assumptions', 'dependencies', 'risks']

def developers():
    return User.objects.filter(is_active=True, groups__name='developer').distinct().order_by('username')

class RequestForm(forms.ModelForm):
    revision = forms.IntegerField(widget=forms.HiddenInput, required=False)

    class Meta:
        model = WorkRequest
        fields = ['title', 'description', 'priority', 'assigned_to', 'assigned_tester', *ANALYSIS_FIELDS]
        widgets = {name: forms.Textarea(attrs={'rows': 4}) for name in ['description', *ANALYSIS_FIELDS]}

    def __init__(self, *args, advanced=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not advanced:
            for name in ['assigned_to', 'assigned_tester', *ANALYSIS_FIELDS]:
                self.fields.pop(name)
        else:
            self.fields['assigned_to'].queryset = developers()
            self.fields['assigned_tester'].queryset = User.objects.filter(is_active=True, groups__name__in=['analyst', 'manager']).distinct()
        self.fields['revision'].initial = self.instance.revision if self.instance.pk else 0

class CommentForm(forms.Form):
    body = forms.CharField(label=_('Yorumunuz'), max_length=3000, widget=forms.Textarea(attrs={'rows': 3, 'placeholder': _('Talebe ilişkin sorunuzu, açıklamanızı veya ekip notunuzu yazın.')}))

class RequirementForm(forms.ModelForm):
    version = forms.IntegerField(widget=forms.HiddenInput)

    class Meta:
        model = Requirement
        fields = ['title', 'description', 'acceptance_criteria']
        widgets = {n: forms.Textarea(attrs={'rows': 4}) for n in ['description', 'acceptance_criteria']}

class CaseForm(forms.ModelForm):
    version = forms.IntegerField(widget=forms.HiddenInput)
    requirement_version = forms.IntegerField(widget=forms.HiddenInput)

    class Meta:
        model = TestCase
        fields = ['title', 'preconditions', 'steps', 'expected_result']
        widgets = {n: forms.Textarea(attrs={'rows': 4}) for n in ['preconditions', 'steps', 'expected_result']}

class ExecutionForm(forms.Form):
    result = forms.ChoiceField(label=_('Test sonucu'), choices=TestExecution.Result.choices)
    actual_result = forms.CharField(label=_('Gerçekleşen sonuç'), widget=forms.Textarea(attrs={'rows': 5}), help_text=_('Hedef uygulamada manuel uyguladığınız testte ne gözlemlediğinizi yazın.'))
    environment = forms.CharField(label=_('Test ortamı'), max_length=120, initial=_('Yerel demo'))
    case_version = forms.IntegerField(widget=forms.HiddenInput)
    requirement_version = forms.IntegerField(widget=forms.HiddenInput)
    fix_attempt = forms.IntegerField(widget=forms.HiddenInput, required=False)

class DefectForm(forms.ModelForm):

    class Meta:
        model = Defect
        fields = ['title', 'description', 'severity', 'assigned_to']
        widgets = {'description': forms.Textarea(attrs={'rows': 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_to'].queryset = developers()

class AssignForm(forms.Form):
    assigned_to = forms.ModelChoiceField(label=_('Geliştirici'), queryset=User.objects.none(), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_to'].queryset = developers()

class FixForm(forms.Form):
    fix_notes = forms.CharField(label=_('Düzeltme açıklaması'), widget=forms.Textarea(attrs={'rows': 5}))

class UserForm(forms.Form):
    username = forms.RegexField(label=_('Kullanıcı adı'), regex='^[\\w.@+-]+$', max_length=150, error_messages={'invalid': _('Harf, sayı ve @ . + - _ karakterleri kullanılabilir.')})
    first_name = forms.CharField(label=_('Ad'), max_length=150, required=False)
    last_name = forms.CharField(label=_('Soyad'), max_length=150, required=False)
    role = forms.ChoiceField(label=_('Rol'), choices=[(k, v) for k, v in ROLES.items()])
    is_active = forms.BooleanField(label=_('Hesap aktif'), required=False, initial=True)
    password = forms.CharField(label=_('Yeni parola'), required=False, widget=forms.PasswordInput, help_text=_('Yeni kullanıcı için zorunludur. Düzenlemede boş bırakılırsa parola korunur.'))

    def __init__(self, *args, target=None, actor=None, **kwargs):
        self.target, self.actor = (target, actor)
        super().__init__(*args, **kwargs)

    def clean(self):
        data = super().clean()
        name = data.get('username')
        if name and User.objects.filter(username=name).exclude(pk=self.target.pk if self.target else None).exists():
            self.add_error('username', _('Bu kullanıcı adı kullanılıyor.'))
        password = data.get('password')
        if not self.target and (not password):
            self.add_error('password', _('Yeni kullanıcı için parola girin.'))
        if password:
            try:
                validate_password(password, User(username=name or '', first_name=data.get('first_name', ''), last_name=data.get('last_name', '')))
            except ValidationError as error:
                self.add_error('password', error)
        if self.target and self.actor and (self.target.pk == self.actor.pk):
            if not data.get('is_active') or data.get('role') != 'manager':
                self.add_error(None, _('Kendi yönetici yetkinizi veya aktifliğinizi kaldıramazsınız.'))
        return data
