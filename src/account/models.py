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


class SeekerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="seeker_profile")
    resume_url = models.URLField(blank=True, null=True, verbose_name="Ссылка на резюме")
    github_url = models.URLField(blank=True, null=True, verbose_name="GitHub")
    bio = models.TextField(blank=True, null=True, verbose_name="О себе")

    class Meta:
        verbose_name = "Профиль соискателя"
        verbose_name_plural = "Профили соискателей"

    def __str__(self):
        return f"Профиль соискателя: {self.user.username}"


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
