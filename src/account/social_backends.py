import hmac
import hashlib
import time
from django.template.loader import render_to_string
from django.conf import settings
from social_core.backends.base import BaseAuth
from social_core.exceptions import AuthException


class TelegramAuth(BaseAuth):
    """Социальная аутентификация через Telegram Login Widget (python-social-auth)."""
    name = 'telegram'
    ID_KEY = 'id'

    def get_user_details(self, response):
        """Возвращает данные пользователя из ответа Telegram."""
        tg_id = str(response.get('id', ''))
        return {
            'username': f"tg_{tg_id}",
            'email': response.get('email', '') or '',
            'first_name': response.get('first_name', '') or '',
            'last_name': response.get('last_name', '') or '',
        }

    def auth_html(self):
        """Рендерит HTML с официальным виджетом Telegram Login."""
        return render_to_string('account/telegram_widget.html', {
            'bot_username': getattr(settings, 'TELEGRAM_BOT_USERNAME', ''),
            'complete_url': '/auth/telegram/complete/',
        })

    def auth_complete(self, *args, **kwargs):
        """Проверяет HMAC-хэш от Telegram и аутентифицирует пользователя."""
        # Social-django передаёт данные через response в kwargs
        data = kwargs.get('response', {})
        if not data:
            # Fallback: пробуем получить из self.data
            data = self.data or {}

        received_hash = data.get('hash')

        if not received_hash:
            raise AuthException(self, 'Нет параметра hash от Telegram')

        bot_token = getattr(settings, 'TELEGRAM_BOT_TOKEN', '')
        if not bot_token:
            raise AuthException(self, 'Telegram бот не настроен на сервере')

        # Проверяем auth_date (не старше 24 часов)
        auth_date_str = data.get('auth_date')
        if auth_date_str:
            try:
                auth_timestamp = int(auth_date_str)
                current_timestamp = int(time.time())
                if abs(current_timestamp - auth_timestamp) > 86400:
                    raise AuthException(self, 'Ссылка авторизации устарела')
            except (ValueError, OSError):
                pass

        # Формируем строку для проверки хэша (все параметры кроме hash, отсортированные)
        data_copy = {k: v for k, v in data.items() if k != 'hash'}
        data_check_string = "\n".join(
            f"{k}={v}" for k, v in sorted(data_copy.items())
        )

        secret_key = hashlib.sha256(bot_token.encode()).digest()
        computed_hash = hmac.new(
            secret_key, data_check_string.encode(), hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(computed_hash, received_hash):
            raise AuthException(self, 'Неверная подпись от Telegram')

        # Возвращаем данные для pipeline
        response = {
            'id': str(data.get('id')),
            'first_name': data.get('first_name', '') or '',
            'last_name': data.get('last_name', '') or '',
            'username': data.get('username', '') or '',
            'photo_url': data.get('photo_url', '') or '',
            'auth_date': data.get('auth_date', '') or '',
        }

        return self.strategy.authenticate(
            *args,
            response=response,
            backend=self,
            **kwargs
        )
