# To-do-list

A basic Django to-do list template.

## Structure

```
To-do-list/
├── manage.py
├── requirements.txt
├── todo_list/          # project config (settings, urls, wsgi/asgi)
├── tasks/              # app: Task model, views, forms, admin, urls
├── templates/          # project-level templates
│   ├── base.html
│   └── tasks/task_list.html
├── static/             # project-level static files
│   └── css/style.css
└── .venv/              # virtual environment (Django installed here)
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

## Common commands

```bash
./.venv/bin/python manage.py makemigrations   # after changing models
./.venv/bin/python manage.py migrate
./.venv/bin/python manage.py test
```
