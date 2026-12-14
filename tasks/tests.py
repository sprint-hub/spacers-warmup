from django.test import TestCase
from django.urls import reverse

from .models import Task


class TaskModelTests(TestCase):
    def test_str_returns_title(self):
        task = Task.objects.create(title="Buy milk")
        self.assertEqual(str(task), "Buy milk")

    def test_new_task_is_not_completed(self):
        task = Task.objects.create(title="Buy milk")
        self.assertFalse(task.completed)

    def test_default_ordering_puts_incomplete_first(self):
        done = Task.objects.create(title="Done", completed=True)
        todo = Task.objects.create(title="Todo")
        self.assertEqual(list(Task.objects.all()), [todo, done])


class TaskViewTests(TestCase):
    def test_list_page_renders(self):
        Task.objects.create(title="Buy milk")
        response = self.client.get(reverse("tasks:task_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/task_list.html")
        self.assertContains(response, "Buy milk")

    def test_list_page_without_tasks_shows_empty_state(self):
        response = self.client.get(reverse("tasks:task_list"))
        self.assertContains(response, "Nothing here yet")

    def test_post_creates_task_and_redirects(self):
        response = self.client.post(reverse("tasks:task_list"), {"title": "Buy milk"})
        self.assertRedirects(response, reverse("tasks:task_list"))
        self.assertTrue(Task.objects.filter(title="Buy milk").exists())

    def test_post_with_blank_title_does_not_create_task(self):
        response = self.client.post(reverse("tasks:task_list"), {"title": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Task.objects.count(), 0)

    def test_toggle_task_marks_it_completed(self):
        task = Task.objects.create(title="Buy milk")
        response = self.client.post(reverse("tasks:toggle_task", args=[task.pk]))
        self.assertRedirects(response, reverse("tasks:task_list"))
        task.refresh_from_db()
        self.assertTrue(task.completed)

    def test_toggle_task_marks_it_incomplete_again(self):
        task = Task.objects.create(title="Buy milk", completed=True)
        self.client.post(reverse("tasks:toggle_task", args=[task.pk]))
        task.refresh_from_db()
        self.assertFalse(task.completed)

    def test_delete_task_removes_it(self):
        task = Task.objects.create(title="Buy milk")
        response = self.client.post(reverse("tasks:delete_task", args=[task.pk]))
        self.assertRedirects(response, reverse("tasks:task_list"))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_toggle_unknown_task_returns_404(self):
        response = self.client.post(reverse("tasks:toggle_task", args=[999]))
        self.assertEqual(response.status_code, 404)

    def test_delete_unknown_task_returns_404(self):
        response = self.client.post(reverse("tasks:delete_task", args=[999]))
        self.assertEqual(response.status_code, 404)
