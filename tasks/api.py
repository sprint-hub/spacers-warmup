from rest_framework import serializers, viewsets

from .models import Task, TaskList


class TaskListSerializer(serializers.ModelSerializer):
    is_overdue = serializers.BooleanField(read_only=True)
    task_count = serializers.IntegerField(source="tasks.count", read_only=True)
    open_count = serializers.SerializerMethodField()

    class Meta:
        model = TaskList
        fields = ("id", "task_list", "title", "completed", "due_date", "is_overdue", "created_at")
        read_only_fields = ("id", "created_at")

    def get_open_count(self, task_list):
        return task_list.tasks.filter(completed=False).count()


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ("id", "task_list", "title", "completed", "created_at")
        read_only_fields = ("id", "created_at")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            # Only the user's own lists are valid targets, so another user's
            # list id fails exactly like a list id that does not exist.
            self.fields["task_list"].queryset = TaskList.objects.filter(owner=request.user)

    def validate_task_list(self, value):
        request = self.context["request"]
        if value.owner_id != request.user.pk:
            raise serializers.ValidationError("List not found.")
        return value


class TaskListViewSet(viewsets.ModelViewSet):
    serializer_class = TaskListSerializer

    def get_queryset(self):
        return TaskList.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer

    def get_queryset(self):
        return Task.objects.filter(task_list__owner=self.request.user)
