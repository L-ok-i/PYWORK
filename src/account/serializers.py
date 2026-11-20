from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import AuthCode
from rest_framework_simplejwt.tokens import RefreshToken
from .signals import _ensure_profile

User = get_user_model()


class TelegramJWTSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=6)

    def validate(self, attrs):
        code = attrs.get('code')

        code_hash = AuthCode._hash_code(code)
        auth_code = (
            AuthCode.objects.filter(code=code_hash, is_used=False)
            .order_by("-created_at")
            .first()
        )
        if not auth_code:
            raise serializers.ValidationError("Неверный код")

        if not auth_code.is_valid():
            raise serializers.ValidationError("Код истек или уже использован")

        user = auth_code.user
        if user is None:
            raise serializers.ValidationError("Неверный код")

        auth_code.is_used = True
        auth_code.save(update_fields=["is_used"])
        _ensure_profile(user)
        refresh = RefreshToken.for_user(user)
        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user_id': user.id,
            'username': user.username,
            'role': user.role,
        }
