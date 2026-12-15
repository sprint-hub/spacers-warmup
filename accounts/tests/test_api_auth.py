from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from tasks.models import Task, TaskList

User = get_user_model()

PASSWORD = "Str0ngPassw0rd!"
EMAIL = "api@example.com"


class RegisterAPITests(TestCase):
    url = "/api/auth/register/"

    def payload(self, **overrides):
        return {
            "email": EMAIL,
            "password": PASSWORD,
            "password_confirm": PASSWORD,
            **overrides,
        }

    def test_register_returns_tokens(self):
        response = self.client.post(self.url, self.payload(), content_type="application/json")
        self.assertEqual(response.status_code, 201)
        body = response.json()
        user = User.objects.get(email=EMAIL)
        self.assertEqual(body["user"]["email"], EMAIL)
        self.assertEqual(AccessToken(body["access"])["user_id"], str(user.pk))
        self.assertEqual(RefreshToken(body["refresh"])["user_id"], str(user.pk))

    def test_register_hashes_password(self):
        self.client.post(self.url, self.payload())
        self.assertTrue(User.objects.get(email=EMAIL).check_password(PASSWORD))

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(email=EMAIL, password=PASSWORD)
        response = self.client.post(self.url, self.payload())
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json())

    def test_password_mismatch_is_rejected(self):
        response = self.client.post(self.url, self.payload(password_confirm="Nope123456!"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("password_confirm", response.json())

    def test_weak_password_is_rejected(self):
        response = self.client.post(
            self.url, self.payload(password="12345678", password_confirm="12345678")
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.json())

    def test_empty_payload_is_rejected(self):
        response = self.client.post(self.url, {}, content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            set(response.json()),
            {"email", "password", "password_confirm"},
        )


class LoginAPITests(TestCase):
    url = "/api/auth/login/"

    def setUp(self):
        self.user = User.objects.create_user(email=EMAIL, password=PASSWORD)

    def test_login_returns_access_and_refresh(self):
        response = self.client.post(
            self.url, {"email": EMAIL, "password": PASSWORD}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["user"]["email"], EMAIL)
        self.assertEqual(AccessToken(body["access"])["user_id"], str(self.user.pk))
        self.assertEqual(RefreshToken(body["refresh"])["user_id"], str(self.user.pk))

    def test_wrong_password_is_rejected(self):
        response = self.client.post(
            self.url, {"email": EMAIL, "password": "wrong"}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 401)

    def test_unknown_email_is_rejected(self):
        response = self.client.post(
            self.url,
            {"email": "nobody@example.com", "password": PASSWORD},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_refresh_returns_new_access_token(self):
        login = self.client.post(
            self.url, {"email": EMAIL, "password": PASSWORD}, content_type="application/json"
        ).json()

        response = self.client.post(
            "/api/auth/refresh/",
            {"refresh": login["refresh"]},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AccessToken(response.json()["access"])["user_id"], str(self.user.pk))

    def test_access_token_cannot_be_used_to_refresh(self):
        login = self.client.post(
            self.url, {"email": EMAIL, "password": PASSWORD}, content_type="application/json"
        ).json()

        response = self.client.post(
            "/api/auth/refresh/",
            {"refresh": login["access"]},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)


class TaskAPIAuthTests(TestCase):
    url = "/api/tasks/"

    def setUp(self):
        self.user = User.objects.create_user(email=EMAIL, password=PASSWORD)
        self.other = User.objects.create_user(email="other@example.com", password=PASSWORD)
        self.list = TaskList.objects.create(name="Mine", owner=self.user)
        self.other_list = TaskList.objects.create(name="Theirs", owner=self.other)

    def auth(self, user):
        token = str(RefreshToken.for_user(user).access_token)
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    def test_requires_authentication(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_rejects_garbage_token(self):
        response = self.client.get(self.url, HTTP_AUTHORIZATION="Bearer not-a-token")
        self.assertEqual(response.status_code, 401)

    def test_access_token_lists_own_tasks_only(self):
        Task.objects.create(title="Mine", task_list=self.list)
        Task.objects.create(title="Theirs", task_list=self.other_list)

        response = self.client.get(self.url, **self.auth(self.user))
        self.assertEqual(response.status_code, 200)
        self.assertEqual([task["title"] for task in response.json()], ["Mine"])

    def test_access_token_creates_task_in_own_list(self):
        response = self.client.post(
            self.url,
            {"title": "From API", "task_list": self.list.pk},
            content_type="application/json",
            **self.auth(self.user),
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Task.objects.get(title="From API").task_list, self.list)

    def test_cannot_create_task_in_another_users_list(self):
        response = self.client.post(
            self.url,
            {"title": "Sneaky", "task_list": self.other_list.pk},
            content_type="application/json",
            **self.auth(self.user),
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Task.objects.count(), 0)

    def test_cannot_read_or_modify_another_users_task(self):
        task = Task.objects.create(title="Theirs", task_list=self.other_list)
        url = f"{self.url}{task.pk}/"
        cases = [
            (self.client.get, None),
            (
                self.client.put,
                {"title": "Pwned", "task_list": self.other_list.pk},
            ),
            (self.client.patch, {"title": "Pwned"}),
            (self.client.delete, None),
        ]

        for method, payload in cases:
            with self.subTest(method=method.__name__):
                extra = (
                    {} if payload is None else {"data": payload, "content_type": "application/json"}
                )
                response = method(url, **extra, **self.auth(self.user))
                self.assertEqual(response.status_code, 404)

        task.refresh_from_db()
        self.assertEqual(task.title, "Theirs")

    def test_cannot_move_a_task_into_another_users_list(self):
        task = Task.objects.create(title="Mine", task_list=self.list)

        response = self.client.patch(
            f"{self.url}{task.pk}/",
            {"task_list": self.other_list.pk},
            content_type="application/json",
            **self.auth(self.user),
        )

        self.assertEqual(response.status_code, 400)
        task.refresh_from_db()
        self.assertEqual(task.task_list, self.list)


class ListAPIAuthTests(TestCase):
    url = "/api/lists/"

    def setUp(self):
        self.user = User.objects.create_user(email=EMAIL, password=PASSWORD)
        self.other = User.objects.create_user(email="other@example.com", password=PASSWORD)
        self.list = TaskList.objects.create(name="Mine", owner=self.user)
        TaskList.objects.create(name="Theirs", owner=self.other)

    def auth(self, user):
        token = str(RefreshToken.for_user(user).access_token)
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    def test_requires_authentication(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_lists_only_own_lists(self):
        response = self.client.get(self.url, **self.auth(self.user))
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["name"] for row in response.json()], ["Mine"])

    def test_reports_open_and_total_task_counts(self):
        Task.objects.create(title="Open", task_list=self.list)
        Task.objects.create(title="Done", task_list=self.list, completed=True)

        row = self.client.get(self.url, **self.auth(self.user)).json()[0]
        self.assertEqual(row["task_count"], 2)
        self.assertEqual(row["open_count"], 1)

    def test_creates_list_owned_by_token_user(self):
        response = self.client.post(
            self.url,
            {"name": "Work"},
            content_type="application/json",
            **self.auth(self.user),
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(TaskList.objects.get(name="Work").owner, self.user)

    def test_owner_field_cannot_be_forged(self):
        response = self.client.post(
            self.url,
            {"name": "Work", "owner": self.other.pk},
            content_type="application/json",
            **self.auth(self.user),
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(TaskList.objects.get(name="Work").owner, self.user)

    def test_renames_list(self):
        response = self.client.patch(
            f"{self.url}{self.list.pk}/",
            {"name": "Food"},
            content_type="application/json",
            **self.auth(self.user),
        )
        self.assertEqual(response.status_code, 200)
        self.list.refresh_from_db()
        self.assertEqual(self.list.name, "Food")

    def test_cannot_touch_another_users_list(self):
        other = TaskList.objects.get(name="Theirs")
        url = f"{self.url}{other.pk}/"
        cases = [
            (self.client.get, None),
            (self.client.put, {"name": "Pwned"}),
            (self.client.patch, {"name": "Pwned"}),
            (self.client.delete, None),
        ]

        for method, payload in cases:
            with self.subTest(method=method.__name__):
                extra = (
                    {} if payload is None else {"data": payload, "content_type": "application/json"}
                )
                response = method(url, **extra, **self.auth(self.user))
                self.assertEqual(response.status_code, 404)

        other.refresh_from_db()
        self.assertEqual(other.name, "Theirs")
        self.assertTrue(TaskList.objects.filter(pk=other.pk).exists())
