from django.urls import path

from tasks.views import (
    NotificationListApi,
    NotificationMarkAllReadApi,
    NotificationMarkReadApi,
    TaskCompleteApi,
    TaskDetailApi,
    TaskListCreateApi,
    TaskMoveApi,
    TaskRestoreApi,
)

urlpatterns = [
    path("", TaskListCreateApi.as_view()),
    path("notifications/", NotificationListApi.as_view()),
    path("notifications/read-all/", NotificationMarkAllReadApi.as_view()),
    path("notifications/<int:pk>/read/", NotificationMarkReadApi.as_view()),
    path("<int:pk>/", TaskDetailApi.as_view()),
    path("<int:pk>/move/", TaskMoveApi.as_view()),
    path("<int:pk>/complete/", TaskCompleteApi.as_view()),
    path("<int:pk>/restore/", TaskRestoreApi.as_view()),
]