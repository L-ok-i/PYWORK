from django.db.models import Q


def filter_vacancies(qs, params):
    q = (params.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(company_name__icontains=q)
            | Q(skills__name__icontains=q)
        ).distinct()

    skill_name = params.get("skill_name", "").strip()
    if skill_name:
        qs = qs.filter(skills__name__icontains=skill_name).distinct()

    skill_ids = params.getlist("skill")
    if skill_ids:
        qs = qs.filter(skills__id__in=skill_ids).distinct()

    et_codes = params.getlist("employment")
    if et_codes:
        q = Q()
        for code in et_codes:
            q |= Q(employment_types__icontains=code)
        qs = qs.filter(q)
        
    city = (params.get("city") or "").strip()
    if city:
        qs = qs.filter(city__iexact=city)

    if params.get("remote") == "1":
        qs = qs.filter(is_remote=True)

    salary_min = params.get("salary_min")
    if salary_min and salary_min.isdigit():
        qs = qs.filter(
            Q(salary_max__gte=int(salary_min))
            | Q(salary_max__isnull=True, salary_min__gte=int(salary_min))
        )

    exp = params.get("experience")
    if exp and exp.isdigit():
        qs = qs.filter(
            Q(experience_years_min__lte=int(exp))
            | Q(experience_years_min__isnull=True)
        )

    sort = params.get("sort", "new")
    if sort == "salary":
        qs = qs.order_by("-salary_max", "-salary_min")
    elif sort == "old":
        qs = qs.order_by("published_at")
    else:
        qs = qs.order_by("-published_at")

    return qs