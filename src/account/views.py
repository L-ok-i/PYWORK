import hmac
import hashlib
import time
import logging
import uuid
from datetime import datetime, timezone as dt_timezone

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.conf import settings
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from account.models import User, AuthCode, TelegramSocialAccount, SeekerProfile, EmployerProfile
from account.forms import UserForm, SeekerProfileForm, EmployerProfileForm

from django_ratelimit.decorators import ratelimit

logger = logging.getLogger(__name__)


def home_view(request):
    return render(request, "base.html")

def vacancies_view(request): # red
    return render(request, "base.html")


def get_user_id_key(group, request):
    user_id = request.resolver_match.kwargs.get('user_id')
    return str(user_id) if user_id else request.META.get('REMOTE_ADDR')


@csrf_exempt
@require_http_methods(["GET", "POST"])
@ratelimit(key='ip', rate='15/h', method='POST', block=False)
def telegram_callback_view(request):
    if getattr(request, 'limited', False):
        messages.error(request, "Слишком много попыток. Попробуйте позже.")
        return redirect("account:login")

    if request.method == "POST":
        data = request.POST.dict()
    else:
        data = request.GET.dict()

    logger.info(f"Telegram callback: {data}")

    received_hash = data.pop("hash", None)

    if not received_hash:
        messages.error(request, "Нет параметра hash от Telegram")
        return redirect("account:login")

    bot_token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    if not bot_token:
        messages.error(request, "Telegram бот не настроен на сервере")
        return redirect("account:login")

    auth_date_str = data.get("auth_date")
    if auth_date_str:
        try:
            auth_timestamp = int(auth_date_str)
            current_timestamp = int(time.time())
            if abs(current_timestamp - auth_timestamp) > 86400:
                messages.error(request, "Ссылка авторизации устарела")
                return redirect("account:login")
        except (ValueError, OSError):
            pass

    data_check_string = "\n".join(
        f"{k}={v}" for k, v in sorted(data.items())
    )
    secret_key = hashlib.sha256(bot_token.encode()).digest()
    computed_hash = hmac.new(
        secret_key, data_check_string.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(computed_hash, received_hash):
        messages.error(request, "Неверная подпись от Telegram")
        return redirect("account:login")

    tg_id = str(data.get("id"))
    tg_username = data.get("username", "") or ""
    first_name = data.get("first_name", "") or ""
    last_name = data.get("last_name", "") or ""
    photo_url = data.get("photo_url", "") or ""

    auth_date = None
    if auth_date_str:
        try:
            auth_date = datetime.fromtimestamp(int(auth_date_str), tz=dt_timezone.utc)
        except (ValueError, OSError):
            pass

    tg_account = TelegramSocialAccount.objects.filter(tg_id=tg_id).first()

    if tg_account:
        user = tg_account.user
        updated = False
        if tg_account.tg_username != tg_username:
            tg_account.tg_username = tg_username
            updated = True
        if tg_account.first_name != first_name:
            tg_account.first_name = first_name
            updated = True
        if tg_account.last_name != last_name:
            tg_account.last_name = last_name
            updated = True
        if tg_account.photo_url != photo_url:
            tg_account.photo_url = photo_url
            updated = True
        if auth_date and tg_account.auth_date != auth_date:
            tg_account.auth_date = auth_date
            updated = True
        if updated:
            tg_account.save()
    else:
        user = User.objects.filter(tg_id=tg_id).first()
        if not user:
            username = f"tg_{tg_id}"
            if User.objects.filter(username=username).exists():
                username = f"tg_{tg_id}_{tg_username or 'user'}"
            user = User.objects.create_user(
                username=username,
                tg_id=tg_id,
                role=User.Role.SEEKER,
            )
        TelegramSocialAccount.objects.create(
            user=user,
            tg_id=tg_id,
            tg_username=tg_username,
            first_name=first_name,
            last_name=last_name,
            photo_url=photo_url,
            auth_date=auth_date,
        )

    if user.tg_id != tg_id:
        user.tg_id = tg_id
        user.save(update_fields=["tg_id"])

    login(request, user, backend="account.social_backends.TelegramAuth")
    messages.success(request, f"Добро пожаловать, {user.username}!")

    if request.method == "POST":
        return JsonResponse({
            "success": True,
            "redirect": reverse("account:profile"),
            "user_id": user.id,
            "username": user.username,
        })

    return redirect("account:profile")


@ratelimit(key='ip', rate='5/h', method='POST', block=False)
def login_view(request):
    if getattr(request, 'limited', False):
        messages.error(request, "Вы отправили слишком много писем. Попробуйте позже.")
        return redirect("account:login")

    if request.user.is_authenticated:
        return redirect("account:profile")

    context = {
        "auth_url": request.build_absolute_uri(reverse("account:telegram_callback")),
        "bot_username": getattr(settings, "TELEGRAM_BOT_USERNAME", ""),
    }
    
    if request.method == "POST":
        email = request.POST.get("target", "").strip().lower()

        if not email:
            messages.error(request, "Введите email")
            return render(request, "account/login.html", context)

        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Введите корректный email.")
            return render(request, "account/login.html", context)
        
        user = User.objects.filter(email__iexact=email).first()

        AuthCode.objects.filter(
            target__iexact=email,
            type=AuthCode.Type.EMAIL,
            is_used=False
        ).delete()

        if user is not None:
            AuthCode.objects.filter(
                user=user, 
                type=AuthCode.Type.EMAIL, 
                is_used=False
            ).delete()

        auth_code, raw_code = AuthCode.create_with_raw_code(
            user=user,
            type=AuthCode.Type.EMAIL,
            target=email,
        )

        send_mail(
            subject="Код входа на PyWork",
            message=f"Ваш код для входа: {raw_code}\nКод действителен 10 минут.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
        request.session["auth_email"] = email
        messages.success(request, f"Код отправлен на email {email}")
        return redirect("account:verify_code")

    return render(request, "account/login.html", context)


@ratelimit(key='ip', rate='10/h', method='POST', block=False)
def verify_code_view(request):
    if getattr(request, 'limited', False):
        messages.error(request, "Слишком много попыток. Попробуйте позже.")
        return redirect("account:login")

    if request.user.is_authenticated:
        return redirect("account:profile")

    email = request.session.get("auth_email")
    if not email:
        messages.error(request, "Сессия истекла. Введите email заново.")
        return redirect("account:login")

    if request.method == "POST":
        raw_code = request.POST.get("code", "").strip()

        auth_code = AuthCode.objects.filter(
            target__iexact=email,
            type=AuthCode.Type.EMAIL,
            is_used=False,
        ).order_by("-created_at").first()

        if not auth_code or not auth_code.verify_code(raw_code):
            messages.error(request, "Неверный или истекший код")
            return render(request, "account/verify_code.html", {"email": email})

        user = auth_code.user or User.objects.filter(email__iexact=email).first()
        is_new_user = False

        if user is None:
            base_username = email.split("@")[0]
            username = base_username
            while User.objects.filter(username__iexact=username).exists():
                username = f"{base_username}_{uuid.uuid4().hex[:6]}"

            user = User.objects.create_user(username=username, email=email)
            is_new_user = True

        auth_code.user = user
        auth_code.is_used = True
        auth_code.save(update_fields=["user", "is_used"])

        request.session.pop("auth_email", None)
        login(request, user, backend="account.backends.CodeAuthBackend")

        if is_new_user:
            messages.success(request, f"Регистрация завершена! Добро пожаловать, {user.username}!")
        else:
            messages.success(request, f"Добро пожаловать, {user.username}!")

        return redirect("account:profile")

    return render(request, "account/verify_code.html", {"email": email})


@login_required
def profile_view(request):
    user = request.user

    seeker_profile, _ = SeekerProfile.objects.get_or_create(user=user)
    employer_profile, _ = EmployerProfile.objects.get_or_create(user=user)

    edit_profile = request.GET.get("edit_profile") == "1"

    if user.role == User.Role.SEEKER:
        active_profile = seeker_profile
        active_form_class = SeekerProfileForm
    elif user.role == User.Role.EMPLOYER:
        active_profile = employer_profile
        active_form_class = EmployerProfileForm
    else:
        active_profile = None
        active_form_class = None

    if request.method == "POST":
        user_form = UserForm(request.POST, request.FILES, instance=user)
        active_form = active_form_class(request.POST, instance=active_profile) if active_form_class else None

        if "save_profile" in request.POST:
            user_valid = user_form.is_valid()
            active_valid = active_form.is_valid() if active_form else True

            if user_valid and active_valid:
                user_form.save()
                if active_form:
                    active_form.save()
                messages.success(request, "Профиль обновлён")
                return redirect("account:profile")
            else:
                messages.error(request, "Исправьте ошибки в форме")
    else:
        user_form = UserForm(instance=user)
        active_form = active_form_class(instance=active_profile) if active_form_class else None

    context = {
        "user": user,
        "user_form": user_form,
        "seeker_profile": seeker_profile,
        "employer_profile": employer_profile,
        "active_form": active_form,
        "edit_profile": edit_profile,
    }
    return render(request, "account/profile.html", context)


@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "Вы вышли из системы")
    return redirect("account:login")


@login_required
@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def select_role_view(request):
    if getattr(request, 'limited', False):
        messages.error(request, "Слишком много попыток. Попробуйте позже.")
        return redirect("account:select_role")

    if request.user.role_selected:
        return redirect("account:profile")

    if request.method == "POST":
        role = request.POST.get("role", "").strip()
        if role == User.Role.ADMIN:
            return redirect("account:select_role")
        if role not in (User.Role.SEEKER, User.Role.EMPLOYER):
            messages.error(request, "Выберите корректную роль")
            return redirect("account:select_role")

        request.user.role = role
        request.user.role_selected = True
        request.user.save(update_fields=["role", "role_selected"])

        from account.signals import _ensure_profile
        _ensure_profile(request.user)

        messages.success(request, f"Роль установлена: {request.user.get_role_display()}")
        return redirect("account:profile")

    return render(request, "account/select_role.html")
