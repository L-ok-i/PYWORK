from django.conf import settings
from django.db import models
from django.utils import timezone
import uuid


def company_logo_path(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower()
    ident = instance.pk or uuid.uuid4().hex
    return f'company_logo/company_{ident}/logo.{ext}'

class EmploymentType(models.TextChoices):
    FULL_TIME = "FULL_TIME", "Полная занятость"
    PART_TIME = "PART_TIME", "Частичная занятость"
    REMOTE = "REMOTE", "Удалённая работа"
    INTERNSHIP = "INTERNSHIP", "Стажировка"
    FREELANCE = "FREELANCE", "Фриланс"



class Skill(models.Model):
    class Category(models.TextChoices):
        LANGUAGE = "LANGUAGE", "Язык программирования"
        FRAMEWORK = "FRAMEWORK", "Фреймворк / библиотека"
        DATABASE = "DATABASE", "База данных"
        DEVOPS = "DEVOPS", "DevOps / инфраструктура"
        TOOL = "TOOL", "Инструмент"

    name = models.CharField(max_length=100, unique=True, verbose_name="Название")
    category = models.CharField(
        max_length=20, choices=Category.choices,
        default=Category.TOOL, verbose_name="Категория",
    )

    class Meta:
        db_table = "accounts_skill"
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"
        ordering = ("name",)

    def __str__(self):
        return self.name


class VacancyQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Vacancy.Status.PUBLISHED)

    def with_related(self):
        return self.select_related("employer").prefetch_related("skills")


class Vacancy(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Черновик"
        PUBLISHED = "PUBLISHED", "Опубликована"
        ARCHIVED = "ARCHIVED", "В архиве"
        CLOSED = "CLOSED", "Закрыта"

    class Currency(models.TextChoices):
        RUB = "RUB", "₽"
        USD = "USD", "$"
        EUR = "EUR", "€"

    class EnglishLevel(models.TextChoices):
        ANY = "", "Не требуется"
        A1 = "A1", "A1"
        A2 = "A2", "A2"
        B1 = "B1", "B1"
        B2 = "B2", "B2"
        C1 = "C1", "C1"
        C2 = "C2", "C2"

    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vacancies",
        verbose_name="Работодатель",
    )

    source = models.CharField(max_length=50, blank=True, null=True, verbose_name="Источник")
    external_id = models.CharField(max_length=255, blank=True, null=True, verbose_name="ID на внешнем сайте")
    title = models.CharField(max_length=200, verbose_name="Название вакансии")
    description = models.TextField(verbose_name="Описание")
    requirements = models.TextField(blank=True, default="", verbose_name="Требования")
    responsibilities = models.TextField(blank=True, default="", verbose_name="Обязанности")
    conditions = models.TextField(blank=True, default="", verbose_name="Условия")

    company_name = models.CharField(max_length=255, blank=True, default="", verbose_name="Компания")
    company_logo = models.ImageField(upload_to=company_logo_path, blank=True, null=True)
    company_website = models.URLField(blank=True, null=True, verbose_name="Сайт компании")

    city = models.CharField(max_length=255, blank=True, default="", verbose_name="Город")
    is_remote = models.BooleanField(default=False, verbose_name="Удалённо")

    salary_min = models.PositiveIntegerField(blank=True, null=True, verbose_name="Зарплата от")
    salary_max = models.PositiveIntegerField(blank=True, null=True, verbose_name="Зарплата до")
    currency = models.CharField(
        max_length=3, choices=Currency.choices,
        default=Currency.RUB, verbose_name="Валюта",
    )
    salary_negotiable = models.BooleanField(default=False, verbose_name="По договорённости")

    experience_years_min = models.PositiveIntegerField(
        blank=True, null=True, verbose_name="Опыт от (лет)"
    )
    english_level = models.CharField(
        max_length=2, choices=EnglishLevel.choices,
        blank=True, default="", verbose_name="Английский",
    )
    
    employment_types = models.CharField(max_length=255, choices=EmploymentType.choices, blank=True, default="", verbose_name="Тип занятости")

    skills = models.ManyToManyField(
        Skill, blank=True, related_name="vacancies", verbose_name="Навыки"
    )

    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.DRAFT, verbose_name="Статус",
    )
    views_count = models.PositiveIntegerField(default=0, verbose_name="Просмотров")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(blank=True, null=True, verbose_name="Опубликовано")

    objects = VacancyQuerySet.as_manager()

    class Meta:
        verbose_name = "Вакансия"
        verbose_name_plural = "Вакансии"
        ordering = ("-published_at", "-created_at")
        constraints = [
            models.UniqueConstraint(
                fields=['source', 'external_id'], 
                name='unique_source_external_id'
            )
        ]
        indexes = [
            models.Index(fields=["status", "-published_at"]),
            models.Index(fields=["city"]),
            models.Index(fields=["is_remote"]),
        ]

    def save(self, *args, **kwargs):
        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    @property
    def employment_types_display(self):
        if not self.employment_types:
            return []
        labels = []
        for et in self.employment_types.split(','):
            et = et.strip()
            if not et:
                continue
            try:
                labels.append(EmploymentType(et).label)
            except ValueError:
                continue
        return labels

    def __str__(self):
        return self.title