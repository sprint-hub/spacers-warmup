from rest_framework.routers import DefaultRouter

from .api import TaskListViewSet, TaskViewSet

router = DefaultRouter()
router.register("lists", TaskListViewSet, basename="list")
router.register("tasks", TaskViewSet, basename="task")

urlpatterns = router.urls
