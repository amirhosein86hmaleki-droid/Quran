from django import forms
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.core.exceptions import ValidationError

from .models import User, phone_validator,Profile


class UserCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="گذرواژه", widget=forms.PasswordInput, required=False)
    password2 = forms.CharField(label="تکرار گذرواژه", widget=forms.PasswordInput, required=False)

    class Meta:
        model = User
        fields = ["phone", "email"]

    def clean_email(self):
        return self.cleaned_data.get("email") or None

    def clean_password2(self):
        p1 = self.cleaned_data.get("password1")
        p2 = self.cleaned_data.get("password2")
        if p1 != p2:
            raise ValidationError("گذرواژه‌ها یکسان نیستند")
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data.get("password1") or None)
        if commit:
            user.save()
        return user


class UserChangeForm(forms.ModelForm):
    password = ReadOnlyPasswordHashField()

    class Meta:
        model = User
        fields = ["phone", "email", "password", "is_active",
                  "is_staff", "is_superuser", "is_verified"]

    def clean_email(self):
        return self.cleaned_data.get("email") or None


class LoginForm(forms.Form):
    phone = forms.CharField(
        max_length=11, validators=[phone_validator],
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"})
    )


class RegisterForm(forms.Form):
    phone = forms.CharField(
        max_length=11, validators=[phone_validator],
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )


class CheckOtpForm(forms.Form):
    code = forms.RegexField(
        regex=r"^\d{6}$", error_messages={"invalid": "کد باید ۶ رقم باشد"},
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["first_name", "last_name", "birth_date", "avatar"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "birth_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }