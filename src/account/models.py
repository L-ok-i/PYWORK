from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.utils import timezone
from datetime import timedelta
import hashlib
import hmac
import secrets
import os


def user_avatar_path(instance, filename):
    ext = filename.split('.')[-1]
    return os.path.join('avatars', f'user_{instance.id}', f'avatar.{ext}')

class CustomUserManager(UserManager):
    def create_user(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", "")
        extra_fields.setdefault("role_selected", False)
        return super().create_user(username, email, password, **extra_fields)

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("role_selected", True)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        SEEKER = "SEEKER", "Соискатель"
        EMPLOYER = "EMPLOYER", "Работодатель"
        ADMIN = "ADMIN", "Администратор"

    email = models.EmailField(unique=True, blank=True, null=True, verbose_name="Почта")
    tg_id = models.CharField(max_length=50, unique=True, blank=True, null=True, verbose_name="ID Telegram")
    role = models.CharField(max_length=20, choices=Role.choices, blank=True, default="", verbose_name="Роль")
    role_selected = models.BooleanField(default=False, verbose_name="Роль выбрана")
    avatar = models.ImageField(upload_to=user_avatar_path, blank=True, null=True, verbose_name="Аватарка")

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    objects = CustomUserManager()

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class EmploymentType(models.Model):
    class Code(models.TextChoices):
        FULL_TIME = "FULL_TIME", "Полная занятость"
        PART_TIME = "PART_TIME", "Частичная занятость"
        REMOTE = "REMOTE", "Удалённая работа"
        INTERNSHIP = "INTERNSHIP", "Стажировка"
        FREELANCE = "FREELANCE", "Фриланс"

    code = models.CharField(max_length=20, choices=Code.choices, unique=True, verbose_name="Код")
    name = models.CharField(max_length=100, verbose_name="Название")

    class Meta:
        verbose_name = "Тип занятости"
        verbose_name_plural = "Типы занятости"
        ordering = ("id",)

    def __str__(self):
        return self.name


class Skill(models.Model):
    class Category(models.TextChoices):
        LANGUAGE = "LANGUAGE", "Язык программирования"
        FRAMEWORK = "FRAMEWORK", "Фреймворк / библиотека"
        DATABASE = "DATABASE", "База данных"
        DEVOPS = "DEVOPS", "DevOps / инфраструктура"
        TOOL = "TOOL", "Инструмент"

    name = models.CharField(max_length=100, unique=True, verbose_name="Название")
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.TOOL, verbose_name="Категория"
    )

    class Meta:
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"
        ordering = ("name",)

    def __str__(self):
        return self.name


class SeekerProfile(models.Model):
    class Currency(models.TextChoices):
        RUB = "RUB", "₽ (рубль)"
        USD = "USD", "$ (доллар)"
        EUR = "EUR", "€ (евро)"

    class EnglishLevel(models.TextChoices):
        A1 = "A1", "A1 — Elementary"
        A2 = "A2", "A2 — Pre-Intermediate"
        B1 = "B1", "B1 — Intermediate"
        B2 = "B2", "B2 — Upper-Intermediate"
        C1 = "C1", "C1 — Advanced"
        C2 = "C2", "C2 — Proficiency"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="seeker_profile")
    phone = models.CharField(max_length=20, blank=True, default="", verbose_name="Телефон")
    city = models.CharField(max_length=100, blank=True, default="", verbose_name="Город")
    desired_position = models.CharField(max_length=150, blank=True, default="", verbose_name="Желаемая должность")
    salary_min = models.PositiveIntegerField(blank=True, null=True, verbose_name="Зарплата от")
    salary_max = models.PositiveIntegerField(blank=True, null=True, verbose_name="Зарплата до")
    currency = models.CharField(
        max_length=3, choices=Currency.choices, blank=True, default=Currency.RUB, verbose_name="Валюта"
    )
    english_level = models.CharField(
        max_length=2, choices=EnglishLevel.choices, blank=True, default="", verbose_name="Уровень английского"
    )
    experience_years = models.PositiveIntegerField(blank=True, null=True, verbose_name="Стаж, лет")
    employment_types = models.ManyToManyField(
        EmploymentType, blank=True, related_name="seeker_profiles", verbose_name="Типы занятости"
    )
    skills = models.ManyToManyField(
        Skill, through="SeekerSkill", blank=True, related_name="seeker_profiles", verbose_name="Навыки"
    )
    resume_url = models.URLField(blank=True, null=True, verbose_name="Ссылка на резюме")
    github_url = models.URLField(blank=True, null=True, verbose_name="GitHub")
    portfolio_url = models.URLField(blank=True, null=True, verbose_name="Портфолио")
    bio = models.TextField(blank=True, null=True, verbose_name="О себе")

    PUBLIC_FIELDS = (
        "city",
        "desired_position",
        "english_level",
        "experience_years",
        "portfolio_url",
        "github_url",
        "bio",
    )

    PERSONAL_FIELDS = ("phone", "salary_min", "salary_max", "currency", "resume_url")

    class Meta:
        verbose_name = "Профиль соискателя"
        verbose_name_plural = "Профили соискателей"

    def __str__(self):
        return f"Профиль соискателя: {self.user.username}"

    @property
    def salary_range(self):
        if self.salary_min and self.salary_max:
            return f"{self.salary_min} — {self.salary_max} {self.currency}"
        if self.salary_min:
            return f"от {self.salary_min} {self.currency}"
        if self.salary_max:
            return f"до {self.salary_max} {self.currency}"
        return ""


