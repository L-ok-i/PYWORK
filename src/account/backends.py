from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from .models import AuthCode


User = get_user_model()


class CodeAuthBackend(ModelBackend):
    def authenticate(self, request, username=None, code=None, **kwargs):
        if username is None or code is None:
            return None

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            try:
                user = User.objects.get(email=username)
            except User.DoesNotExist:
                try:
                    user = User.objects.get(tg_id=username)
                except User.DoesNotExist:
                    return None

        code_hash = AuthCode._hash_code(code)
        auth_code = AuthCode.objects.filter(user=user, code=code_hash, is_used=False).first()
        if not auth_code:
            return None

        if not auth_code.is_valid():
            return None

        auth_code.is_used = True
        auth_code.save(update_fields=["is_used"])

        return user

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
