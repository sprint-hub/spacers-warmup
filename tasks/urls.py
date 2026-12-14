from django.urls import path

from . import views

app_name = "tasks"

urlpatterns = [
    path("", views.task_list, name="task_list"),
    path("<int:pk>/toggle/", views.toggle_task, name="toggle_task"),
    path("<int:pk>/delete/", views.delete_task, name="delete_task"),
]
