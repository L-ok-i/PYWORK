from django.shortcuts import get_object_or_404, render
from django.core.paginator import Paginator
from django.db.models import F

from .models import Vacancy, Skill, EmploymentType
from .filters import filter_vacancies


def vacancy_list(request):
    qs = Vacancy.objects.published().with_related()
    qs = filter_vacancies(qs, request.GET)

    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page,
        "vacancies": page.object_list,
        "skills": Skill.objects.all(),
        "employment_types": EmploymentType.choices,
        "total": paginator.count,
    }
    return render(request, "vacancie_list.html", context)


def vacancy_detail(request, pk):
    vacancy = get_object_or_404(Vacancy.objects.with_related(), pk=pk)

    Vacancy.objects.filter(pk=pk).update(views_count=F("views_count") + 1)

    return render(request, "vacancie_detail.html", {"vacancy": vacancy})