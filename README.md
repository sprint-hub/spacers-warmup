# To-do-list

A basic Django to-do list template.

[![CI](https://github.com/sprint-hub/spacers-warmup/actions/workflows/ci.yml/badge.svg)](https://github.com/sprint-hub/spacers-warmup/actions/workflows/ci.yml)

## Structure

```
To-do-list/
├── manage.py
├── requirements.txt
├── requirements-dev.txt   # lint + coverage tooling
├── pyproject.toml         # ruff and coverage config
├── .github/workflows/
│   └── ci.yml             # CI pipeline
├── todo_list/             # project config (settings, urls, wsgi/asgi)
├── tasks/                 # app: Task model, views, forms, admin, urls, tests
├── templates/             # project-level templates
│   ├── base.html
│   └── tasks/task_list.html
├── static/                # project-level static files
│   └── css/style.css
└── .venv/                 # virtual environment (Django installed here)
```

## Run it

The virtual environment is already created and dependencies are installed.

```bash
cd To-do-list
./.venv/bin/python manage.py runserver
```

Then open http://127.0.0.1:8000/

## Admin

```bash
./.venv/bin/python manage.py createsuperuser
```

Then sign in at http://127.0.0.1:8000/admin/

## CI

`.github/workflows/ci.yml` runs on every push to `main` and on every pull request:

| Job | What it does |
| --- | --- |
| **Lint** | `ruff check` and `ruff format --check` |
| **Test** | Python 3.12 / 3.13 / 3.14 matrix: missing-migration check, `manage.py check`, full test suite with coverage (fails under 85%) |
| **CI passed** | Single aggregate check to require in branch protection |

Run the same checks locally:

```bash
./.venv/bin/ruff check .
./.venv/bin/ruff format --check .
./.venv/bin/python manage.py makemigrations --check --dry-run
./.venv/bin/coverage run manage.py test && ./.venv/bin/coverage report --fail-under=85
```

## Common commands

```bash
./.venv/bin/python manage.py makemigrations   # after changing models
./.venv/bin/python manage.py migrate
./.venv/bin/python manage.py test
```
