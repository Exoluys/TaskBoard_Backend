from rest_framework import serializers

from django.contrib.auth import get_user_model
from boards.models import Label
from columns.models import Column
from .models import Notification, Task, TaskActivity, TaskComment
from .rich_text import validate_and_sanitize_description


class TaskLabelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Label
        fields = ["id", "board", "name", "color"]
        read_only_fields = fields


class CommentAuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ["id", "email", "first_name", "last_name"]
        read_only_fields = fields


class TaskCommentSerializer(serializers.ModelSerializer):
    author = CommentAuthorSerializer(read_only=True)
    is_edited = serializers.SerializerMethodField()

    class Meta:
        model = TaskComment
        fields = ["id", "task", "author", "body", "created_at", "updated_at", "is_edited"]
        read_only_fields = ["id", "task", "author", "created_at", "updated_at", "is_edited"]

    def validate_body(self, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise serializers.ValidationError("Comment cannot be empty.")
        if len(trimmed) > 5000:
            raise serializers.ValidationError("Comment cannot exceed 5000 characters.")
        return trimmed

    def get_is_edited(self, obj: TaskComment) -> bool:
        return (obj.updated_at - obj.created_at).total_seconds() > 1


class TaskActivitySerializer(serializers.ModelSerializer):
    actor = CommentAuthorSerializer(read_only=True)

    class Meta:
        model = TaskActivity
        fields = ["id", "task", "actor", "action", "metadata", "created_at"]
        read_only_fields = fields


class TaskSerializer(serializers.ModelSerializer):
    labels = TaskLabelSerializer(many=True, read_only=True)
    label_ids = serializers.PrimaryKeyRelatedField(
        source="labels",
        many=True,
        queryset=Label.objects.all(),
        write_only=True,
        required=False,
    )

    def validate_description(self, value: str) -> str:
        return validate_and_sanitize_description(value)

    def validate(self, attrs):
        labels = attrs.get("labels")
        if labels is not None:
            column = attrs.get("column") or (self.instance.column if self.instance else None)
            if column is not None:
                board_id = column.board_id
                invalid = [lbl.id for lbl in labels if lbl.board_id != board_id]
                if invalid:
                    raise serializers.ValidationError(
                        {"label_ids": "All labels must belong to the same board as the task."}
                    )
        return attrs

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
            "notification_type",
            "actor",
            "message",
            "is_read",
            "read_at",
            "created_at",
        ]
        read_only_fields = fields


class CommentAuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ["id", "email", "first_name", "last_name"]
        read_only_fields = fields


class TaskCommentSerializer(serializers.ModelSerializer):
    author = CommentAuthorSerializer(read_only=True)
    is_edited = serializers.SerializerMethodField()

    class Meta:
        model = TaskComment
        fields = ["id", "task", "author", "body", "created_at", "updated_at", "is_edited"]
        read_only_fields = ["id", "task", "author", "created_at", "updated_at", "is_edited"]

    def validate_body(self, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise serializers.ValidationError("Comment cannot be empty.")
        if len(trimmed) > 5000:
            raise serializers.ValidationError("Comment cannot exceed 5000 characters.")
        return trimmed

    def get_is_edited(self, obj: TaskComment) -> bool:
        return (obj.updated_at - obj.created_at).total_seconds() > 1


class TaskActivitySerializer(serializers.ModelSerializer):
    actor = CommentAuthorSerializer(read_only=True)

    class Meta:
        model = TaskActivity
        fields = ["id", "task", "actor", "action", "metadata", "created_at"]
        read_only_fields = fields