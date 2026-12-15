from unittest import mock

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
