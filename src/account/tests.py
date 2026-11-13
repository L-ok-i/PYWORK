from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import AuthCode

User = get_user_model()


class AccountTestCase(TestCase):
    def test_create_user(self):
        user = User.objects.create_user(username="test", email="test@test.com", password="pass123")
        self.assertEqual(user.username, "test")
        self.assertEqual(user.role, User.Role.SEEKER)

    def test_auth_code_validity(self):
        user = User.objects.create_user(username="codeuser", email="code@test.com")
        code = AuthCode.objects.create(user=user, type=AuthCode.Type.EMAIL, target="code@test.com")
        self.assertTrue(code.is_valid())
