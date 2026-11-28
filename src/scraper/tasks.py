import logging

from celery import shared_task

from .parsers.hh import HHParser

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def run_hh_parser_task(self, new=False):
    try:
        parser = HHParser()
        parser.run(new=new)
        return "Полный парсинг HH успешно завершен"
    except Exception as exc:
        logger.exception("Ошибка парсинга HH")
        raise self.retry(exc=exc)
