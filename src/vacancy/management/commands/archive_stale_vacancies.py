from django.core.management.base import BaseCommand
from django.conf import settings

from vacancy.models import Vacancy


class Command(BaseCommand):
    help = "Архивирует вакансии, опубликованные дольше указанного количества дней назад."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=None,
            help="Порог в днях (по умолчанию VACANCY_ARCHIVE_AFTER_DAYS).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Только показать, сколько вакансий будет заархивировано.",
        )

    def handle(self, *args, **options):
        days = options["days"]
        if days is None:
            days = getattr(settings, "VACANCY_ARCHIVE_AFTER_DAYS", 30)

        stale = Vacancy.objects.stale(days)

        if options["dry_run"]:
            count = stale.count()
            self.stdout.write(
                self.style.WARNING(
                    f"Будет заархивировано вакансий старше {days} дней: {count}"
                )
            )
            return

        archived = stale.update(status=Vacancy.Status.ARCHIVED)
        self.stdout.write(
            self.style.SUCCESS(f"Архивировано вакансий старше {days} дней: {archived}")
        )
