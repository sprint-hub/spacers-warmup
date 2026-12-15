from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

User = get_user_model()

PASSWORD = "Str0ngPassw0rd!"
EMAIL = "owner@example.com"


class SignUpTests(TestCase):
    url = reverse("accounts:signup")

    signup_payload = {
        "email": EMAIL,
        "password1": PASSWORD,
        "password2": PASSWORD,
    }

    def test_page_renders(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/signup.html")

    def test_success_creates_user_and_signs_in(self):
        response = self.client.post(self.url, self.signup_payload)
        self.assertRedirects(response, reverse("tasks:list_index"))
        user = User.objects.get(email=EMAIL)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

    def test_success_sets_access_and_refresh_tokens(self):
        response = self.client.post(self.url, self.signup_payload)
        access = response.cookies["access_token"].value
        refresh = response.cookies["refresh_token"].value
        user = User.objects.get(email=EMAIL)

        self.assertEqual(AccessToken(access)["user_id"], str(user.pk))
        self.assertEqual(RefreshToken(refresh)["user_id"], str(user.pk))
        self.assertTrue(response.cookies["access_token"]["httponly"])

    def test_stores_email_lowercased(self):
        payload = {**self.signup_payload, "email": "Owner@Example.COM"}
        self.client.post(self.url, payload)
        self.assertTrue(User.objects.filter(email=EMAIL).exists())

    def test_duplicate_email_shows_error(self):
        User.objects.create_user(email=EMAIL, password=PASSWORD)
        response = self.client.post(self.url, self.signup_payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "An account with this email already exists.")
        self.assertEqual(User.objects.count(), 1)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_duplicate_email_is_case_insensitive(self):
        User.objects.create_user(email=EMAIL, password=PASSWORD)
        payload = {**self.signup_payload, "email": "OWNER@example.com"}
        response = self.client.post(self.url, payload)
        self.assertContains(response, "An account with this email already exists.")
        self.assertEqual(User.objects.count(), 1)

    def test_mismatched_passwords_show_error(self):
        payload = {**self.signup_payload, "password2": "DifferentPassw0rd!"}
        response = self.client.post(self.url, payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The two passwords do not match.")
        self.assertEqual(User.objects.count(), 0)

    def test_weak_password_is_rejected(self):
        payload = {**self.signup_payload, "password1": "12345678", "password2": "12345678"}
        response = self.client.post(self.url, payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 0)
        self.assertContains(response, "entirely numeric")

    def test_empty_fields_show_required_errors(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 0)
        self.assertContains(response, "This field is required.", count=3)

    def test_signed_in_user_is_redirected_away(self):
        user = User.objects.create_user(email=EMAIL, password=PASSWORD)
        self.client.force_login(user)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("tasks:list_index"))


class SignInTests(TestCase):
    url = reverse("accounts:signin")

    def setUp(self):
        self.user = User.objects.create_user(email=EMAIL, password=PASSWORD)

    def test_page_renders(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/signin.html")

    def test_success_signs_in_with_email_and_password(self):
        response = self.client.post(self.url, {"username": EMAIL, "password": PASSWORD})
        self.assertRedirects(response, reverse("tasks:list_index"))
        self.assertEqual(self.client.session["_auth_user_id"], str(self.user.pk))

    def test_success_sets_access_and_refresh_tokens(self):
        response = self.client.post(self.url, {"username": EMAIL, "password": PASSWORD})
        access = AccessToken(response.cookies["access_token"].value)
        refresh = RefreshToken(response.cookies["refresh_token"].value)
        self.assertEqual(access["user_id"], str(self.user.pk))
        self.assertEqual(refresh["user_id"], str(self.user.pk))

    def test_wrong_password_shows_generic_error(self):
        response = self.client.post(self.url, {"username": EMAIL, "password": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Email or password is incorrect.")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertNotIn("access_token", response.cookies)

    def test_unknown_email_shows_generic_error(self):
        response = self.client.post(
            self.url, {"username": "nobody@example.com", "password": PASSWORD}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Email or password is incorrect.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_empty_fields_show_required_errors(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.", count=2)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_inactive_user_cannot_sign_in(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        response = self.client.post(self.url, {"username": EMAIL, "password": PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Email or password is incorrect.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_next_url_is_honoured(self):
        response = self.client.post(
            f"{self.url}?next=/",
            {"username": EMAIL, "password": PASSWORD},
        )
        self.assertRedirects(response, "/", fetch_redirect_response=False)

    def test_external_next_url_is_ignored(self):
        response = self.client.post(
            f"{self.url}?next=https://evil.example/phish",
            {"username": EMAIL, "password": PASSWORD},
        )
        self.assertRedirects(response, reverse("tasks:list_index"))

    def test_signed_in_user_is_redirected_away(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("tasks:list_index"))


class SessionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=EMAIL, password=PASSWORD)

    def sign_in(self):
        return self.client.post(
            reverse("accounts:signin"), {"username": EMAIL, "password": PASSWORD}
        )

    def test_session_persists_across_requests(self):
        self.sign_in()
        for _ in range(3):
            response = self.client.get(reverse("tasks:list_index"))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context["user"], self.user)

    def test_session_survives_a_new_browser_session(self):
        """A fresh client reusing the session cookie is still authenticated."""
        self.sign_in()
        session_id = self.client.cookies["sessionid"].value

        new_client = Client()
        new_client.cookies["sessionid"] = session_id
        response = new_client.get(reverse("tasks:list_index"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["user"], self.user)

    def test_logout_ends_the_session(self):
        self.sign_in()
        response = self.client.post(reverse("accounts:signout"))
        self.assertRedirects(response, reverse("accounts:signin"))
        self.assertNotIn("_auth_user_id", self.client.session)

        response = self.client.get(reverse("tasks:list_index"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:signin"), response.url)

    def test_logout_clears_token_cookies(self):
        self.sign_in()
        response = self.client.post(reverse("accounts:signout"))
        self.assertEqual(response.cookies["access_token"].value, "")
        self.assertEqual(response.cookies["refresh_token"].value, "")
        self.assertEqual(response.cookies["access_token"]["max-age"], 0)

    def test_logout_requires_post(self):
        self.sign_in()
        response = self.client.get(reverse("accounts:signout"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)


class PasswordToggleTests(TestCase):
    def test_signin_renders_one_password_toggle(self):
        response = self.client.get(reverse("accounts:signin"))
        self.assertContains(response, "data-password-toggle", count=1)
        self.assertContains(response, 'aria-controls="id_password"')

    def test_signup_renders_a_toggle_for_each_password_field(self):
        response = self.client.get(reverse("accounts:signup"))
        self.assertContains(response, "data-password-toggle", count=2)
        self.assertContains(response, 'aria-controls="id_password1"')
        self.assertContains(response, 'aria-controls="id_password2"')

    def test_toggles_are_buttons_so_they_do_not_submit_the_form(self):
        response = self.client.get(reverse("accounts:signup"))
        self.assertContains(
            response,
            'type="button"\n          class="toggle-password"\n          data-password-toggle',
            count=2,
        )
        self.assertContains(response, 'aria-pressed="false"', count=2)

    def test_toggle_script_is_loaded(self):
        response = self.client.get(reverse("accounts:signin"))
        self.assertContains(response, "js/password-toggle.js")
