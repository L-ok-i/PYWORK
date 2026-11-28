from django.shortcuts import get_object_or_404, render
from django.core.paginator import Paginator
from django.db.models import F, Count
from django.core.cache import cache
from django.http import Http404
from .models import Vacancy, Skill, EmploymentType
from .filters import filter_vacancies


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

    popular_skills = (
        Skill.objects.annotate(vacancy_count=Count('vacancies'))
        .filter(vacancy_count__gt=0)
        .order_by('-vacancy_count')[:10]
    )
    
    all_skill_names = Skill.objects.values_list('name', flat=True).order_by('name')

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
        "all_skill_names": all_skill_names,
        "skills": Skill.objects.all(),
        "employment_types": EmploymentType.choices,
        "selected_employment": request.GET.getlist("employment"),
        "selected_skills": request.GET.getlist("skill"),
        "total": paginator.count,
        "base_query": base_query,
    }
    return render(request, "vacancie_list.html", context)


def vacancy_detail(request, pk):
    vacancy = get_object_or_404(Vacancy.objects.with_related(), pk=pk)

    is_owner = request.user.is_authenticated and vacancy.employer_id == request.user.id
    if vacancy.status != Vacancy.Status.PUBLISHED and not is_owner and not request.user.is_staff:
        raise Http404

    if request.user.is_authenticated:
        viewer_key = f"user_{request.user.id}"

        if is_owner:
            return render(request, "vacancie_detail.html", {"vacancy": vacancy})
    else:
        viewer_key = f"ip_{get_client_ip(request)}"

    cache_key = f"viewed_{viewer_key}_vacancy_{vacancy.pk}"

    if cache.add(cache_key, True, timeout=86400):
        Vacancy.objects.filter(pk=pk).update(views_count=F("views_count") + 1)
        vacancy.refresh_from_db(fields=["views_count"])

    return render(request, "vacancie_detail.html", {"vacancy": vacancy})