from django.db.models.signals import post_save
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from .models import User, SeekerProfile, EmployerProfile


def _ensure_profile(user):
    """Создаёт профиль пользователя только если роль выбрана."""
    if not user.role_selected:
        return

    if user.role == User.Role.SEEKER:
        # Удаляем профиль работодателя, если он есть (несоответствие роли)
        EmployerProfile.objects.filter(user=user).delete()
        SeekerProfile.objects.get_or_create(user=user)
    elif user.role == User.Role.EMPLOYER:
        # Удаляем профиль соискателя, если он есть (несоответствие роли)
        SeekerProfile.objects.filter(user=user).delete()
        EmployerProfile.objects.get_or_create(user=user)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        return  # Не создаём профиль при регистрации — роль ещё не выбрана


@receiver(user_logged_in)
def ensure_profile_on_login(sender, request, user, **kwargs):
    _ensure_profile(user)
