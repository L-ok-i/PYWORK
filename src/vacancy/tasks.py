import logging
from celery import shared_task
from django.conf import settings
from .models import Vacancy

logger = logging.getLogger(__name__)


@shared_task
def archive_stale_vacancies_task(days=None):
    if days is None:
        days = getattr(settings, "VACANCY_ARCHIVE_AFTER_DAYS", 30)

    archived = Vacancy.objects.stale(days).update(status=Vacancy.Status.ARCHIVED)
    logger.info("Архивировано вакансий старше %s дней: %s", days, archived)
    return f"Архивировано вакансий: {archived}"
