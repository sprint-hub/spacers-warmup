from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import TaskForm, TaskListForm
from .models import Task, TaskList


def _own_list(request, pk):
    return get_object_or_404(TaskList, pk=pk, owner=request.user)


def _own_task(request, pk):
    return get_object_or_404(Task, pk=pk, task_list__owner=request.user)


@login_required
def list_index(request):
    lists = TaskList.objects.filter(owner=request.user).annotate(
        open_count=Count("tasks", filter=Q(tasks__completed=False))
    )

    if request.method == "POST":
        form = TaskListForm(request.POST)
        if form.is_valid():
            task_list = form.save(commit=False)
            task_list.owner = request.user
            task_list.save()
            return redirect("tasks:list_detail", pk=task_list.pk)
    else:
        form = TaskListForm()

    return render(request, "tasks/list_index.html", {"lists": lists, "form": form})


@login_required
def list_detail(request, pk):
    task_list = _own_list(request, pk)

    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.task_list = task_list
            task.save()
            return redirect("tasks:list_detail", pk=task_list.pk)
    else:
        form = TaskForm()

    return render(
        request,
        "tasks/list_detail.html",
        {
            "task_list": task_list,
            "tasks": task_list.tasks.all(),
            "open_count": task_list.tasks.filter(completed=False).count(),
            "form": form,
        },
    )


@login_required
def list_rename(request, pk):
    task_list = _own_list(request, pk)

    if request.method == "POST":
        form = TaskListForm(request.POST, instance=task_list)
        if form.is_valid():
            form.save()
            return redirect("tasks:list_detail", pk=task_list.pk)
    else:
        form = TaskListForm(instance=task_list)

    return render(
        request,
        "tasks/list_rename.html",
        {"task_list": task_list, "form": form},
    )


@login_required
def list_delete(request, pk):
    task_list = _own_list(request, pk)

    if request.method == "POST":
        task_list.delete()
        return redirect("tasks:list_index")

    return render(
        request,
        "tasks/list_delete.html",
        {"task_list": task_list, "task_count": task_list.tasks.count()},
    )


@login_required
def edit_task(request, pk):
    task = _own_task(request, pk)

    if request.method == "POST":
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            return redirect("tasks:list_detail", pk=task.task_list_id)
    else:
        form = TaskForm(instance=task)

    return render(
        request,
        "tasks/task_edit.html",
        {"task": task, "task_list": task.task_list, "form": form},
    )


@login_required
def toggle_task(request, pk):
    task = _own_task(request, pk)
    task.completed = not task.completed
    task.save(update_fields=["completed"])
    return redirect("tasks:list_detail", pk=task.task_list_id)


@login_required
def delete_task(request, pk):
    task = _own_task(request, pk)
    list_pk = task.task_list_id
    task.delete()
    return redirect("tasks:list_detail", pk=list_pk)
