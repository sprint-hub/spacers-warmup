"""Settings for the test suite: in-memory SQLite, no external services.

Run tests with::

    python manage.py test --settings=todo_list.settings_test

Without this, a DATABASE_URL in .env would point the tests at Neon.
"""

from .settings import *  # noqa: F403

DEBUG = False

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Hashing is the slowest part of the suite; use a fast hasher in tests only.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
