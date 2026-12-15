from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def move_tasks_into_lists(apps, schema_editor):
    """Give every user with existing tasks a default list holding them."""
    Task = apps.get_model("tasks", "Task")
    TaskList = apps.get_model("tasks", "TaskList")

    owner_ids = Task.objects.values_list("owner_id", flat=True).distinct()
    for owner_id in owner_ids:
        task_list = TaskList.objects.create(owner_id=owner_id, name="My tasks")
        Task.objects.filter(owner_id=owner_id).update(task_list=task_list)


def move_tasks_back_to_owners(apps, schema_editor):
    """Reverse: restore owner from the list and drop the association."""
    Task = apps.get_model("tasks", "Task")
    for task in Task.objects.select_related("task_list"):
        task.owner_id = task.task_list.owner_id
        task.save(update_fields=["owner"])


class Migration(migrations.Migration):
    dependencies = [
        ("tasks", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="TaskList",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "owner",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="lists",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["name"],
            },
        ),
        migrations.AddField(
            model_name="task",
            name="task_list",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="tasks",
                to="tasks.tasklist",
            ),
        ),
        migrations.RunPython(move_tasks_into_lists, move_tasks_back_to_owners),
        migrations.AlterField(
            model_name="task",
            name="task_list",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="tasks",
                to="tasks.tasklist",
            ),
        ),
        migrations.RemoveField(
            model_name="task",
            name="owner",
        ),
    ]
