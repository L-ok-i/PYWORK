from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
import logging


logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def send_login_code_email(self, email, raw_code):
    try:
        send_mail(
            subject="Код входа на PyWork",
            message=f"Ваш код для входа: {raw_code}\nКод действителен 10 минут.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
        logger.info(f"Код для {email} успешно отправлен.")
        return f"Отправлено на {email}"
        
    except Exception as exc:
        logger.error(f"Ошибка отправки письма на {email}: {exc}")
        raise self.retry(exc=exc, countdown=60)