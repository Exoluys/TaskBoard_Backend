from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import (
    GenericAPIView,
    ListAPIView,
    ListCreateAPIView,
    RetrieveUpdateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from django.shortcuts import get_object_or_404
from boards.permissions import (
    CanEditBoardContentOrReadOnly,
    accessible_boards_qs,
    can_edit_board,
    can_manage_board,
    can_view_board,
)
from boards.realtime import (
    extract_expected_revision,
    lock_and_bump_board,
    publish_board_event,
)
from tasks.activity import (
    diff_and_record_task_updates,
    record_task_activity,
    snapshot_task_state,
)
from django.http import FileResponse
from rest_framework.parsers import FormParser, MultiPartParser
from tasks.models import Notification, Task, TaskActivity, TaskAttachment, TaskComment
from tasks.notifications import notify_board_members
from tasks.reminders import sync_task_reminder
from tasks.task_serializers import (
    NotificationSerializer,
    TaskActivitySerializer,
    TaskAttachmentSerializer,
    TaskCommentSerializer,
    TaskMoveSerializer,
    TaskSerializer,
)


class TaskListCreateApi(ListCreateAPIView):
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Task.objects.filter(column__board__in=accessible_boards_qs(self.request.user))
            .select_related("column__board")
            .prefetch_related("labels", "assignees")
        )

    @transaction.atomic
    def perform_create(self, serializer):
        column = serializer.validated_data["column"]

        if not can_edit_board(self.request.user, column.board):
            raise PermissionDenied("You do not have permission to edit this board")

        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(column.board_id, expected_rev)

        new_position = 0
        last_task = column.tasks.last()
        if last_task:
            new_position = last_task.position + 1

        task = serializer.save(position=new_position, created_by=self.request.user)
        sync_task_reminder(task)
        record_task_activity(task, self.request.user, "task.created", {"title": task.title})
        new_assignee_ids = [
            uid for uid in task.assignees.values_list("id", flat=True) if uid != self.request.user.id
        ]
        if new_assignee_ids:
            Notification.objects.bulk_create(
                [
                    Notification(
                        user_id=uid,
                        actor=self.request.user,
                        task=task,
                        board=locked_board,
                        notification_type=Notification.TYPE_TASK_ASSIGNED,
                        message=f'Assigned you to "{task.title}"',
                    )
                    for uid in new_assignee_ids
                ]
            )
        publish_board_event(
            board_id=locked_board.id,
            event_type="task.created",
            revision=locked_board.revision,
            resource_id=task.id,
            actor_id=self.request.user.id,
            data={"task": TaskSerializer(task).data},
        )


