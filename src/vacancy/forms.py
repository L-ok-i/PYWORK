from django import forms

from .models import EmploymentType, Skill, Vacancy


class VacancyForm(forms.ModelForm):
    employment_types = forms.MultipleChoiceField(
        choices=EmploymentType.choices,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Тип занятости",
    )
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.order_by("name"),
        required=False,
        widget=forms.MultipleHiddenInput(),
        label="Навыки",
    )
    status = forms.ChoiceField(
        choices=(
            (Vacancy.Status.PUBLISHED, "Опубликовать сразу"),
            (Vacancy.Status.DRAFT, "Сохранить как черновик"),
        ),
        initial=Vacancy.Status.PUBLISHED,
        label="Статус",
    )

    class Meta:
        model = Vacancy
        fields = (
            "title",
            "company_name", "company_logo", "company_website",
            "city", "is_remote",
            "salary_min", "salary_max", "currency", "salary_negotiable",
            "experience_years_min", "english_level",
            "employment_types", "skills",
            "description", "requirements", "responsibilities", "conditions",
            "status",
        )
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Python Backend Developer"}),
            "company_name": forms.TextInput(attrs={"placeholder": "Название компании"}),
            "company_website": forms.URLInput(attrs={"placeholder": "https://example.com"}),
            "city": forms.TextInput(attrs={"placeholder": "Москва или Удалённо"}),
            "salary_min": forms.NumberInput(attrs={"placeholder": "100000", "min": 0, "step": 1000}),
            "salary_max": forms.NumberInput(attrs={"placeholder": "250000", "min": 0, "step": 1000}),
            "experience_years_min": forms.NumberInput(attrs={"placeholder": "1", "min": 0, "max": 50}),
            "description": forms.Textarea(attrs={"rows": 8, "placeholder": "Чем предстоит заниматься, стек, команда…"}),
            "requirements": forms.Textarea(attrs={"rows": 5, "placeholder": "Что важно: опыт, технологии, английский…"}),
            "responsibilities": forms.Textarea(attrs={"rows": 5, "placeholder": "Ключевые задачи"}),
            "conditions": forms.Textarea(attrs={"rows": 5, "placeholder": "Что предлагаем: оформление, бонусы, график…"}),
        }
        help_texts = {
            "company_logo": "PNG или JPG, лучше квадратное изображение.",
            "salary_negotiable": "Отметьте, если зарплата обсуждается на собеседовании.",
            "is_remote": "Вакансия доступна полностью удалённо.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["description"].required = True
        if self.instance and self.instance.pk and self.instance.employment_types:
            self.initial["employment_types"] = self.instance.employment_types.split(",")

    def clean_employment_types(self):
        return ",".join(self.cleaned_data.get("employment_types") or [])

    def clean(self):
        cleaned = super().clean()

        if cleaned.get("salary_negotiable"):
            cleaned["salary_min"] = None
            cleaned["salary_max"] = None
            return cleaned

        salary_min = cleaned.get("salary_min")
        salary_max = cleaned.get("salary_max")
        if salary_min and salary_max and salary_min > salary_max:
            self.add_error("salary_max", "«Зарплата до» не может быть меньше «Зарплаты от»")

        return cleaned
