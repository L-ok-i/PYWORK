from django.urls import path
from . import views

urlpatterns = [
    path("home/", views.home_view, name="home"),
    path("login/", views.login_view, name="login"),
    path("telegram/callback/", views.telegram_callback_view, name="telegram_callback"),
    path("select-role/", views.select_role_view, name="select_role"),
    path("verify-code/", views.verify_code_view, name="verify_code"),
    path("users/<str:username>/", views.profile_view, name="users"),
    path("profile/", views.profile_view, name="profile"),
    path("logout/", views.logout_view, name="logout"),
    path("vacancies/", views.vacancies_view, name="vacancies"), # red
]
