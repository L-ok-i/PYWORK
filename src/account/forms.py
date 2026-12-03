from django import forms
from django.contrib.auth import get_user_model
from .models import SeekerProfile, EmployerProfile, WorkExperience, Education, SeekerSkill
from vacancy.models import EmploymentType
from vacancy.models import Skill

User = get_user_model()


class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "avatar")
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-input", "placeholder": "Никнейм"}),
            "first_name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Имя"}),
            "last_name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Фамилия"}),
            "email": forms.EmailInput(attrs={"class": "form-input", "placeholder": "email@example.com"}),
            "avatar": forms.FileInput(attrs={"class": "form-image", "placeholder": "Аватар"})
        }


class SeekerProfileForm(forms.ModelForm):
    employment_types = forms.MultipleChoiceField(
        choices=EmploymentType.choices,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-checkbox"}),
        required=False,
        label="Типы занятости",
    )

    class Meta:
        model = SeekerProfile
        fields = (
            "phone", "city", "desired_position", "salary_min", "salary_max", "currency",
            "english_level", "experience_years", "employment_types",
            "resume_url", "github_url", "portfolio_url", "bio",
        )
        widgets = {
            "phone": forms.TextInput(attrs={"class": "form-input", "placeholder": "+7 (999) 123-45-67"}),
            "city": forms.TextInput(attrs={"class": "form-input", "placeholder": "Москва"}),
            "desired_position": forms.TextInput(attrs={"class": "form-input", "placeholder": "Python Backend Developer"}),
            "salary_min": forms.NumberInput(attrs={"class": "form-input", "placeholder": "100000", "min": 0}),
            "salary_max": forms.NumberInput(attrs={"class": "form-input", "placeholder": "250000", "min": 0}),
            "currency": forms.Select(attrs={"class": "form-input"}),
            "english_level": forms.Select(attrs={"class": "form-input"}),
            "experience_years": forms.NumberInput(attrs={"class": "form-input", "placeholder": "3", "min": 0}),
            "resume_url": forms.URLInput(attrs={"class": "form-input", "placeholder": "Ссылка на резюме"}),
            "github_url": forms.URLInput(attrs={"class": "form-input", "placeholder": "GitHub"}),
            "portfolio_url": forms.URLInput(attrs={"class": "form-input", "placeholder": "Портфолио"}),
            "bio": forms.Textarea(attrs={"class": "form-textarea", "placeholder": "О себе", "rows": 4}),
        }
        help_texts = {
            "phone": "Видно только вам",
            "salary_min": "Видно только вам",
            "salary_max": "Видно только вам",
            "currency": "Видно только вам",
            "resume_url": "Видно только вам",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.employment_types:
            self.initial['employment_types'] = self.instance.employment_types.split(',')

    def clean(self):
        cleaned = super().clean()
        salary_min = cleaned.get("salary_min")
        salary_max = cleaned.get("salary_max")
        if salary_min and salary_max and salary_min > salary_max:
            raise forms.ValidationError("«Зарплата от» не может быть больше «Зарплаты до»")
        return cleaned

    def clean_employment_types(self):
        data = self.cleaned_data.get('employment_types') or []
        return ",".join(data)


class WorkExperienceForm(forms.ModelForm):
    class Meta:
        model = WorkExperience
        fields = ("company", "position", "start_date", "end_date", "tech_stack", "description")
        widgets = {
            "company": forms.TextInput(attrs={"class": "form-input", "placeholder": "Яндекс"}),
            "position": forms.TextInput(attrs={"class": "form-input", "placeholder": "Backend-разработчик"}),
            "start_date": forms.DateInput(attrs={"class": "form-input", "type": "date"}, format="%Y-%m-%d"),
            "end_date": forms.DateInput(attrs={"class": "form-input", "type": "date"}, format="%Y-%m-%d"),
            "tech_stack": forms.TextInput(attrs={"class": "form-input", "placeholder": "Python, Django, PostgreSQL"}),
            "description": forms.Textarea(attrs={"class": "form-textarea", "placeholder": "Чем занимались", "rows": 3}),
        }

    def clean(self):
        cleaned = super().clean()
        start_date = cleaned.get("start_date")
        end_date = cleaned.get("end_date")
        if start_date and end_date and end_date < start_date:
            self.add_error("end_date", "Дата окончания не может быть раньше даты начала")
        return cleaned


class EducationForm(forms.ModelForm):
    degree = forms.ChoiceField(
        choices=Education.Degree.choices,
        initial="",
        widget=forms.Select(attrs={"class": "form-input"}),
    )

    class Meta:
        model = Education
        fields = ("institution", "faculty", "degree", "start_year", "end_year")
        widgets = {
            "institution": forms.TextInput(attrs={"class": "form-input", "placeholder": "МГУ им. Ломоносова"}),
            "faculty": forms.TextInput(attrs={"class": "form-input", "placeholder": "Прикладная математика"}),
            "start_year": forms.NumberInput(attrs={"class": "form-input", "min": 1950, "max": 2100}),
            "end_year": forms.NumberInput(attrs={"class": "form-input", "min": 1950, "max": 2100}),
        }
        required = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['institution'].required = False
        self.fields['start_year'].required = False

    def clean(self):
        cleaned = super().clean()
        start_year = cleaned.get("start_year")
        end_year = cleaned.get("end_year")
        if start_year and end_year and end_year < start_year:
            self.add_error("end_year", "Год окончания не может быть раньше года начала")
        return cleaned


class SeekerSkillForm(forms.Form):
    skill = forms.ModelChoiceField(
        queryset=Skill.objects.all(),
        error_messages={
            "required": "Выберите навык из списка.",
            "invalid_choice": "Такого навыка нет в списке — выберите из подсказок.",
        },
    )
    level = forms.ChoiceField(
        choices=SeekerSkill.Level.choices,
        initial=SeekerSkill.Level.BASIC,
        widget=forms.Select(attrs={"class": "form-input"}),
    )


class EmployerProfileForm(forms.ModelForm):
    class Meta:
        model = EmployerProfile
        fields = ("company_name", "company_website", "description")
        widgets = {
            "company_name": forms.TextInput(attrs={"class": "form-input", "placeholder": "Название компании"}),
            "company_website": forms.URLInput(attrs={"class": "form-input", "placeholder": "Сайт компании"}),
            "description": forms.Textarea(attrs={"class": "form-textarea", "placeholder": "Описание компании", "rows": 4}),
        }