class TaskDetailApi(RetrieveUpdateDestroyAPIView):
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated, CanEditBoardContentOrReadOnly]

    def get_queryset(self):
        return (
            Task.objects.filter(column__board__in=accessible_boards_qs(self.request.user))
            .select_related("column__board")
            .prefetch_related("labels", "assignees")
        )

    @transaction.atomic
    def perform_update(self, serializer):
        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(serializer.instance.column.board_id, expected_rev)
        old_state = snapshot_task_state(serializer.instance)
        task = serializer.save()
        sync_task_reminder(task)
        diff_and_record_task_updates(old_state, task, self.request.user)
        newly_assigned_ids = [
            uid
            for uid in task.assignees.values_list("id", flat=True)
            if uid not in old_state["assignees"] and uid != self.request.user.id
        ]
        if newly_assigned_ids:
            Notification.objects.bulk_create(
                [
                    Notification(
                        user_id=uid,
                        actor=self.request.user,
                        task=task,
                        board=task.column.board,
                        notification_type=Notification.TYPE_TASK_ASSIGNED,
                        message=f'Assigned you to "{task.title}"',
                    )
                    for uid in newly_assigned_ids
                ]
            )
        publish_board_event(
            board_id=locked_board.id,
            event_type="task.updated",
            revision=locked_board.revision,
            resource_id=task.id,
            actor_id=self.request.user.id,
            data={"task": TaskSerializer(task).data},
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(instance.column.board_id, expected_rev)
        task_id = instance.id
        column_id = instance.column_id
        deleted_pos = instance.position
        instance.delete()

        # Keep remaining task positions contiguous
        Task.objects.filter(column_id=column_id, position__gt=deleted_pos).update(
            position=F("position") - 1
        )
        publish_board_event(
            board_id=locked_board.id,
            event_type="task.deleted",
            revision=locked_board.revision,
            resource_id=task_id,
            actor_id=self.request.user.id,
            data={"column": column_id},
        )


class TaskMoveApi(RetrieveUpdateAPIView):
    serializer_class = TaskMoveSerializer
    permission_classes = [IsAuthenticated, CanEditBoardContentOrReadOnly]

    def get_queryset(self):
        return (
            Task.objects.filter(column__board__in=accessible_boards_qs(self.request.user))
            .select_related("column__board")
            .prefetch_related("labels", "assignees")
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        task = self.get_object()
        new_column = serializer.validated_data["column"]
        new_position = serializer.validated_data["position"]

        if not can_edit_board(request.user, task.column.board):
            raise PermissionDenied("You do not have permission to edit the source board")

        if not can_edit_board(request.user, new_column.board):
            raise PermissionDenied("You do not have permission to edit the destination board")

        expected_rev = extract_expected_revision(request)
        source_board_id = task.column.board_id
        dest_board_id = new_column.board_id

        # Lock boards in deterministic order to prevent deadlocks
        if source_board_id == dest_board_id:
            locked_board = lock_and_bump_board(source_board_id, expected_rev)
        else:
            first_id, second_id = sorted([source_board_id, dest_board_id])
            lock_and_bump_board(first_id, expected_rev if first_id == source_board_id else None)
            locked_board = lock_and_bump_board(
                second_id, expected_rev if second_id == source_board_id else None
            )
            if source_board_id != second_id:
                locked_board = task.column.board
                locked_board.refresh_from_db()

        # Re-read task inside board lock so concurrent moves see authoritative positions
        task = Task.objects.select_for_update().select_related("column").get(id=task.id)
        old_column = task.column
        old_position = task.position

        task_count = Task.objects.filter(column=new_column).count()
        if new_column.id != old_column.id:
            task_count += 1

        if new_position >= task_count:
            return Response({"details": "Invalid position"}, status=status.HTTP_400_BAD_REQUEST)

        if new_column.id == old_column.id and new_position == old_position:
            return Response({"details": "No change", "revision": locked_board.revision})

        if new_column.id == old_column.id:
            if new_position < old_position:
                Task.objects.filter(
                    column=new_column,
                    position__gte=new_position,
                    position__lt=old_position,
                ).update(position=F("position") + 1)
            else:
                Task.objects.filter(
                    column=new_column,
                    position__gt=old_position,
                    position__lte=new_position,
                ).update(position=F("position") - 1)
        else:
            Task.objects.filter(
                column=old_column,
                position__gt=old_position,
            ).update(position=F("position") - 1)

            Task.objects.filter(
                column=new_column,
                position__gte=new_position,
            ).update(position=F("position") + 1)

        task.column = new_column
        task.position = new_position
        task.save()
        if old_column.id != new_column.id:
            record_task_activity(
                task,
                request.user,
                "task.moved",
                {"from_column": old_column.name, "to_column": new_column.name},
            )
            notify_board_members(
                board=new_column.board,
                task=task,
                actor=request.user,
                notification_type=Notification.TYPE_TASK_MOVED,
                message=f'Moved "{task.title}" to {new_column.name}',
            )

        affected_col_ids = [old_column.id] if old_column.id == new_column.id else [old_column.id, new_column.id]
        affected_columns = [
            {
                "id": cid,
                "task_positions": list(
                    Task.objects.filter(column_id=cid).order_by("position").values("id", "position")
                ),
            }
            for cid in affected_col_ids
        ]

        publish_board_event(
            board_id=source_board_id,
            event_type="task.moved",
            revision=locked_board.revision,
            resource_id=task.id,
            actor_id=request.user.id,
            data={
                "task": TaskSerializer(task).data,
                "affected_columns": affected_columns,
            },
        )

        return Response({
            "details": "Update Successful",
            "revision": locked_board.revision,
            "task": TaskSerializer(task).data,
        })


class TaskCompleteApi(GenericAPIView):
    queryset = Task.objects.select_related("column__board")
    permission_classes = [IsAuthenticated, CanEditBoardContentOrReadOnly]
    serializer_class = TaskSerializer

    def post(self, request, *args, **kwargs):
        task = self.get_object()
        board_id = task.column.board_id
        expected_rev = extract_expected_revision(request)

        with transaction.atomic():
            locked_board = lock_and_bump_board(board_id, expected_rev)
            task = Task.objects.select_for_update().select_related("column").get(id=task.id)

            if task.is_completed:
                return Response({
                    "details": "Already completed",
                    "revision": locked_board.revision,
                    "task": TaskSerializer(task).data,
                })

            old_position = task.position
            last_pos = Task.objects.filter(column=task.column).count() - 1
            if last_pos < 0:
                last_pos = 0

            if old_position < last_pos:
                Task.objects.filter(
                    column=task.column,
                    position__gt=old_position,
                ).update(position=F("position") - 1)

            task.position = last_pos
            task.is_completed = True
            task.completed_at = timezone.now()
            task.save()
            sync_task_reminder(task)
            record_task_activity(task, request.user, "task.completed")
            notify_board_members(
                board=task.column.board,
                task=task,
                actor=request.user,
                notification_type=Notification.TYPE_TASK_COMPLETED,
                message=f'Completed "{task.title}"',
            )

            affected_columns = [
                {
                    "id": task.column_id,
                    "task_positions": list(
                        Task.objects.filter(column_id=task.column_id)
                        .order_by("position")
                        .values("id", "position")
                    ),
                }
            ]

            publish_board_event(
                board_id=board_id,
                event_type="task.moved",
                revision=locked_board.revision,
                resource_id=task.id,
                actor_id=request.user.id,
                data={
                    "task": TaskSerializer(task).data,
                    "affected_columns": affected_columns,
                },
            )

        return Response({
            "details": "Task completed",
            "revision": locked_board.revision,
            "task": TaskSerializer(task).data,
        })


class TaskRestoreApi(GenericAPIView):
    queryset = Task.objects.select_related("column__board")
    permission_classes = [IsAuthenticated, CanEditBoardContentOrReadOnly]
    serializer_class = TaskSerializer

    def post(self, request, *args, **kwargs):
        task = self.get_object()
        board_id = task.column.board_id
        expected_rev = extract_expected_revision(request)

        with transaction.atomic():
            locked_board = lock_and_bump_board(board_id, expected_rev)
            task = Task.objects.select_for_update().select_related("column").get(id=task.id)

            if not task.is_completed:
                return Response({
                    "details": "Already active",
                    "revision": locked_board.revision,
                    "task": TaskSerializer(task).data,
                })

            old_position = task.position
            # Place restored task at the end of active tasks in the column
            active_count = Task.objects.filter(column=task.column, is_completed=False).count()
            target_position = active_count

            if target_position < old_position:
                Task.objects.filter(
                    column=task.column,
                    position__gte=target_position,
                    position__lt=old_position,
                ).update(position=F("position") + 1)
            elif target_position > old_position:
                Task.objects.filter(
                    column=task.column,
                    position__gt=old_position,
                    position__lte=target_position,
                ).update(position=F("position") - 1)

            task.position = target_position
            task.is_completed = False
            task.completed_at = None
            task.save()
            sync_task_reminder(task)
            record_task_activity(task, request.user, "task.restored")

            affected_columns = [
                {
                    "id": task.column_id,
                    "task_positions": list(
                        Task.objects.filter(column_id=task.column_id)
                        .order_by("position")
                        .values("id", "position")
                    ),
                }
            ]

            publish_board_event(
                board_id=board_id,
                event_type="task.moved",
                revision=locked_board.revision,
                resource_id=task.id,
                actor_id=request.user.id,
                data={
                    "task": TaskSerializer(task).data,
                    "affected_columns": affected_columns,
                },
            )

        return Response({
            "details": "Task restored",
            "revision": locked_board.revision,
            "task": TaskSerializer(task).data,
        })


class NotificationListApi(ListCreateAPIView):
    http_method_names = ["get"]
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).select_related("task", "board")[:50]


class NotificationMarkReadApi(GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        notif = Notification.objects.filter(id=pk, user=request.user).first()
        if not notif:
            return Response({"details": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        if not notif.is_read:
            notif.is_read = True
            notif.read_at = timezone.now()
            notif.save(update_fields=["is_read", "read_at"])
        return Response(NotificationSerializer(notif).data)


class NotificationMarkAllReadApi(GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        now = timezone.now()
        updated = Notification.objects.filter(user=request.user, is_read=False).update(
            is_read=True,
            read_at=now,
        )
        return Response({"updated": updated})


class TaskCommentListCreateApi(ListCreateAPIView):
    serializer_class = TaskCommentSerializer
    permission_classes = [IsAuthenticated]

    def _get_task(self):
        return get_object_or_404(Task.objects.select_related("column__board"), id=self.kwargs["task_id"])

    def get_queryset(self):
        task = self._get_task()
        if not can_view_board(self.request.user, task.column.board):
            raise PermissionDenied("You do not have access to this board")
        return TaskComment.objects.filter(task=task).select_related("author")

    @transaction.atomic
    def perform_create(self, serializer):
        task = self._get_task()
        board = task.column.board
        if not can_edit_board(self.request.user, board):
            raise PermissionDenied("You do not have permission to comment on this board")

        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(board.id, expected_rev)
        import re
        from django.contrib.auth import get_user_model
        from rest_framework.exceptions import ValidationError
        from boards.models import BoardMember
        from tasks.activity import _user_display

        raw_body = serializer.validated_data["body"]
        member_ids = set(
            BoardMember.objects.filter(board=board).values_list("user_id", flat=True)
        )
        board_user_ids = {board.user_id, *member_ids}

        mentioned_id_tokens = {
            int(uid) for uid in re.findall(r"@\[[^\]]+\]\(user:(\d+)\)", raw_body)
        }
        unauthorized_ids = mentioned_id_tokens - board_user_ids
        if unauthorized_ids:
            raise ValidationError({"body": "Mentioned users must be members of this board."})

        # Strip self-mention tokens to ordinary text so users cannot mention themselves
        cleaned_body = re.sub(
            rf"@\[([^\]]+)\]\(user:{self.request.user.id}\)",
            r"@\1",
            raw_body,
        )

        comment = serializer.save(task=task, author=self.request.user, body=cleaned_body)
        record_task_activity(task, self.request.user, "comment.created")

        mentioned_emails = {
            e.lower()
            for e in re.findall(r"@([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", comment.body)
        }
        mentioned_user_ids: set[int] = set()
        allowed_ids = board_user_ids - {self.request.user.id}
        if mentioned_emails:
            email_uids = list(
                get_user_model()
                .objects.filter(id__in=allowed_ids, email__in=mentioned_emails)
                .values_list("id", flat=True)
            )
            mentioned_user_ids.update(email_uids)
        if mentioned_id_tokens:
            mentioned_user_ids.update(mentioned_id_tokens & allowed_ids)
        if mentioned_user_ids:
            actor_name = _user_display(self.request.user) or self.request.user.email
            Notification.objects.bulk_create(
                [
                    Notification(
                        user_id=uid,
                        actor=self.request.user,
                        task=task,
                        board=board,
                        notification_type=Notification.TYPE_MENTION,
                        message=f'{actor_name} mentioned you in "{task.title}"'[:255],
                    )
                    for uid in mentioned_user_ids
                ]
            )

        notify_board_members(
            board=board,
            task=task,
            actor=self.request.user,
            notification_type=Notification.TYPE_COMMENT_CREATED,
            message=f'New comment on "{task.title}"',
        )
        publish_board_event(
            board_id=locked_board.id,
            event_type="comment.created",
            revision=locked_board.revision,
            resource_id=comment.id,
            actor_id=self.request.user.id,
            data={"task_id": task.id, "comment": TaskCommentSerializer(comment).data},
        )


class TaskCommentDetailApi(RetrieveUpdateDestroyAPIView):
    serializer_class = TaskCommentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        task = get_object_or_404(Task.objects.select_related("column__board"), id=self.kwargs["task_id"])
        if not can_view_board(self.request.user, task.column.board):
            raise PermissionDenied("You do not have access to this board")
        return TaskComment.objects.filter(task=task).select_related("author", "task__column__board")

    @transaction.atomic
    def perform_update(self, serializer):
        comment = serializer.instance
        board = comment.task.column.board
        if comment.author_id != self.request.user.id or not can_edit_board(self.request.user, board):
            raise PermissionDenied("You can only edit your own comments while you have edit access")

        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(board.id, expected_rev)
        updated = serializer.save()
        record_task_activity(comment.task, self.request.user, "comment.updated")
        publish_board_event(
            board_id=locked_board.id,
            event_type="comment.updated",
            revision=locked_board.revision,
            resource_id=updated.id,
            actor_id=self.request.user.id,
            data={"task_id": comment.task_id, "comment": TaskCommentSerializer(updated).data},
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        board = instance.task.column.board
        is_author_with_edit = instance.author_id == self.request.user.id and can_edit_board(self.request.user, board)
        is_owner = can_manage_board(self.request.user, board)
        if not (is_author_with_edit or is_owner):
            raise PermissionDenied("You do not have permission to delete this comment")

        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(board.id, expected_rev)
        comment_id = instance.id
        task_id = instance.task_id
        task_obj = instance.task
        instance.delete()
        record_task_activity(task_obj, self.request.user, "comment.deleted")
        publish_board_event(
            board_id=locked_board.id,
            event_type="comment.deleted",
            revision=locked_board.revision,
            resource_id=comment_id,
            actor_id=self.request.user.id,
            data={"task_id": task_id, "comment_id": comment_id},
        )


class TaskActivityListApi(ListAPIView):
    serializer_class = TaskActivitySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        task = get_object_or_404(Task.objects.select_related("column__board"), id=self.kwargs["task_id"])
        if not can_view_board(self.request.user, task.column.board):
            raise PermissionDenied("You do not have access to this board")
        return TaskActivity.objects.filter(task=task).select_related("actor")


class TaskAttachmentListCreateApi(ListCreateAPIView):
    serializer_class = TaskAttachmentSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def _get_task(self):
        return get_object_or_404(Task.objects.select_related("column__board"), id=self.kwargs["task_id"])

    def get_queryset(self):
        task = self._get_task()
        if not can_view_board(self.request.user, task.column.board):
            raise PermissionDenied("You do not have access to this board")
        return TaskAttachment.objects.filter(task=task).select_related("uploaded_by")

    @transaction.atomic
    def perform_create(self, serializer):
        task = self._get_task()
        board = task.column.board
        if not can_edit_board(self.request.user, board):
            raise PermissionDenied("You do not have permission to upload attachments")

        upload = serializer.validated_data["file"]
        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(board.id, expected_rev)
        attachment = serializer.save(
            task=task,
            uploaded_by=self.request.user,
            original_filename=(upload.name or "file")[:255],
            content_type=getattr(upload, "content_type", "") or "",
            file_size=upload.size or 0,
        )
        record_task_activity(
            task,
            self.request.user,
            "attachment.added",
            {"filename": attachment.original_filename},
        )
        publish_board_event(
            board_id=locked_board.id,
            event_type="attachment.created",
            revision=locked_board.revision,
            resource_id=attachment.id,
            actor_id=self.request.user.id,
            data={"task_id": task.id},
        )


class TaskAttachmentDetailApi(RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "delete"]
    serializer_class = TaskAttachmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        task = get_object_or_404(Task.objects.select_related("column__board"), id=self.kwargs["task_id"])
        if not can_view_board(self.request.user, task.column.board):
            raise PermissionDenied("You do not have access to this board")
        return TaskAttachment.objects.filter(task=task).select_related("uploaded_by", "task__column__board")

    @transaction.atomic
    def perform_destroy(self, instance):
        board = instance.task.column.board
        if not can_edit_board(self.request.user, board):
            raise PermissionDenied("You do not have permission to delete attachments")

        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(board.id, expected_rev)
        task_obj = instance.task
        task_id = instance.task_id
        att_id = instance.id
        filename = instance.original_filename
        if instance.file:
            instance.file.delete(save=False)
        instance.delete()
        record_task_activity(
            task_obj,
            self.request.user,
            "attachment.removed",
            {"filename": filename},
        )
        publish_board_event(
            board_id=locked_board.id,
            event_type="attachment.deleted",
            revision=locked_board.revision,
            resource_id=att_id,
            actor_id=self.request.user.id,
            data={"task_id": task_id, "attachment_id": att_id},
        )


class TaskAttachmentDownloadApi(GenericAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, task_id, pk):
        attachment = get_object_or_404(
            TaskAttachment.objects.select_related("task__column__board"),
            id=pk,
            task_id=task_id,
        )
        if not can_view_board(request.user, attachment.task.column.board):
            raise PermissionDenied("You do not have access to this board")
        inline = request.query_params.get("inline") == "1"
        resp = FileResponse(
            attachment.file.open("rb"),
            as_attachment=not inline,
            filename=attachment.original_filename,
            content_type=attachment.content_type or "application/octet-stream",
        )
        resp["X-Content-Type-Options"] = "nosniff"
        return resp
