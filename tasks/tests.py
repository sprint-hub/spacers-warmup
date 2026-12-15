from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from datetime import timedelta

from django.utils import timezone
from .models import Task, TaskList

User = get_user_model()


class ListTestBase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="owner@example.com", password="Str0ngPassw0rd!")
        self.other = User.objects.create_user(email="other@example.com", password="Str0ngPassw0rd!")
        self.client.force_login(self.user)
        self.list = TaskList.objects.create(name="Groceries", owner=self.user)
        self.other_list = TaskList.objects.create(name="Theirs", owner=self.other)


class ListIndexTests(ListTestBase):
    url = reverse("tasks:list_index")

    def test_shows_only_own_lists(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/list_index.html")
        self.assertContains(response, "Groceries")
        self.assertNotContains(response, "Theirs")

    def test_shows_open_item_count_per_list(self):
        Task.objects.create(title="Milk", task_list=self.list)
        Task.objects.create(title="Bread", task_list=self.list)
        Task.objects.create(title="Eggs", task_list=self.list, completed=True)

        response = self.client.get(self.url)
        self.assertContains(response, "2 open")

    def test_list_with_no_open_items_shows_zero(self):
        Task.objects.create(title="Milk", task_list=self.list, completed=True)

        response = self.client.get(self.url)
        self.assertContains(response, "0 open")

    def test_empty_state(self):
        TaskList.objects.filter(owner=self.user).delete()
        response = self.client.get(self.url)
        self.assertContains(response, "No lists yet")

    def test_create_list(self):
        response = self.client.post(self.url, {"name": "Work"})
        created = TaskList.objects.get(name="Work")
        self.assertRedirects(response, reverse("tasks:list_detail", args=[created.pk]))
        self.assertEqual(created.owner, self.user)

    def test_create_list_with_blank_name_is_rejected(self):
        response = self.client.post(self.url, {"name": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.")
        self.assertEqual(TaskList.objects.filter(owner=self.user).count(), 1)


class ListDetailTests(ListTestBase):
    def test_shows_own_list_and_its_tasks(self):
        Task.objects.create(title="Milk", task_list=self.list)
        response = self.client.get(reverse("tasks:list_detail", args=[self.list.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/list_detail.html")
        self.assertContains(response, "Groceries")
        self.assertContains(response, "Milk")

    def test_does_not_show_tasks_from_another_list(self):
        other_personal = TaskList.objects.create(name="Weekend", owner=self.user)
        Task.objects.create(title="Milk", task_list=self.list)
        Task.objects.create(title="Hike", task_list=other_personal)

        response = self.client.get(reverse("tasks:list_detail", args=[self.list.pk]))
        self.assertContains(response, "Milk")
        self.assertNotContains(response, "Hike")

    def test_cannot_open_another_users_list(self):
        response = self.client.get(reverse("tasks:list_detail", args=[self.other_list.pk]))
        self.assertEqual(response.status_code, 404)

    def test_create_task_inside_the_list(self):
        response = self.client.post(
            reverse("tasks:list_detail", args=[self.list.pk]), {"title": "Milk"}
        )
        self.assertRedirects(response, reverse("tasks:list_detail", args=[self.list.pk]))
        task = Task.objects.get(title="Milk")
        self.assertEqual(task.task_list, self.list)

    def test_blank_task_title_is_rejected(self):
        self.client.post(reverse("tasks:list_detail", args=[self.list.pk]), {"title": ""})
        self.assertEqual(Task.objects.count(), 0)

    def test_cannot_add_task_to_another_users_list(self):
        response = self.client.post(
            reverse("tasks:list_detail", args=[self.other_list.pk]),
            {"title": "Sneaky"},
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(Task.objects.count(), 0)

    def test_shows_open_item_count(self):
        Task.objects.create(title="Milk", task_list=self.list)
        Task.objects.create(title="Bread", task_list=self.list, completed=True)

        response = self.client.get(reverse("tasks:list_detail", args=[self.list.pk]))
        self.assertContains(response, "1 open item")

    def test_every_task_row_links_to_edit(self):
        task = Task.objects.create(title="Milk", task_list=self.list)

        response = self.client.get(reverse("tasks:list_detail", args=[self.list.pk]))
        self.assertContains(response, reverse("tasks:edit_task", args=[task.pk]))


class ListRenameTests(ListTestBase):
    def test_form_is_prefilled(self):
        response = self.client.get(reverse("tasks:list_rename", args=[self.list.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="Groceries"')

    def test_rename_updates_the_list(self):
        response = self.client.post(
            reverse("tasks:list_rename", args=[self.list.pk]), {"name": "Food"}
        )
        self.assertRedirects(response, reverse("tasks:list_detail", args=[self.list.pk]))
        self.list.refresh_from_db()
        self.assertEqual(self.list.name, "Food")

    def test_blank_name_is_rejected(self):
        response = self.client.post(reverse("tasks:list_rename", args=[self.list.pk]), {"name": ""})
        self.assertEqual(response.status_code, 200)
        self.list.refresh_from_db()
        self.assertEqual(self.list.name, "Groceries")

    def test_cannot_rename_another_users_list(self):
        response = self.client.post(
            reverse("tasks:list_rename", args=[self.other_list.pk]), {"name": "Pwned"}
        )
        self.assertEqual(response.status_code, 404)
        self.other_list.refresh_from_db()
        self.assertEqual(self.other_list.name, "Theirs")


class ListDeleteTests(ListTestBase):
    def delete_url(self, task_list):
        return reverse("tasks:list_delete", args=[task_list.pk])

    def test_get_shows_confirmation_without_deleting(self):
        Task.objects.create(title="Milk", task_list=self.list)
        response = self.client.get(self.delete_url(self.list))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/list_delete.html")
        self.assertContains(response, "Delete “Groceries”?")
        self.assertContains(response, "1 task")
        self.assertTrue(TaskList.objects.filter(pk=self.list.pk).exists())

    def test_post_deletes_list_and_its_tasks(self):
        Task.objects.create(title="Milk", task_list=self.list)
        response = self.client.post(self.delete_url(self.list))
        self.assertRedirects(response, reverse("tasks:list_index"))
        self.assertFalse(TaskList.objects.filter(pk=self.list.pk).exists())
        self.assertEqual(Task.objects.count(), 0)

    def test_cannot_delete_another_users_list(self):
        response = self.client.post(self.delete_url(self.other_list))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(TaskList.objects.filter(pk=self.other_list.pk).exists())

    def test_confirmation_page_links_back_to_the_list(self):
        response = self.client.get(self.delete_url(self.list))
        self.assertContains(
            response,
            reverse("tasks:list_detail", args=[self.list.pk]),
        )


class TaskActionTests(ListTestBase):
    def test_toggle_task(self):
        task = Task.objects.create(title="Milk", task_list=self.list)
        response = self.client.post(reverse("tasks:toggle_task", args=[task.pk]))
        self.assertRedirects(response, reverse("tasks:list_detail", args=[self.list.pk]))
        task.refresh_from_db()
        self.assertTrue(task.completed)

    def test_toggle_task_back_to_open(self):
        task = Task.objects.create(title="Milk", task_list=self.list, completed=True)
        self.client.post(reverse("tasks:toggle_task", args=[task.pk]))
        task.refresh_from_db()
        self.assertFalse(task.completed)

    def test_done_items_are_visually_marked(self):
        Task.objects.create(title="Open item", task_list=self.list)
        Task.objects.create(title="Done item", task_list=self.list, completed=True)

        response = self.client.get(reverse("tasks:list_detail", args=[self.list.pk]))
        self.assertContains(response, '<li class="done">')
        self.assertEqual(response.content.count(b'<li class="done">'), 1)

    def test_delete_task(self):
        task = Task.objects.create(title="Milk", task_list=self.list)
        response = self.client.post(reverse("tasks:delete_task", args=[task.pk]))
        self.assertRedirects(response, reverse("tasks:list_detail", args=[self.list.pk]))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_cannot_toggle_someone_elses_task(self):
        task = Task.objects.create(title="Theirs", task_list=self.other_list)
        response = self.client.post(reverse("tasks:toggle_task", args=[task.pk]))
        self.assertEqual(response.status_code, 404)
        task.refresh_from_db()
        self.assertFalse(task.completed)

    def test_cannot_delete_someone_elses_task(self):
        task = Task.objects.create(title="Theirs", task_list=self.other_list)
        response = self.client.post(reverse("tasks:delete_task", args=[task.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())


class TaskEditTests(ListTestBase):
    def edit_url(self, task):
        return reverse("tasks:edit_task", args=[task.pk])

    def test_form_is_prefilled(self):
        task = Task.objects.create(title="Milk", task_list=self.list)
        response = self.client.get(self.edit_url(task))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/task_edit.html")
        self.assertContains(response, 'value="Milk"')

    def test_edit_updates_only_the_text(self):
        task = Task.objects.create(title="Milk", task_list=self.list)
        response = self.client.post(self.edit_url(task), {"title": "Oat milk"})
        self.assertRedirects(response, reverse("tasks:list_detail", args=[self.list.pk]))
        task.refresh_from_db()
        self.assertEqual(task.title, "Oat milk")
        self.assertEqual(task.task_list, self.list)
        self.assertFalse(task.completed)

    def test_blank_title_is_rejected(self):
        task = Task.objects.create(title="Milk", task_list=self.list)
        response = self.client.post(self.edit_url(task), {"title": ""})
        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.title, "Milk")

    def test_cannot_edit_another_users_task(self):
        task = Task.objects.create(title="Theirs", task_list=self.other_list)

        get_response = self.client.get(self.edit_url(task))
        post_response = self.client.post(self.edit_url(task), {"title": "Pwned"})

        self.assertEqual(get_response.status_code, 404)
        self.assertEqual(post_response.status_code, 404)
        task.refresh_from_db()
        self.assertEqual(task.title, "Theirs")


class DataIsolationTests(ListTestBase):
    def setUp(self):
        super().setUp()
        self.task = Task.objects.create(title="Theirs", task_list=self.other_list)

    def test_every_web_route_rejects_another_users_list(self):
        list_url = reverse("tasks:list_detail", args=[self.other_list.pk])
        rename_url = reverse("tasks:list_rename", args=[self.other_list.pk])
        delete_url = reverse("tasks:list_delete", args=[self.other_list.pk])
        cases = [
            ("get", list_url, None),
            ("post", list_url, {"title": "Sneaky"}),
            ("get", rename_url, None),
            ("post", rename_url, {"name": "Pwned"}),
            ("get", delete_url, None),
            ("post", delete_url, None),
        ]

        for method, url, data in cases:
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url, data or {})
                self.assertEqual(response.status_code, 404)

        self.other_list.refresh_from_db()
        self.assertEqual(self.other_list.name, "Theirs")
        self.assertEqual(self.other_list.tasks.count(), 1)

    def test_every_web_route_rejects_another_users_task(self):
        task_url = reverse("tasks:edit_task", args=[self.task.pk])
        toggle_url = reverse("tasks:toggle_task", args=[self.task.pk])
        delete_url = reverse("tasks:delete_task", args=[self.task.pk])
        cases = [
            ("get", task_url, None),
            ("post", task_url, {"title": "Pwned"}),
            ("post", toggle_url, None),
            ("post", delete_url, None),
        ]

        for method, url, data in cases:
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url, data or {})
                self.assertEqual(response.status_code, 404)

        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "Theirs")
        self.assertFalse(self.task.completed)


class CrossDevicePersistenceTests(TestCase):
    email = "device@example.com"
    password = "Str0ngPassw0rd!"

    def setUp(self):
        self.user = User.objects.create_user(email=self.email, password=self.password)

    def test_same_lists_and_items_appear_in_a_new_browser(self):
        first = Client()
        self.assertTrue(first.login(email=self.email, password=self.password))
        first.post(reverse("tasks:list_index"), {"name": "Groceries"})
        task_list = TaskList.objects.get(owner=self.user, name="Groceries")
        first.post(reverse("tasks:list_detail", args=[task_list.pk]), {"title": "Milk"})

        # A brand-new client has no cookies from the first browser.
        second = Client()
        self.assertTrue(second.login(email=self.email, password=self.password))

        index = second.get(reverse("tasks:list_index"))
        self.assertContains(index, "Groceries")
        self.assertContains(index, "1 open")
        detail = second.get(reverse("tasks:list_detail", args=[task_list.pk]))
        self.assertContains(detail, "Milk")

    def test_lists_and_items_live_in_the_database_not_the_session(self):
        self.client.force_login(self.user)
        self.client.post(reverse("tasks:list_index"), {"name": "Groceries"})
        task_list = TaskList.objects.get(owner=self.user)
        self.client.post(reverse("tasks:list_detail", args=[task_list.pk]), {"title": "Milk"})

        self.assertEqual(TaskList.objects.filter(owner=self.user, name="Groceries").count(), 1)
        self.assertEqual(Task.objects.filter(task_list__owner=self.user, title="Milk").count(), 1)

        session_blob = str(dict(self.client.session))
        self.assertNotIn("Groceries", session_blob)
        self.assertNotIn("Milk", session_blob)


class AnonymousAccessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="owner@example.com", password="x")
        self.list = TaskList.objects.create(name="Private", owner=self.user)
        self.task = Task.objects.create(title="Secret task", task_list=self.list)

    def test_all_list_and_task_routes_redirect_to_signin(self):
        urls = [
            ("get", reverse("tasks:list_index")),
            ("get", reverse("tasks:list_detail", args=[self.list.pk])),
            ("get", reverse("tasks:list_rename", args=[self.list.pk])),
            ("get", reverse("tasks:list_delete", args=[self.list.pk])),
            ("get", reverse("tasks:edit_task", args=[self.task.pk])),
            ("post", reverse("tasks:toggle_task", args=[self.task.pk])),
            ("post", reverse("tasks:delete_task", args=[self.task.pk])),
        ]
        for method, url in urls:
            with self.subTest(url=url):
                response = getattr(self.client, method)(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("accounts:signin"), response.url)

    def test_data_is_not_visible_when_signed_out(self):
        response = self.client.get(reverse("tasks:list_detail", args=[self.list.pk]))
        self.assertNotContains(response, "Secret task", status_code=302)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

class DueDateModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="due@example.com", password="Str0ngPassw0rd!")
        self.list = TaskList.objects.create(name="Deadlines", owner=self.user)

    def test_overdue_for_past_open_task(self):
        task = Task.objects.create(
            title="Late", task_list=self.list,
            due_date=timezone.localdate() - timedelta(days=1),
        )
        self.assertTrue(task.is_overdue)

    def test_not_overdue_when_due_today(self):
        task = Task.objects.create(
            title="Today", task_list=self.list, due_date=timezone.localdate(),
        )
        self.assertFalse(task.is_overdue)

    def test_not_overdue_when_due_in_future(self):
        task = Task.objects.create(
            title="Later", task_list=self.list,
            due_date=timezone.localdate() + timedelta(days=3),
        )
        self.assertFalse(task.is_overdue)

    def test_done_task_is_never_overdue(self):
        task = Task.objects.create(
            title="Finished late", task_list=self.list, completed=True,
            due_date=timezone.localdate() - timedelta(days=5),
        )
        self.assertFalse(task.is_overdue)

    def test_no_due_date_is_never_overdue(self):
        task = Task.objects.create(title="Someday", task_list=self.list)
        self.assertFalse(task.is_overdue)


class DueDateWebTests(ListTestBase):
    def detail_url(self):
        return reverse("tasks:list_detail", args=[self.list.pk])

    def test_create_task_with_due_date(self):
        response = self.client.post(
            self.detail_url(),
            {"title": "Pay rent", "due_date": "2027-01-15"},
        )
        self.assertRedirects(response, self.detail_url())
        task = Task.objects.get(title="Pay rent")
        self.assertEqual(task.due_date.isoformat(), "2027-01-15")

    def test_create_task_without_due_date(self):
        self.client.post(self.detail_url(), {"title": "Pay rent", "due_date": ""})
        task = Task.objects.get(title="Pay rent")
        self.assertIsNone(task.due_date)

    def test_invalid_due_date_is_rejected(self):
        response = self.client.post(
            self.detail_url(),
            {"title": "Pay rent", "due_date": "not-a-date"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Task.objects.count(), 0)
        self.assertContains(response, "due date")  # Django's built-in message

    def test_list_detail_marks_overdue_task(self):
        Task.objects.create(
            title="Late item", task_list=self.list,
            due_date=timezone.localdate() - timedelta(days=2),
        )
        response = self.client.get(self.detail_url())
        self.assertContains(response, " overdue")
        self.assertContains(response, "Overdue")
        self.assertContains(response, "Late item")

    def test_list_detail_does_not_mark_non_overdue_task(self):
        Task.objects.create(
            title="On time", task_list=self.list, due_date=timezone.localdate(),
        )
        response = self.client.get(self.detail_url())
        self.assertNotContains(response, "overdue-badge")
        self.assertNotContains(response, "Overdue")

    def test_done_overdue_task_is_not_marked_overdue(self):
        Task.objects.create(
            title="Done late", task_list=self.list, completed=True,
            due_date=timezone.localdate() - timedelta(days=1),
        )
        response = self.client.get(self.detail_url())
        self.assertNotContains(response, "overdue-badge")
        self.assertNotContains(response, "Overdue")
        # Existing exact-string check for done rows is still satisfied.
        self.assertContains(response, '<li class="done">')

    def test_edit_prefills_and_updates_due_date(self):
        task = Task.objects.create(
            title="Milk", task_list=self.list,
            due_date=timezone.localdate(),
        )
        edit_url = reverse("tasks:edit_task", args=[task.pk])

        get_response = self.client.get(edit_url)
        self.assertContains(get_response, 'value="Milk"')
        self.assertContains(get_response, task.due_date.isoformat())

        post_response = self.client.post(
            edit_url, {"title": "Milk", "due_date": "2027-02-20"},
        )
        self.assertRedirects(post_response, self.detail_url())
        task.refresh_from_db()
        self.assertEqual(task.due_date.isoformat(), "2027-02-20")

    def test_edit_clears_due_date(self):
        task = Task.objects.create(
            title="Milk", task_list=self.list, due_date=timezone.localdate(),
        )
        self.client.post(
            reverse("tasks:edit_task", args=[task.pk]),
            {"title": "Milk", "due_date": ""},
        )
        task.refresh_from_db()
        self.assertIsNone(task.due_date)