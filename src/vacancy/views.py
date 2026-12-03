from django.shortcuts import get_object_or_404, render, redirect
from django.core.paginator import Paginator
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F, Count
from django.core.cache import cache
from django.http import Http404
from .models import Vacancy, Skill, EmploymentType
from .filters import filter_vacancies
from .forms import VacancyForm


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def vacancy_list(request):
    qs = Vacancy.objects.published().with_related()
    qs = filter_vacancies(qs, request.GET)

    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get("page"))

    popular_skills = list(
        Skill.objects.annotate(vacancy_count=Count('vacancies'))
        .filter(vacancy_count__gt=0)
        .order_by('-vacancy_count')[:10]
    )

    selected_skill_ids = [
        skill_id for skill_id in request.GET.getlist("skill") if skill_id.isdigit()
    ]
    selected_skills = list(Skill.objects.filter(pk__in=selected_skill_ids))
    popular_ids = {str(skill.pk) for skill in popular_skills}
    selected_skill_chips = [
        {"id": str(skill.pk), "name": skill.name}
        for skill in selected_skills
        if str(skill.pk) not in popular_ids
    ]

    query_params = request.GET.copy()
    if 'page' in query_params:
        del query_params['page']
    base_query = query_params.urlencode()
    if base_query:
        base_query += "&"

    context = {
        "page_obj": page,
        "vacancies": page.object_list,
        "popular_skills": popular_skills,
        "skills_json": list(Skill.objects.order_by("name").values("id", "name")),
        "employment_types": EmploymentType.choices,
        "selected_employment": request.GET.getlist("employment"),
        "selected_skills": [str(skill.pk) for skill in selected_skills],
        "selected_skill_chips": selected_skill_chips,
        "total": paginator.count,
        "base_query": base_query,
    }
    return render(request, "vacancy_list.html", context)


def vacancy_detail(request, pk):
    vacancy = get_object_or_404(Vacancy.objects.with_related(), pk=pk)

    is_owner = request.user.is_authenticated and vacancy.employer_id == request.user.id
    if vacancy.status != Vacancy.Status.PUBLISHED and not is_owner and not request.user.is_staff:
        raise Http404

    if request.user.is_authenticated:
        viewer_key = f"user_{request.user.id}"

        if is_owner:
            return render(request, "vacancy_detail.html", {"vacancy": vacancy})
    else:
        viewer_key = f"ip_{get_client_ip(request)}"

    cache_key = f"viewed_{viewer_key}_vacancy_{vacancy.pk}"

    if cache.add(cache_key, True, timeout=86400):
        Vacancy.objects.filter(pk=pk).update(views_count=F("views_count") + 1)
        vacancy.refresh_from_db(fields=["views_count"])

    return render(request, "vacancy_detail.html", {"vacancy": vacancy})


def _selected_skill_ids(form):
    value = form["skills"].value()
    if not value:
        return []
    return [str(getattr(item, "pk", item)) for item in value]


@login_required
def vacancy_create(request):
    user = request.user
    if not (user.is_staff or user.role == user.Role.EMPLOYER):
        messages.error(request, "Размещать вакансии могут только работодатели.")
        return redirect("vacancies:list")

    employer_profile = getattr(user, "employer_profile", None)

    if request.method == "POST":
        form = VacancyForm(request.POST, request.FILES)
        if form.is_valid():
            vacancy = form.save(commit=False)
            vacancy.employer = user
            vacancy.save()
            form.save_m2m()
            messages.success(request, "Вакансия создана.")
            return redirect("vacancies:detail", pk=vacancy.pk)
        messages.error(request, "Проверьте поля формы.")
    else:
        initial = {"status": Vacancy.Status.PUBLISHED}
        if employer_profile:
            initial["company_name"] = employer_profile.company_name
            if employer_profile.company_website:
                initial["company_website"] = employer_profile.company_website
        form = VacancyForm(initial=initial)

    context = {
        "form": form,
        "skills_json": list(Skill.objects.order_by("name").values("id", "name")),
        "selected_skill_ids": _selected_skill_ids(form),
    }
    return render(request, "vacancy_create.html", context)
