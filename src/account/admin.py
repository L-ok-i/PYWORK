from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from .models import (
    SeekerProfile,
    EmployerProfile,
    AuthCode,
    TelegramSocialAccount,
    WorkExperience,
    Education,
    Skill,
    SeekerSkill,
)

User = get_user_model()


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        (_("Аватарка"), {
            'fields': ("avatar",),
            }),
        (_("Дополнительно"), {
            "fields": ("role", "tg_id")
            }),
    )


    list_display = ("username", "email", "role_link", "is_staff")
    list_filter = ("role", "is_staff", "is_superuser")


    @admin.display(description="Роль", ordering="role")
    def role_link(self, obj):
        if not obj.role:
            return "-"

        role_name = obj.get_role_display()
        if obj.role == User.Role.SEEKER:
            try:
                profile = obj.seeker_profile
                url = reverse("admin:account_seekerprofile_change", args=[profile.id])
                return format_html('<a href="{}">{}</a>', url, role_name)
            except SeekerProfile.DoesNotExist:
                return role_name

        elif obj.role == User.Role.EMPLOYER:
            try:
                profile = obj.employer_profile
                url = reverse("admin:account_employerprofile_change", args=[profile.id])
                return format_html('<a href="{}">{}</a>', url, role_name)
            except EmployerProfile.DoesNotExist:
                return role_name

        return role_name


class WorkExperienceInline(admin.TabularInline):
    model = WorkExperience
    extra = 0
    fields = ("company", "position", "start_date", "end_date", "tech_stack", "description")


class EducationInline(admin.TabularInline):
    model = Education
    extra = 0
    fields = ("institution", "faculty", "degree", "start_year", "end_year")


class SeekerSkillInline(admin.TabularInline):
    model = SeekerSkill
    extra = 0


@admin.register(SeekerProfile)
class SeekerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "user_role", "city", "desired_position", "github_url")
    search_fields = ("user__username", "city", "desired_position")
    list_filter = ("user__role",)
    inlines = [WorkExperienceInline, EducationInline, SeekerSkillInline]
    filter_horizontal = ("employment_types",)

    @admin.display(description="Роль пользователя")
    def user_role(self, obj):
        return obj.user.get_role_display() if obj.user.role else "-"


@admin.register(EmployerProfile)
class EmployerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "user_role", "company_name")
    search_fields = ("user__username", "company_name")
    list_filter = ("user__role",)

    @admin.display(description="Роль пользователя")
    def user_role(self, obj):
        return obj.user.get_role_display() if obj.user.role else "-"


@admin.register(AuthCode)
class AuthCodeAdmin(admin.ModelAdmin):
    list_display = ("user", "type", "target", "is_used", "expires_at")
    list_filter = ("type", "is_used")
    search_fields = ("user__username", "target")


@admin.register(TelegramSocialAccount)
class TelegramSocialAccountAdmin(admin.ModelAdmin):
    list_display = ("tg_id", "tg_username", "user", "first_name", "last_name", "auth_date")
    list_filter = ("auth_date",)
    search_fields = ("tg_id", "tg_username", "user__username", "first_name", "last_name")
    readonly_fields = ("auth_date", "created_at")


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category")
    list_filter = ("category",)
    search_fields = ("name",)
