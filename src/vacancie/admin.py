from django.contrib import admin
from .models import Vacancy, Skill


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category")
    list_filter = ("category",)
    search_fields = ("name",)


@admin.register(Vacancy)
class VacancyAdmin(admin.ModelAdmin):
    list_display = ("title", "company_name", "city", "status", "published_at", "views_count")
    list_filter = ("status", "is_remote", "city")
    search_fields = ("title", "company_name", "description")
    filter_horizontal = ("skills",)
    readonly_fields = ("views_count", "created_at", "updated_at", "published_at")
    date_hierarchy = "published_at"