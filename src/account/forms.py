from django import forms
from django.contrib.auth import get_user_model
from .models import SeekerProfile, EmployerProfile

User = get_user_model()


class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "tg_id", "avatar")
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-input", "placeholder": "Имя пользователя"}),
            "first_name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Имя"}),
            "last_name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Фамилия"}),
            "email": forms.EmailInput(attrs={"class": "form-input", "placeholder": "email@example.com"}),
            "tg_id": forms.TextInput(attrs={"class": "form-input", "placeholder": "ID Telegram"}),
            "avatar": forms.FileInput(attrs={"class": "form-image", "placeholder": "Аватар"})
        }


class SeekerProfileForm(forms.ModelForm):
    class Meta:
        model = SeekerProfile
        fields = ("resume_url", "github_url", "bio")
        widgets = {
            "resume_url": forms.URLInput(attrs={"class": "form-input", "placeholder": "Ссылка на резюме"}),
            "github_url": forms.URLInput(attrs={"class": "form-input", "placeholder": "GitHub"}),
            "bio": forms.Textarea(attrs={"class": "form-textarea", "placeholder": "О себе", "rows": 4}),
        }


class EmployerProfileForm(forms.ModelForm):
    class Meta:
        model = EmployerProfile
        fields = ("company_name", "company_website", "description")
        widgets = {
            "company_name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Название компании"}),
            "company_website": forms.URLInput(attrs={"class": "form-input", "placeholder": "Сайт компании"}),
            "description": forms.Textarea(attrs={"class": "form-textarea", "placeholder": "Описание компании", "rows": 4}),
        }
