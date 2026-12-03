from django.urls import path
from .views import vacancy_list, vacancy_detail, vacancy_create


app_name = "vacancies"

urlpatterns = [
    path("", vacancy_list, name="list"),
    path("create/", vacancy_create, name="create"),
    path("<int:pk>", vacancy_detail, name="detail"),
]