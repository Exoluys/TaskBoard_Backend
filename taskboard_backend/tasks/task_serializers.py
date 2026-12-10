from rest_framework import serializers

from columns.models import Column
from .models import Notification, Task
from .rich_text import validate_and_sanitize_description


class TaskSerializer(serializers.ModelSerializer):
    def validate_description(self, value: str) -> str:
        return validate_and_sanitize_description(value)

    class Meta:
        model = Task
        fields = "__all__"
        read_only_fields = [
            "id",
            "position",
            "is_completed",
            "completed_at",
            "created_at",
            "updated_at",
        ]


class TaskMoveSerializer(serializers.Serializer):
    column = serializers.PrimaryKeyRelatedField(queryset=Column.objects.all())
    position = serializers.IntegerField(min_value=0)


class NotificationSerializer(serializers.ModelSerializer):
    task_title = serializers.CharField(source="task.title", read_only=True)
    board_name = serializers.CharField(source="board.name", read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id",
            "task",
            "task_title",
            "board",
            "board_name",
            "message",
            "is_read",
            "read_at",
            "created_at",
        ]
        read_only_fields = fields