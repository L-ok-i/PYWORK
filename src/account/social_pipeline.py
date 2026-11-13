from account.models import TelegramSocialAccount
from datetime import datetime, timezone as dt_timezone
import logging

logger = logging.getLogger(__name__)


def save_tg_profile(strategy, details, response, user=None, is_new=False, *args, **kwargs):
    """Сохраняет данные Telegram-аккаунта в TelegramSocialAccount после соц. аутентификации."""
    logger.info(f"PIPELINE save_tg_profile: user={user}, is_new={is_new}, response={response}")

    if not user:
        logger.warning("PIPELINE: user is None!")
        return

    tg_id = str(response.get('id', ''))
    if not tg_id:
        logger.warning("PIPELINE: tg_id is empty!")
        return

    logger.info(f"PIPELINE: Processing tg_id={tg_id}, user={user.username} (id={user.id}), is_new={is_new}")

    # Проверяем, не привязан ли этот tg_id уже к другому пользователю
    existing_tg = TelegramSocialAccount.objects.filter(tg_id=tg_id).exclude(user=user).first()
    if existing_tg:
        logger.warning(f"PIPELINE: tg_id {tg_id} already bound to user {existing_tg.user.username}")
        return {'tg_account': existing_tg}

    # Преобразуем auth_date из timestamp в datetime
    auth_date = None
    auth_date_str = response.get('auth_date', '')
    if auth_date_str:
        try:
            auth_date = datetime.fromtimestamp(int(auth_date_str), tz=dt_timezone.utc)
        except (ValueError, OSError):
            pass

    # Обновляем tg_id в профиле пользователя, если ещё не установлен
    if not user.tg_id:
        user.tg_id = tg_id
        user.save(update_fields=['tg_id'])
        logger.info(f"PIPELINE: Set user.tg_id = {tg_id}")

    # Создаём или обновляем TelegramSocialAccount
    tg_account, created = TelegramSocialAccount.objects.update_or_create(
        tg_id=tg_id,
        defaults={
            'user': user,
            'tg_username': response.get('username', '') or '',
            'first_name': response.get('first_name', '') or '',
            'last_name': response.get('last_name', '') or '',
            'photo_url': response.get('photo_url', '') or '',
            'auth_date': auth_date,
        }
    )
    logger.info(f"PIPELINE: TelegramSocialAccount created={created}, id={tg_account.id}, user={tg_account.user.username}")

    return {'tg_account': tg_account}
