from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Task

User = get_user_model()


class TaskViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="owner@example.com", password="Str0ngPassw0rd!")
        self.other = User.objects.create_user(email="other@example.com", password="Str0ngPassw0rd!")
        self.client.force_login(self.user)

    def test_list_page_renders(self):
        Task.objects.create(title="Buy milk", owner=self.user)
        response = self.client.get(reverse("tasks:task_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/task_list.html")
        self.assertContains(response, "Buy milk")

    def test_list_page_without_tasks_shows_empty_state(self):
        response = self.client.get(reverse("tasks:task_list"))
        self.assertContains(response, "Nothing here yet")

    def test_list_only_shows_own_tasks(self):
        Task.objects.create(title="Mine", owner=self.user)
        Task.objects.create(title="Theirs", owner=self.other)
        response = self.client.get(reverse("tasks:task_list"))
        self.assertContains(response, "Mine")
        self.assertNotContains(response, "Theirs")

    def test_post_creates_task_owned_by_current_user(self):
        response = self.client.post(reverse("tasks:task_list"), {"title": "Buy milk"})
        self.assertRedirects(response, reverse("tasks:task_list"))
        task = Task.objects.get(title="Buy milk")
        self.assertEqual(task.owner, self.user)

    def test_post_with_blank_title_does_not_create_task(self):
        response = self.client.post(reverse("tasks:task_list"), {"title": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Task.objects.count(), 0)

    def test_toggle_task_marks_it_completed(self):
        task = Task.objects.create(title="Buy milk", owner=self.user)
        response = self.client.post(reverse("tasks:toggle_task", args=[task.pk]))
        self.assertRedirects(response, reverse("tasks:task_list"))
        task.refresh_from_db()
        self.assertTrue(task.completed)

    def test_toggle_task_marks_it_incomplete_again(self):
        task = Task.objects.create(title="Buy milk", completed=True, owner=self.user)
        self.client.post(reverse("tasks:toggle_task", args=[task.pk]))
        task.refresh_from_db()
        self.assertFalse(task.completed)

    def test_delete_task_removes_it(self):
        task = Task.objects.create(title="Buy milk", owner=self.user)
        response = self.client.post(reverse("tasks:delete_task", args=[task.pk]))
        self.assertRedirects(response, reverse("tasks:task_list"))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_cannot_toggle_someone_elses_task(self):
        task = Task.objects.create(title="Theirs", owner=self.other)
        response = self.client.post(reverse("tasks:toggle_task", args=[task.pk]))
        self.assertEqual(response.status_code, 404)
        task.refresh_from_db()
        self.assertFalse(task.completed)

    def test_cannot_delete_someone_elses_task(self):
        task = Task.objects.create(title="Theirs", owner=self.other)
        response = self.client.post(reverse("tasks:delete_task", args=[task.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())

    def test_toggle_unknown_task_returns_404(self):
        response = self.client.post(reverse("tasks:toggle_task", args=[999]))
        self.assertEqual(response.status_code, 404)


class AnonymousAccessTests(TestCase):
    def test_list_page_redirects_to_login(self):
        response = self.client.get(reverse("tasks:task_list"))
        self.assertRedirects(
            response,
            f"{reverse('accounts:signin')}?next=/",
            fetch_redirect_response=False,
        )

    def test_task_data_is_not_visible_when_signed_out(self):
        user = User.objects.create_user(email="owner@example.com", password="x")
        Task.objects.create(title="Secret task", owner=user)
        response = self.client.get(reverse("tasks:task_list"))
        self.assertNotContains(response, "Secret task", status_code=302)

    def test_toggle_and_delete_require_login(self):
        user = User.objects.create_user(email="owner@example.com", password="x")
        task = Task.objects.create(title="Mine", owner=user)
        for name in ("tasks:toggle_task", "tasks:delete_task"):
            with self.subTest(view=name):
                response = self.client.post(reverse(name, args=[task.pk]))
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("accounts:signin"), response.url)
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())
