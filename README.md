# To-do-list

A basic Django to-do list with email/password authentication and a JWT API.

[![CI](https://github.com/sprint-hub/spacers-warmup/actions/workflows/ci.yml/badge.svg)](https://github.com/sprint-hub/spacers-warmup/actions/workflows/ci.yml)

## Features

- Email + password sign up (with password confirmation) and sign in — no username.
- Lists per user: create, rename, and delete with a confirmation step.
  Each account only ever sees and touches its own lists.
- Tasks live inside lists; deleting a list deletes its tasks.
- Add, edit and delete items; mark them done and undone again. Done items stay
  in place, struck through and muted, so the list does not jump around.
- Every list shows how many of its items are still open.
- HTML pages use Django sessions, so you stay signed in across refreshes until you
  sign out or the session expires (2 weeks by default).
- API clients use JWT access + refresh tokens (access 15 min, refresh 7 days).
  Web sign-in also sets the token pair as `HttpOnly` cookies.
- Signed-out visitors are redirected to the sign-in page; they never receive list data.
- Clear form errors for wrong credentials, duplicate accounts, empty fields,
  mismatched passwords and weak passwords.
- A show/hide password toggle on every password field (keyboard accessible,
  `aria-pressed` state, focus stays in the field).
- Static files (CSS, JS) are served by WhiteNoise even with `DEBUG=false`, so the
  UI renders the same locally and in production.
- `GET /health/` liveness/readiness probe: checks the database with `SELECT 1`,
  returns `200 {"status": "ok", "database": "ok"}` or `503` with `"error"`.

## Structure

```
To-do-list/
├── manage.py
├── .env.example           # copy to .env, fill in Neon credentials
├── requirements.txt
├── requirements-dev.txt   # lint + coverage tooling
├── pyproject.toml         # ruff and coverage config
├── .github/workflows/
│   └── ci.yml             # CI pipeline
├── todo_list/             # project config (settings, urls, wsgi/asgi)
│   └── settings_test.py   # in-memory SQLite for tests
├── accounts/              # custom User model, auth views/forms, JWT API
│   ├── models.py          # User with email as USERNAME_FIELD
│   ├── forms.py           # SignUpForm, SignInForm
│   ├── views.py           # signup / signin / signout
│   ├── tokens.py          # JWT issuing + HttpOnly cookie helpers
│   ├── api_views.py       # /api/auth/register|login
│   └── tests/             # model, web auth, session, API tests
├── tasks/                 # TaskList + Task models, web views, DRF API
├── templates/             # project-level templates
│   ├── base.html
│   ├── accounts/          # signin, signup, shared form partial
│   └── tasks/             # list index, detail, rename, delete
├── static/css/style.css
├── static/js/password-toggle.js   # show/hide password buttons
└── .venv/                 # virtual environment
```

## Run it

```bash
cd To-do-list
./.venv/bin/python manage.py runserver
```

Then open http://127.0.0.1:8000/ — you will be redirected to sign in.

Create the first account at http://127.0.0.1:8000/accounts/signup/, or make an
admin user with `./.venv/bin/python manage.py createsuperuser` (email + password)
for http://127.0.0.1:8000/admin/.

## Configuration

Settings read `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` and `DATABASE_URL` from the
environment. For local development, copy `.env.example` to `.env` and fill it in
(real environment variables take precedence). Development defaults apply when the
variables are absent, so the project also runs with no `.env` at all.

```bash
cp .env.example .env
```

With `DATABASE_URL` set to your Neon connection string, `manage.py migrate` and
`runserver` use Neon; without it, the local `db.sqlite3` is used.

Static files are served by WhiteNoise from `static/` even when `DEBUG=false`, so
`runserver` shows the styled UI with your production-like `.env`. For deployment,
run `./.venv/bin/python manage.py collectstatic --noinput` once (CI verifies it).

## Web routes

| Route | Method | Auth | Notes |
| --- | --- | --- | --- |
| `/health/` | GET, HEAD | public | `200` when the database answers, else `503` |
| `/accounts/signup/` | GET, POST | public | email, password, confirm password |
| `/accounts/signin/` | GET, POST | public | email + password |
| `/accounts/signout/` | POST | signed in | clears session and token cookies |
| `/` | GET, POST | required | all of your lists; create a list |
| `/lists/<id>/` | GET, POST | required | one list and its tasks; add a task |
| `/lists/<id>/rename/` | GET, POST | required | rename a list |
| `/lists/<id>/delete/` | GET, POST | required | confirmation page, then delete |
| `/tasks/<id>/edit/` | GET, POST | required | edit an item's text |
| `/tasks/<id>/toggle/`, `/tasks/<id>/delete/` | POST | required | own tasks only |

Unauthenticated requests to protected routes return `302` to
`/accounts/signin/?next=<originally requested path>`.

## API

JWT access + refresh tokens, sent as `Authorization: Bearer <access>`.

| Endpoint | Method | Body | Returns |
| --- | --- | --- | --- |
| `/api/auth/register/` | POST | `email`, `password`, `password_confirm` | `201` + `access`, `refresh`, `user` |
| `/api/auth/login/` | POST | `email`, `password` | `200` + `access`, `refresh`, `user` |
| `/api/auth/refresh/` | POST | `refresh` | `200` + new `access` |
| `/api/lists/` | GET, POST | `name` on create | own lists, with `task_count` and `open_count` |
| `/api/lists/<id>/` | GET, PUT, PATCH, DELETE | | own lists only, `404` otherwise |
| `/api/tasks/` | GET, POST | `title`, `task_list` on create | own tasks only |
| `/api/tasks/<id>/` | GET, PUT, PATCH, DELETE | | own tasks only, `404` otherwise |

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"email": "you@example.com", "password": "your-password"}'
```

Token lifetimes are configured in `SIMPLE_JWT` in `todo_list/settings.py`.
Refresh tokens are not rotated or blacklisted; this is a template starting point.

## Tests

102 tests cover the acceptance criteria. They always run against in-memory SQLite,
so a `DATABASE_URL` in `.env` never lets tests touch Neon:

```bash
./.venv/bin/python manage.py test --settings=todo_list.settings_test
```

- `tasks/tests.py` — list create/rename/delete with confirmation, per-user
  isolation, task add/edit/toggle/delete, open-item counts, done styling,
  cascade delete, anonymous redirects.
- `accounts/tests/test_web_auth.py` — sign up, duplicate/invalid input, sign in,
  wrong credentials, session persistence across requests and a new browser
  session, sign out, `next` handling, password toggle markup.
- `accounts/tests/test_api_auth.py` — register/login/refresh endpoints, token
  claims, lists + tasks API, per-user isolation.
- `accounts/tests/test_models.py` — user manager, email normalisation, uniqueness.
- `todo_list/tests.py` — health endpoint (ok / 503 / HEAD / cache / public) and
  WhiteNoise serving CSS + JS with `DEBUG` off.

## CI

`.github/workflows/ci.yml` runs on every push to `main` and on every pull request:

| Job | What it does |
| --- | --- |
| **Lint** | `ruff check` and `ruff format --check` |
| **Test** | Python 3.12 / 3.13 / 3.14 matrix: missing-migration check, `manage.py check` (SQLite and Postgres settings), `collectstatic`, full auth + list suite with coverage (fails under 85%) |
| **CI passed** | Single aggregate check to require in branch protection |

Run the same checks locally:

```bash
./.venv/bin/ruff check .
./.venv/bin/ruff format --check .
./.venv/bin/python manage.py makemigrations --check --dry-run
./.venv/bin/coverage run manage.py test --settings=todo_list.settings_test
./.venv/bin/coverage report --fail-under=85
```

## Common commands

```bash
./.venv/bin/python manage.py makemigrations   # after changing models
./.venv/bin/python manage.py migrate
./.venv/bin/python manage.py test --settings=todo_list.settings_test
./.venv/bin/python manage.py createsuperuser
```