from django.contrib import admin, messages
from django.urls import path
from django.http import HttpResponseRedirect
from django.urls import reverse
from .models import Vacancy, Skill
from scraper.tasks import run_hh_parser_task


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

    change_list_template = "admin/vacancy_change_list.html"
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('run-hh-parser/', self.admin_site.admin_view(self.run_parser_view), name='run_hh_parser'),
        ]
        return custom_urls + urls

    def run_parser_view(self, request):
        run_hh_parser_task.delay()
        messages.success(request, "Парсер HH успешно запущен в фоне (Celery).")
        return HttpResponseRedirect(request.META.get('HTTP_REFERER', reverse('admin:vacancie_vacancy_changelist')))
