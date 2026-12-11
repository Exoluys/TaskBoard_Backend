from rest_framework import serializers

from django.contrib.auth import get_user_model
from boards.models import BoardMember, Label
from columns.models import Column
from .models import Notification, Task, TaskActivity, TaskAttachment, TaskComment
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


MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
DISALLOWED_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".ps1", ".msi", ".dll", ".js", ".html", ".htm"}


class TaskAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = CommentAuthorSerializer(read_only=True)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = TaskAttachment
        fields = [
            "id",
            "task",
            "uploaded_by",
            "file",
            "file_url",
            "original_filename",
            "content_type",
            "file_size",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "task",
            "uploaded_by",
            "file_url",
            "original_filename",
            "content_type",
            "file_size",
            "created_at",
        ]

    def validate_file(self, value):
        import os

        if value.size > MAX_ATTACHMENT_BYTES:
            raise serializers.ValidationError("File size cannot exceed 10 MB.")
        _, ext = os.path.splitext(value.name or "")
        if ext.lower() in DISALLOWED_EXTENSIONS:
            raise serializers.ValidationError("This file type is not allowed.")
        return value

    def get_file_url(self, obj: TaskAttachment) -> str | None:
        if not obj.file:
            return None
        request = self.context.get("request")
        url = obj.file.url
        return request.build_absolute_uri(url) if request else url


class TaskSerializer(serializers.ModelSerializer):
    assignees = CommentAuthorSerializer(many=True, read_only=True)
    assignee_ids = serializers.PrimaryKeyRelatedField(
        source="assignees",
        many=True,
        queryset=get_user_model().objects.all(),
        write_only=True,
        required=False,
    )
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

        if "assignees" in attrs:
            raw_assignees = attrs["assignees"]
            seen_ids = set()
            deduped = []
            for u in raw_assignees:
                if u.id not in seen_ids:
                    seen_ids.add(u.id)
                    deduped.append(u)
            attrs["assignees"] = deduped

            column = attrs.get("column") or (self.instance.column if self.instance else None)
            if column is not None and deduped:
                board = column.board
                editor_ids = set(
                    BoardMember.objects.filter(board=board, role="editor").values_list("user_id", flat=True)
                )
                valid_ids = {board.user_id, *editor_ids}
                invalid = [u.id for u in deduped if u.id not in valid_ids]
                if invalid:
                    raise serializers.ValidationError(
                        {"assignee_ids": "All assignees must be the board owner or an editor."}
                    )
        return attrs

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        ret["assignee_ids"] = [u["id"] for u in ret.get("assignees", [])]
        return ret

    class Meta:
        model = Task
        fields = "__all__"
        read_only_fields = [
            "id",
            "position",
            "created_by",
            "is_completed",
            "completed_at",
            "created_at",
            "updated_at",
        ]


class TaskMoveSerializer(serializers.Serializer):
    column = serializers.PrimaryKeyRelatedField(queryset=Column.objects.all())
    position = serializers.IntegerField(min_value=0)


class NotificationSerializer(serializers.ModelSerializer):
    task_title = serializers.CharField(source="task.title", read_only=True, allow_null=True)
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


MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
DISALLOWED_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".ps1", ".msi", ".dll", ".js", ".html", ".htm"}


class TaskAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = CommentAuthorSerializer(read_only=True)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = TaskAttachment
        fields = [
            "id",
            "task",
            "uploaded_by",
            "file",
            "file_url",
            "original_filename",
            "content_type",
            "file_size",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "task",
            "uploaded_by",
            "file_url",
            "original_filename",
            "content_type",
            "file_size",
            "created_at",
        ]

    def validate_file(self, value):
        import os

        if value.size > MAX_ATTACHMENT_BYTES:
            raise serializers.ValidationError("File size cannot exceed 10 MB.")
        _, ext = os.path.splitext(value.name or "")
        if ext.lower() in DISALLOWED_EXTENSIONS:
            raise serializers.ValidationError("This file type is not allowed.")
        return value

    def get_file_url(self, obj: TaskAttachment) -> str | None:
        if not obj.file:
            return None
        request = self.context.get("request")
        url = obj.file.url
        return request.build_absolute_uri(url) if request else url