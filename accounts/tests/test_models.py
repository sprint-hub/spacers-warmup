from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

User = get_user_model()


class UserModelTests(TestCase):
    def test_create_user_normalises_email(self):
        user = User.objects.create_user(email="Owner@Example.COM", password="secret")
        self.assertEqual(user.email, "owner@example.com")

    def test_password_is_hashed(self):
        user = User.objects.create_user(email="owner@example.com", password="secret")
        self.assertNotEqual(user.password, "secret")
        self.assertTrue(user.check_password("secret"))

    def test_email_is_unique(self):
        User.objects.create_user(email="owner@example.com", password="secret")
        with self.assertRaises(IntegrityError):
            User.objects.create_user(email="owner@example.com", password="secret")

    def test_email_is_required(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="secret")

    def test_str_is_email(self):
        user = User.objects.create_user(email="owner@example.com", password="secret")
        self.assertEqual(str(user), "owner@example.com")

    def test_create_superuser_sets_flags(self):
        user = User.objects.create_superuser(email="admin@example.com", password="secret")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_create_superuser_rejects_bad_flags(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="admin@example.com", password="secret", is_staff=False
            )
