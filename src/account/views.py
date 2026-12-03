import hmac
import hashlib
import json
import time
import logging
import uuid
from datetime import datetime, timezone as dt_timezone

from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.contrib import messages
from django.core.mail import send_mail
from .tasks import send_login_code_email
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.conf import settings
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.forms import modelformset_factory

from account.signals import _ensure_profile
from account.models import (
    User, AuthCode, TelegramSocialAccount,
    SeekerProfile, EmployerProfile, WorkExperience, Education, SeekerSkill,
)
from account.forms import (
    UserForm, SeekerProfileForm, EmployerProfileForm,
    WorkExperienceForm, EducationForm, SeekerSkillForm,
)
from vacancy.models import Skill

from django_ratelimit.decorators import ratelimit

logger = logging.getLogger(__name__)


def _strip_empty_extra_forms(post, prefix, field_names):
    total = int(post.get(f"{prefix}-TOTAL_FORMS", "0") or 0)
    initial = int(post.get(f"{prefix}-INITIAL_FORMS", "0") or 0)
    for i in range(initial, total):
        values = [post.get(f"{prefix}-{i}-{name}", "") for name in field_names]
        delete = post.get(f"{prefix}-{i}-DELETE", "")
        if any(v.strip() for v in values) or delete == "on":
            continue
        for name in field_names:
            post.pop(f"{prefix}-{i}-{name}", None)
        post.pop(f"{prefix}-{i}-id", None)
        post.pop(f"{prefix}-{i}-DELETE", None)


def get_user_id_key(group, request):
    user_id = request.resolver_match.kwargs.get('user_id')
    return str(user_id) if user_id else request.META.get('REMOTE_ADDR')


@csrf_exempt
@require_http_methods(["GET", "POST"])
@ratelimit(key='ip', rate='15/h', method='POST', block=False)
def telegram_callback_view(request):
    if getattr(request, 'limited', False):
        messages.error(request, "Слишком много попыток. Попробуйте позже.")
        return redirect("login")

    if request.method == "POST":
        data = request.POST.dict()
    else:
        data = request.GET.dict()

    logger.info(f"Telegram callback: {data}")

    received_hash = data.pop("hash", None)

    if not received_hash:
        messages.error(request, "Нет параметра hash от Telegram")
        return redirect("login")

    bot_token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    if not bot_token:
        messages.error(request, "Telegram бот не настроен на сервере")
        return redirect("login")

    auth_date_str = data.get("auth_date")
    if auth_date_str:
        try:
            auth_timestamp = int(auth_date_str)
            current_timestamp = int(time.time())
            if abs(current_timestamp - auth_timestamp) > 86400:
                messages.error(request, "Ссылка авторизации устарела")
                return redirect("login")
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
        return redirect("login")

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

    login(request, user, backend="account.backends.CodeAuthBackend")
    messages.success(request, f"Добро пожаловать, {user.username}!")

    if request.method == "POST":
        return JsonResponse({
            "success": True,
            "redirect": reverse("profile"),
            "user_id": user.id,
            "username": user.username,
        })

    return redirect("profile")


@ratelimit(key='ip', rate='6/h', method='POST', block=False)
@ratelimit(key='ip', rate='2/m', method='POST', block=False)
def login_view(request):
    if getattr(request, 'limited', False):
        messages.error(request, "Вы отправили слишком много писем. Попробуйте позже.")
        return redirect("login")

    if request.user.is_authenticated:
        return redirect("profile")

    bot_token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    bot_id = bot_token.split(":")[0] if bot_token else ""

    context = {
        "auth_url": request.build_absolute_uri(reverse("telegram_callback")),
        "bot_username": getattr(settings, "TELEGRAM_BOT_USERNAME", ""),
        "bot_id": bot_id,
    }
    
    if request.method == "POST":
        email = request.POST.get("target", "").strip().lower()

        if not email:
            messages.error(request, "Введите email")
            return render(request, "login.html", context)

        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Введите корректный email.")
            return render(request, "login.html", context)
        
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

        try:
            if settings.DEBUG:
                send_mail(
                    subject="Код входа на PyWork",
                    message=f"Ваш код для входа: {raw_code}\nКод действителен 10 минут.",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=False,
                )
            else:
                send_login_code_email.delay(email, raw_code)
        except Exception as e:
            messages.error(request, "Сервис отправки писем временно недоступен. Попробуйте позже.")
            return redirect("login")
            
        request.session["auth_email"] = email
        messages.success(request, f"Код отправлен на email {email}")
        return redirect("verify_code")

    return render(request, "login.html", context)


