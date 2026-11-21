from django.urls import path
from .views import vacancy_list, vacancy_detail


app_name = "vacancies"

urlpatterns = [
    path("", vacancy_list, name="list"),
    path("<int:pk>", vacancy_detail, name="detail"),
]