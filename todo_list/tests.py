from unittest import mock

from django.contrib.staticfiles import finders
from django.db import OperationalError
from django.test import TestCase


class HealthCheckTests(TestCase):
    url = "/health/"

    def test_returns_ok_when_database_is_reachable(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    def test_is_public(self):
        """Health checks are called by infrastructure, not signed-in users."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_head_is_allowed(self):
        response = self.client.head(self.url)
        self.assertEqual(response.status_code, 200)

    def test_post_is_not_allowed(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 405)

    def test_is_not_cached(self):
        response = self.client.get(self.url)
        self.assertIn("no-store", response["Cache-Control"])

    def test_returns_503_when_database_is_unreachable(self):
        with mock.patch(
            "todo_list.views.connection.cursor",
            side_effect=OperationalError("database is down"),
        ):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "error", "database": "error"})


class StaticFilesTests(TestCase):
    """WhiteNoise must serve assets even when DEBUG is off (settings_test sets it)."""

    def test_stylesheet_is_served(self):
        response = self.client.get("/static/css/style.css")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/css", response["Content-Type"])

    def test_password_toggle_script_is_served(self):
        response = self.client.get("/static/js/password-toggle.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("javascript", response["Content-Type"])

    def test_static_files_are_found_by_the_finder(self):
        self.assertIsNotNone(finders.find("css/style.css"))
