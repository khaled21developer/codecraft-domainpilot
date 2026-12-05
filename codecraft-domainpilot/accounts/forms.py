from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User


class _Styled:
    # إضافة كلاس التنسيق لكل الحقول
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "input")


class RegisterForm(_Styled, UserCreationForm):
    # نموذج التسجيل يعتمد على UserCreationForm فيطبق قواعد قوة كلمة المرور
    email = forms.EmailField(label="البريد الإلكتروني", required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "email"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("هذا البريد مستخدم بحساب آخر.")
        return email


class LoginForm(_Styled, AuthenticationForm):
    pass


class StyledPasswordChangeForm(_Styled, PasswordChangeForm):
    pass