@ratelimit(key='ip', rate='10/h', method='POST', block=False)
def verify_code_view(request):
    if getattr(request, 'limited', False):
        messages.error(request, "Слишком много попыток. Попробуйте позже.")
        return redirect("login")

    if request.user.is_authenticated:
        return redirect("profile")

    email = request.session.get("auth_email")
    if not email:
        messages.error(request, "Сессия истекла. Введите email заново.")
        return redirect("login")

    if request.method == "POST":
        raw_code = request.POST.get("code", "").strip()

        auth_code = AuthCode.objects.filter(
            target__iexact=email,
            type=AuthCode.Type.EMAIL,
            is_used=False,
        ).order_by("-created_at").first()

        if not auth_code or not auth_code.verify_code(raw_code):
            messages.error(request, "Неверный или истекший код")
            return render(request, "verify_code.html", {"email": email})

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

        return redirect("profile")

    return render(request, "verify_code.html", {"email": email})


WorkExperienceFormSet = modelformset_factory(
    WorkExperience,
    form=WorkExperienceForm,
    extra=1,
    can_delete=True,
)

EducationFormSet = modelformset_factory(
    Education,
    form=EducationForm,
    extra=1,
    can_delete=True,
)

def profile_view(request, username=None):
    if username is None and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())

    viewer = request.user

    if username:
        profile_user = get_object_or_404(User, username__iexact=username)
        is_own_profile = False
    else:
        profile_user = viewer
        is_own_profile = True

    edit_profile = is_own_profile and request.GET.get("edit_profile") == "1"

    seeker_profile = None
    employer_profile = None
    active_profile = None
    active_form_class = None

    if profile_user.role == User.Role.SEEKER:
        if is_own_profile:
            seeker_profile, _ = SeekerProfile.objects.get_or_create(user=profile_user)
        else:
            seeker_profile = SeekerProfile.objects.filter(user=profile_user).first()
        active_profile = seeker_profile
        active_form_class = SeekerProfileForm
    elif profile_user.role == User.Role.EMPLOYER:
        if is_own_profile:
            employer_profile, _ = EmployerProfile.objects.get_or_create(user=profile_user)
        else:
            employer_profile = EmployerProfile.objects.filter(user=profile_user).first()
        active_profile = employer_profile
        active_form_class = EmployerProfileForm
    else:
        active_profile = None
        active_form_class = None

    if request.method == "POST" and is_own_profile:
        if "remove_skill" in request.POST:
            return _handle_remove_skill(request, active_profile)
        return _handle_save_profile(request, viewer, active_profile, active_form_class, edit_profile)

    user_form = UserForm(instance=viewer) if is_own_profile else None
    active_form = (
        active_form_class(instance=active_profile)
        if (is_own_profile and active_form_class)
        else None
    )

    work_formset = None
    education_formset = None
    skill_form = None
    skills_json = None
    if is_own_profile and profile_user.role == User.Role.SEEKER and seeker_profile:
        work_formset = WorkExperienceFormSet(
            queryset=WorkExperience.objects.filter(seeker=seeker_profile),
            prefix="work",
        )
        education_formset = EducationFormSet(
            queryset=Education.objects.filter(seeker=seeker_profile),
            prefix="education",
        )
        skill_form = SeekerSkillForm()
        skills_json = list(Skill.objects.order_by("name").values("id", "name"))

    context = {
        "user": profile_user,
        "profile_user": profile_user,
        "viewer": viewer,
        "is_own_profile": is_own_profile,
        "edit_profile": edit_profile,
        "user_form": user_form,
        "seeker_profile": seeker_profile,
        "employer_profile": employer_profile,
        "active_form": active_form,
        "work_formset": work_formset,
        "education_formset": education_formset,
        "skill_form": skill_form,
        "skills_json": skills_json,
    }
    return render(request, "profile.html", context)


