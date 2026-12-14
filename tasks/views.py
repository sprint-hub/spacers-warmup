from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import TaskForm
from .models import Task


def _user_task(request, pk):
    return get_object_or_404(Task, pk=pk, owner=request.user)


@login_required
def task_list(request):
    tasks = Task.objects.filter(owner=request.user)

    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.owner = request.user
            task.save()
            return redirect("tasks:task_list")
    else:
        form = TaskForm()

    return render(request, "tasks/task_list.html", {"form": form, "tasks": tasks})


@login_required
def toggle_task(request, pk):
    task = _user_task(request, pk)
    task.completed = not task.completed
    task.save(update_fields=["completed"])
    return redirect("tasks:task_list")


@login_required
def delete_task(request, pk):
    _user_task(request, pk).delete()
    return redirect("tasks:task_list")
