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

        try:
            auth_code = AuthCode.objects.get(code=code, is_used=False)
        except AuthCode.DoesNotExist:
            raise serializers.ValidationError("Неверный код")

        if not auth_code.is_valid():
            raise serializers.ValidationError("Код истек или уже использован")

        auth_code.is_used = True
        auth_code.save(update_fields=["is_used"])

        user = auth_code.user
        _ensure_profile(user)
        refresh = RefreshToken.for_user(user)
        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user_id': user.id,
            'username': user.username,
            'role': user.role,
        }
