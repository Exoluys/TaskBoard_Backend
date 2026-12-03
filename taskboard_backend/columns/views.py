from django.db import transaction
from django.db.models import F
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveAPIView,
    RetrieveUpdateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from boards.permissions import (
    CanEditBoardContentOrReadOnly,
    accessible_boards_qs,
    can_edit_board,
)
from boards.realtime import (
    extract_expected_revision,
    lock_and_bump_board,
    publish_board_event,
)
from columns.column_seralizers import ColumnDetailSerializer, ColumnMoveSerializer, ColumnSerializer
from columns.models import Column


class ColumnListCreateApi(ListCreateAPIView):
    serializer_class = ColumnSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Column.objects.filter(
            board__in=accessible_boards_qs(self.request.user)
        ).select_related("board")

    @transaction.atomic
    def perform_create(self, serializer):
        board = serializer.validated_data["board"]

        if not can_edit_board(self.request.user, board):
            raise PermissionDenied("You do not have permission to edit this board")

        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(board.id, expected_rev)

        new_position = 0
        last_column = locked_board.columns.last()
        if last_column:
            new_position = last_column.position + 1

        column = serializer.save(position=new_position)
        publish_board_event(
            board_id=locked_board.id,
            event_type="column.created",
            revision=locked_board.revision,
            resource_id=column.id,
            actor_id=self.request.user.id,
            data={"column": {**ColumnSerializer(column).data, "tasks": []}},
        )


class ColumnDetailApi(RetrieveUpdateDestroyAPIView):
    serializer_class = ColumnSerializer
    permission_classes = [IsAuthenticated, CanEditBoardContentOrReadOnly]

    def get_queryset(self):
        return Column.objects.filter(
            board__in=accessible_boards_qs(self.request.user)
        ).select_related("board")

    @transaction.atomic
    def perform_update(self, serializer):
        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(serializer.instance.board_id, expected_rev)
        column = serializer.save()
        publish_board_event(
            board_id=locked_board.id,
            event_type="column.updated",
            revision=locked_board.revision,
            resource_id=column.id,
            actor_id=self.request.user.id,
            data={"column": ColumnSerializer(column).data},
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.tasks.exists():
            raise ValidationError({"detail": "Column contains tasks"})
        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(instance.board_id, expected_rev)
        col_id = instance.id
        instance.delete()
        publish_board_event(
            board_id=locked_board.id,
            event_type="column.deleted",
            revision=locked_board.revision,
            resource_id=col_id,
            actor_id=self.request.user.id,
            data={},
        )


class ColumnDetailSpecificApi(RetrieveAPIView):
    serializer_class = ColumnDetailSerializer
    permission_classes = [IsAuthenticated, CanEditBoardContentOrReadOnly]

    def get_queryset(self):
        return (
            Column.objects.filter(board__in=accessible_boards_qs(self.request.user))
            .select_related("board")
            .prefetch_related("tasks")
        )


class ColumnMoveApi(RetrieveUpdateAPIView):
    serializer_class = ColumnMoveSerializer
    permission_classes = [IsAuthenticated, CanEditBoardContentOrReadOnly]

    def get_queryset(self):
        return Column.objects.filter(
            board__in=accessible_boards_qs(self.request.user)
        ).select_related("board")

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        column = self.get_object()
        if not can_edit_board(request.user, column.board):
            raise PermissionDenied("You do not have permission to edit this board")

        expected_rev = extract_expected_revision(request)
        locked_board = lock_and_bump_board(column.board_id, expected_rev)

        column = Column.objects.select_for_update().get(id=column.id)
        old_position = column.position
        new_position = serializer.validated_data["position"]

        column_count = locked_board.columns.count()
        if new_position >= column_count:
            return Response({"details": "Invalid position"}, status=status.HTTP_400_BAD_REQUEST)

        if new_position == old_position:
            return Response({"details": "No Change", "revision": locked_board.revision})

        if new_position < old_position:
            Column.objects.filter(
                board=locked_board,
                position__gte=new_position,
                position__lt=old_position,
            ).update(position=F("position") + 1)
        else:
            Column.objects.filter(
                board=locked_board,
                position__gt=old_position,
                position__lte=new_position,
            ).update(position=F("position") - 1)

        column.position = new_position
        column.save()

        col_positions = list(
            Column.objects.filter(board=locked_board).order_by("position").values("id", "position")
        )
        publish_board_event(
            board_id=locked_board.id,
            event_type="column.moved",
            revision=locked_board.revision,
            resource_id=column.id,
            actor_id=request.user.id,
            data={"column_positions": col_positions},
        )

        return Response({
            "details": "Update Successful",
            "revision": locked_board.revision,
            "column": ColumnSerializer(column).data,
        })