class WorkExperience(models.Model):
    seeker = models.ForeignKey(
        SeekerProfile, on_delete=models.CASCADE, related_name="work_experiences", verbose_name="Соискатель"
    )
    company = models.CharField(max_length=255, verbose_name="Компания")
    position = models.CharField(max_length=255, verbose_name="Должность")
    start_date = models.DateField(verbose_name="Начало работы")
    end_date = models.DateField(blank=True, null=True, verbose_name="Окончание работы")
    description = models.TextField(blank=True, default="", verbose_name="Описание")
    tech_stack = models.CharField(max_length=500, blank=True, default="", verbose_name="Технологии")

    class Meta:
        verbose_name = "Место работы"
        verbose_name_plural = "Места работы"
        ordering = ("-start_date",)

    def __str__(self):
        return f"{self.position} в {self.company}"

    @property
    def is_current(self):
        return self.end_date is None


class Education(models.Model):
    class Degree(models.TextChoices):
        SECONDARY = "SECONDARY", "Среднее"
        COLLEGE = "COLLEGE", "Колледж / техникум"
        BACHELOR = "BACHELOR", "Бакалавриат"
        MASTER = "MASTER", "Магистратура"
        COURSES = "COURSES", "Курсы / самообразование"

    seeker = models.ForeignKey(
        SeekerProfile, on_delete=models.CASCADE, related_name="educations", verbose_name="Соискатель"
    )
    institution = models.CharField(max_length=255, verbose_name="Учебное заведение")
    faculty = models.CharField(max_length=255, blank=True, default="", verbose_name="Факультет / специальность")
    degree = models.CharField(
        max_length=20, choices=Degree.choices, default=Degree.BACHELOR, verbose_name="Уровень образования"
    )
    start_year = models.PositiveSmallIntegerField(verbose_name="Год начала")
    end_year = models.PositiveSmallIntegerField(blank=True, null=True, verbose_name="Год окончания")

    class Meta:
        verbose_name = "Образование"
        verbose_name_plural = "Образование"
        ordering = ("-start_year",)

    def __str__(self):
        return f"{self.get_degree_display()}: {self.institution}"


class SeekerSkill(models.Model):
    class Level(models.TextChoices):
        BASIC = "BASIC", "Начальный"
        INTERMEDIATE = "INTERMEDIATE", "Средний"
        ADVANCED = "ADVANCED", "Продвинутый"

    seeker = models.ForeignKey(
        SeekerProfile, on_delete=models.CASCADE, related_name="seeker_skills", verbose_name="Соискатель"
    )
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="seeker_skills", verbose_name="Навык")
    level = models.CharField(
        max_length=15, choices=Level.choices, default=Level.BASIC, verbose_name="Уровень владения"
    )

    class Meta:
        verbose_name = "Навык соискателя"
        verbose_name_plural = "Навыки соискателя"
        unique_together = ("seeker", "skill")
        ordering = ("skill__name",)

    def __str__(self):
        return f"{self.skill.name} ({self.get_level_display()})"


class EmployerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="employer_profile")
    company_name = models.CharField(max_length=255, blank=True, default="", verbose_name="Название компании")
    company_website = models.URLField(blank=True, null=True, verbose_name="Сайт компании")
    description = models.TextField(blank=True, null=True, verbose_name="Описание компании")

    class Meta:
        verbose_name = "Профиль работодателя"
        verbose_name_plural = "Профили работодателей"

    def __str__(self):
        return f"Профиль работодателя: {self.user.username}"


class AuthCode(models.Model):
    class Type(models.TextChoices):
        EMAIL = "EMAIL", "Email"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="auth_codes", null=True, blank=True,)
    code = models.CharField(max_length=64)
    type = models.CharField(max_length=10, choices=Type.choices, default=Type.EMAIL)
    target = models.CharField(max_length=255, verbose_name="Email")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Код аутентификации"
        verbose_name_plural = "Коды аутентификации"

    @staticmethod
    def _hash_code(raw_code: str) -> str:
        return hashlib.sha256(raw_code.encode("utf-8")).hexdigest()

    @classmethod
    def create_with_raw_code(cls, **kwargs) -> tuple["AuthCode", str]:
        raw_code = f"{secrets.randbelow(900000) + 100000}"
        instance = cls(**kwargs)
        instance.code = cls._hash_code(raw_code)
        instance.save()
        return instance, raw_code

    def verify_code(self, raw_code: str) -> bool:
        if not self.is_valid():
            return False
        input_hash = self._hash_code(raw_code)
        return hmac.compare_digest(self.code, input_hash)

    def is_valid(self) -> bool:
        return not self.is_used and timezone.now() < self.expires_at

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=10)
        if self.code and len(self.code) == 6 and self.code.isdigit():
            self.code = self._hash_code(self.code)
        super().save(*args, **kwargs)

    def __str__(self):
        username = self.user.username if self.user else "Аноним"
        return f"Код для {username} ({self.target})"


class TelegramSocialAccount(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tg_accounts")
    tg_id = models.CharField(max_length=50, unique=True, db_index=True, verbose_name="ID Telegram")
    tg_username = models.CharField(max_length=255, blank=True, null=True, verbose_name="Username Telegram")
    first_name = models.CharField(max_length=255, blank=True, null=True, verbose_name="Имя")
    last_name = models.CharField(max_length=255, blank=True, null=True, verbose_name="Фамилия")
    photo_url = models.URLField(blank=True, null=True, verbose_name="Ссылка на фото")
    auth_date = models.DateTimeField(verbose_name="Дата авторизации в Telegram", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Telegram аккаунт"
        verbose_name_plural = "Telegram аккаунты"
        unique_together = ("user", "tg_id")

    def __str__(self):
        return f"{self.tg_id} → {self.user.username}"
