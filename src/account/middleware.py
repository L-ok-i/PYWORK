from django.shortcuts import redirect
from django.urls import reverse


class RoleSelectionMiddleware:
    """Перенаправляет аутентифицированных пользователей на выбор роли,
    если они ещё не выбрали её."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        return response

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.user.is_authenticated:
            return None

        # Добавляем callback авторизации в исключения
        allowed_urls = [
            reverse("select_role"),
            reverse("logout"),
            reverse("telegram_callback"),  # Исключаем ТГ-коллбэк
        ]
        
        if request.path not in allowed_urls and not request.path.startswith("/admin/"):
            if not getattr(request.user, "role_selected", False):
                return redirect("select_role")

        return None



class ContentSecurityPolicyMiddleware:
    """Добавляет заголовки Content-Security-Policy для безопасности."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://telegram.org https://oauth.telegram.org; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https://telegram.org https://oauth.telegram.org; "
            "connect-src 'self' https://telegram.org https://oauth.telegram.org; "
            "frame-src https://oauth.telegram.org https://telegram.org; "
            "frame-ancestors 'self';"
        )
        response["Content-Security-Policy"] = csp
        response["X-Content-Type-Options"] = "nosniff"
        response["X-Frame-Options"] = "SAMEORIGIN"
        response["Referrer-Policy"] = "strict-origin-when-cross-origin"

        return response