def _handle_save_profile(request, user, active_profile, active_form_class, edit_profile):
    user_form = UserForm(request.POST, request.FILES, instance=user)
    active_form = active_form_class(request.POST, instance=active_profile) if active_form_class else None

    post = request.POST.copy()
    work_fields = [f.name for f in WorkExperience._meta.fields if f.name not in ("id", "seeker")]
    education_fields = [f.name for f in Education._meta.fields if f.name not in ("id", "seeker")]
    _strip_empty_extra_forms(post, "work", work_fields)
    _strip_empty_extra_forms(post, "education", education_fields)

    if user.role == User.Role.SEEKER and active_profile:
        work_formset = WorkExperienceFormSet(
            post, queryset=WorkExperience.objects.filter(seeker=active_profile), prefix="work"
        )
        education_formset = EducationFormSet(
            post, queryset=Education.objects.filter(seeker=active_profile), prefix="education"
        )
    else:
        work_formset = None
        education_formset = None

    user_valid = user_form.is_valid()
    active_valid = active_form.is_valid() if active_form else True
    work_valid = work_formset.is_valid() if work_formset else True
    education_valid = education_formset.is_valid() if education_formset else True

    if user_valid and active_valid and work_valid and education_valid:
        user_form.save()
        if active_form:
            active_form.save()
        if work_formset:
            for form in work_formset:
                if not form.is_valid():
                    continue 
                if form.instance.pk:
                    if form.cleaned_data.get("DELETE"):
                        form.instance.delete()
                    else:
                        form.save()
                elif form.has_changed() and not form.cleaned_data.get("DELETE"):
                    obj = form.save(commit=False)
                    obj.seeker = active_profile
                    obj.save()
        if education_formset:
            for form in education_formset:
                if form.instance.pk:
                    if form.cleaned_data.get("DELETE"):
                        form.instance.delete()
                    else:
                        form.save()
                elif form.has_changed() and not form.cleaned_data.get("DELETE"):
                    obj = form.save(commit=False)
                    obj.seeker = active_profile
                    obj.save()
        if user.role == User.Role.SEEKER and active_profile:
            _apply_pending_skills(active_profile, request)
        messages.success(request, "Профиль обновлён")
        return redirect("profile")

    messages.error(request, "Исправьте ошибки в форме")
    skill_form = SeekerSkillForm() if user.role == User.Role.SEEKER else None
    skills_json = (
        list(Skill.objects.order_by("name").values("id", "name"))
        if skill_form
        else None
    )
    context = {
        "user": user,
        "user_form": user_form,
        "seeker_profile": active_profile if user.role == User.Role.SEEKER else None,
        "employer_profile": active_profile if user.role == User.Role.EMPLOYER else None,
        "active_form": active_form,
        "work_formset": work_formset,
        "education_formset": education_formset,
        "skill_form": skill_form,
        "skills_json": skills_json,
        "pending_skills": _pending_skills_payload(request),
        "edit_profile": True,
    }
    return render(request, "profile.html", context)


def _parse_pending_skills(request):
    raw = request.POST.get("new_skills") or "[]"
    try:
        items = json.loads(raw)
    except (TypeError, ValueError):
        return []

    if not isinstance(items, list):
        return []

    parsed = []
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            skill_id = int(item.get("id"))
        except (TypeError, ValueError):
            continue

        level = item.get("level")
        if level not in SeekerSkill.Level.values:
            level = SeekerSkill.Level.BASIC

        parsed.append((skill_id, level))
    return parsed


def _apply_pending_skills(seeker_profile, request):
    pairs = _parse_pending_skills(request)
    if not pairs:
        return 0

    skills_by_id = Skill.objects.in_bulk([skill_id for skill_id, _ in pairs])
    created = 0
    for skill_id, level in pairs:
        skill = skills_by_id.get(skill_id)
        if skill is None:
            continue
        _, was_created = SeekerSkill.objects.get_or_create(
            seeker=seeker_profile,
            skill=skill,
            defaults={"level": level},
        )
        created += int(was_created)
    return created


def _pending_skills_payload(request):
    pairs = _parse_pending_skills(request)
    if not pairs:
        return []

    skills_by_id = Skill.objects.in_bulk([skill_id for skill_id, _ in pairs])
    labels = dict(SeekerSkill.Level.choices)
    payload = []
    seen = set()

    for skill_id, level in pairs:
        if skill_id in seen:
            continue
        skill = skills_by_id.get(skill_id)
        if skill is None:
            continue

        seen.add(skill_id)
        payload.append(
            {
                "id": skill_id,
                "name": skill.name,
                "level": level,
                "levelLabel": labels.get(level, ""),
            }
        )
    return payload


def _handle_remove_skill(request, active_profile):
    skill_id = request.POST.get("remove_skill") or request.POST.get("skill_id")
    try:
        link = SeekerSkill.objects.get(
            seeker=active_profile,
            skill_id=skill_id,
        )
        link.delete()
        messages.success(request, "Навык удалён")
    except (SeekerSkill.DoesNotExist, ValueError):
        messages.error(request, "Навык не найден")
    return redirect(f"{reverse('profile')}?edit_profile=1")


@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "Вы вышли из системы")
    return redirect("login")


@login_required
@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def select_role_view(request):
    if getattr(request, 'limited', False):
        messages.error(request, "Слишком много попыток. Попробуйте позже.")
        return redirect("select_role")

    if request.user.role_selected:
        return redirect("profile")

    if request.method == "POST":
        role = request.POST.get("role", "").strip()
        if role == User.Role.ADMIN:
            return redirect("select_role")
        if role not in (User.Role.SEEKER, User.Role.EMPLOYER):
            messages.error(request, "Выберите корректную роль")
            return redirect("select_role")

        request.user.role = role
        request.user.role_selected = True
        request.user.save(update_fields=["role", "role_selected"])

        _ensure_profile(request.user)

        messages.success(request, f"Роль установлена: {request.user.get_role_display()}")
        return redirect("profile")

    return render(request, "select_role.html")


def home_view(request):
    return render(request, "home.html")