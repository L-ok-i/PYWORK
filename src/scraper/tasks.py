from celery import shared_task
from .parsers.hh import HHParser


@shared_task
def run_hh_parser_task(new=False):
    try:
        parser = HHParser()
        parser.run(new=new)
        return "Полный парсинг HH успешно завершен"
    except Exception as e:
        return f"Ошибка: {e}"
