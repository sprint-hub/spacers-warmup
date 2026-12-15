from django import forms

from .models import Task, TaskList


class TaskListForm(forms.ModelForm):
    class Meta:
        model = TaskList
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(
                attrs={"placeholder": "Groceries, Work, Weekend…", "autofocus": True}
            )
        }
        labels = {"name": ""}


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "due_date"]
        widgets = {
            "title": forms.TextInput(
                attrs={"placeholder": "What needs doing?", "autofocus": True}
            ),
            "due_date": forms.DateInput(
                attrs={"type": "date", "aria-label": "Due date"},
                format="%Y-%m-%d",
            ),
        }
        labels = {"title": "", "due_date": "Due date (optional)"}