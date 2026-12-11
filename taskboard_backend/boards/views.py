from django.db import IntegrityError, transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import ListCreateAPIView, RetrieveAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from boards.board_serializers import (
    BoardDetailSerializer,
    BoardMemberSerializer,
    BoardMembersSerializer,
    BoardSerializer,
    LabelSerializer,
)
from boards.models import Board, BoardMember, Label
from boards.permissions import (
    IsBoardOwnerOrReadOnly,
    accessible_boards_qs,
    can_edit_board,
    can_manage_board,
    can_view_board,
)
from boards.realtime import (
    extract_expected_revision,
    lock_and_bump_board,
    publish_board_event,
    revoke_user_board_subscription,
)


def _user_boards_qs(user):
    return accessible_boards_qs(user).prefetch_related(
        Prefetch(
            "members",
            queryset=BoardMember.objects.filter(user=user),
            to_attr="_user_memberships",
        )
    )


class BoardListCreateApi(ListCreateAPIView):
    serializer_class = BoardSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return _user_boards_qs(self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class BoardDetailApi(RetrieveUpdateDestroyAPIView):
    serializer_class = BoardSerializer
    permission_classes = [IsAuthenticated, IsBoardOwnerOrReadOnly]

    def get_queryset(self):
        return _user_boards_qs(self.request.user)

    @transaction.atomic
    def perform_update(self, serializer):
        expected_rev = extract_expected_revision(self.request)
        board = lock_and_bump_board(serializer.instance.id, expected_rev)
        updated = serializer.save(revision=board.revision)
        publish_board_event(
            board_id=updated.id,
            event_type="board.updated",
            revision=updated.revision,
            resource_id=updated.id,
            actor_id=self.request.user.id,
            data={"name": updated.name, "revision": updated.revision},
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        board_id = instance.id
        revision = instance.revision + 1
        instance.delete()
        publish_board_event(
            board_id=board_id,
            event_type="board.deleted",
            revision=revision,
            resource_id=board_id,
            actor_id=self.request.user.id,
            data={},
        )


class BoardDetailSpecificApi(RetrieveAPIView):
    serializer_class = BoardDetailSerializer
    permission_classes = [IsAuthenticated, IsBoardOwnerOrReadOnly]

    def get_queryset(self):
        return _user_boards_qs(self.request.user).prefetch_related(
            "labels",
            "members__user",
            "columns__tasks__labels",
            "columns__tasks__assignees",
        )


class BoardMemberApi(ListCreateAPIView):
    serializer_class = BoardMembersSerializer
    permission_classes = [IsAuthenticated]

    def _get_owned_board(self) -> Board:
        board = get_object_or_404(Board, id=self.kwargs["board"])
        if not can_manage_board(self.request.user, board):
            raise PermissionDenied("You do not own this board")
        return board

    def get_queryset(self):
        board = self._get_owned_board()
        return BoardMember.objects.filter(board=board)

    def get_serializer_class(self):
        if self.request.method == "GET":
            return BoardMemberSerializer
        return BoardMembersSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        members = serializer.validated_data["members"]
        board = self._get_owned_board()
        locked_board = lock_and_bump_board(board.id)

        seen = set()
        members_to_create = []
        for member in members:
            user = member["user"]

            if user.id == locked_board.user_id:
                raise serializers.ValidationError("Board owner cannot be added as a member")

            if user.id in seen:
                raise serializers.ValidationError("User already added")
            seen.add(user.id)

            members_to_create.append(
                BoardMember(
                    board=locked_board,
                    user=user,
                    role=member["role"],
                )
            )

        try:
            created = BoardMember.objects.bulk_create(members_to_create)
        except IntegrityError:
            raise serializers.ValidationError("One or more users are already members of this board")

        from tasks.activity import _user_display
        from tasks.models import Notification

        inviter_name = _user_display(self.request.user) or self.request.user.email
        invited_notifs = [
            Notification(
                user_id=m.user_id,
                actor=self.request.user,
                task=None,
                board=locked_board,
                notification_type=Notification.TYPE_BOARD_INVITATION,
                message=f'{inviter_name} invited you to join "{locked_board.name}".'[:255],
            )
            for m in created
            if m.user_id != self.request.user.id
        ]
        if invited_notifs:
            Notification.objects.bulk_create(invited_notifs)

        publish_board_event(
            board_id=locked_board.id,
            event_type="member.added",
            revision=locked_board.revision,
            actor_id=self.request.user.id,
            data={"members": [{"id": m.id, "user": m.user_id, "role": m.role} for m in created]},
        )

    @transaction.atomic
    def patch(self, req, *args, **kwargs):
        serializer = self.get_serializer(data=req.data)
        serializer.is_valid(raise_exception=True)

        board = self._get_owned_board()
        locked_board = lock_and_bump_board(board.id)

        new_members = serializer.validated_data["members"]
        user_ids = [member["user"].id for member in new_members]

        members = BoardMember.objects.filter(board=locked_board, user__in=user_ids)
        board_members = {member.user_id: member for member in members}

        members_to_update = []
        for new_member in new_members:
            existing_member = board_members.get(new_member["user"].id)
            if existing_member is None:
                raise serializers.ValidationError("User is not a member of this board")
            existing_member.role = new_member["role"]
            members_to_update.append(existing_member)

        BoardMember.objects.bulk_update(members_to_update, ["role"])
        publish_board_event(
            board_id=locked_board.id,
            event_type="member.role_changed",
            revision=locked_board.revision,
            actor_id=req.user.id,
            data={
                "members": [
                    {"id": m.id, "user": m.user_id, "role": m.role} for m in members_to_update
                ]
            },
        )
        return Response({"details": "Update Successful"})

    @transaction.atomic
    def delete(self, req, *args, **kwargs):
        serializer = self.get_serializer(data=req.data)
        serializer.is_valid(raise_exception=True)

        board = self._get_owned_board()
        locked_board = lock_and_bump_board(board.id)

        new_members = serializer.validated_data["members"]
        user_ids = [member["user"].id for member in new_members]

        BoardMember.objects.filter(board=locked_board, user__in=user_ids).delete()
        for uid in user_ids:
            revoke_user_board_subscription(locked_board.id, uid)
        publish_board_event(
            board_id=locked_board.id,
            event_type="member.removed",
            revision=locked_board.revision,
            actor_id=req.user.id,
            data={"user_ids": user_ids},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class BoardMemberDetailApi(RetrieveUpdateDestroyAPIView):
    serializer_class = BoardMemberSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        board = get_object_or_404(Board, id=self.kwargs["board"])
        if not can_manage_board(self.request.user, board):
            raise PermissionDenied("You do not own this board")
        return BoardMember.objects.filter(board=board)

    @transaction.atomic
    def perform_update(self, serializer):
        locked_board = lock_and_bump_board(serializer.instance.board_id)
        updated = serializer.save()
        publish_board_event(
            board_id=locked_board.id,
            event_type="member.role_changed",
            revision=locked_board.revision,
            resource_id=updated.id,
            actor_id=self.request.user.id,
            data={"members": [{"id": updated.id, "user": updated.user_id, "role": updated.role}]},
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        board_id = instance.board_id
        removed_user_id = instance.user_id
        member_id = instance.id
        locked_board = lock_and_bump_board(board_id)
        from tasks.activity import _user_display, record_task_activity
        from tasks.models import Task

        affected_tasks = list(
            Task.objects.filter(column__board_id=board_id, assignees__id=removed_user_id)
        )
        removed_name = _user_display(instance.user)
        for t in affected_tasks:
            t.assignees.remove(removed_user_id)
            record_task_activity(
                t,
                self.request.user,
                "task.assignee_changed",
                {"added": [], "removed": [{"id": removed_user_id, "name": removed_name}]},
            )
        instance.delete()
        revoke_user_board_subscription(board_id, removed_user_id)
        publish_board_event(
            board_id=board_id,
            event_type="member.removed",
            revision=locked_board.revision,
            resource_id=member_id,
            actor_id=self.request.user.id,
            data={"user_ids": [removed_user_id]},
        )


class BoardLabelListCreateApi(ListCreateAPIView):
    serializer_class = LabelSerializer
    permission_classes = [IsAuthenticated]

    def _get_board(self):
        board = get_object_or_404(Board, id=self.kwargs["board"])
        return board

    def get_queryset(self):
        board = self._get_board()
        if not can_view_board(self.request.user, board):
            raise PermissionDenied("You do not have access to this board")
        return Label.objects.filter(board=board)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["board"] = self._get_board()
        return ctx

    @transaction.atomic
    def perform_create(self, serializer):
        board = self._get_board()
        if not can_edit_board(self.request.user, board):
            raise PermissionDenied("You do not have permission to manage labels on this board")

        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(board.id, expected_rev)
        label = serializer.save(board=board)
        publish_board_event(
            board_id=locked_board.id,
            event_type="label.created",
            revision=locked_board.revision,
            resource_id=label.id,
            actor_id=self.request.user.id,
            data={"label": LabelSerializer(label).data},
        )


class BoardLabelDetailApi(RetrieveUpdateDestroyAPIView):
    serializer_class = LabelSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        board = get_object_or_404(Board, id=self.kwargs["board"])
        if not can_view_board(self.request.user, board):
            raise PermissionDenied("You do not have access to this board")
        return Label.objects.filter(board=board)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["board"] = get_object_or_404(Board, id=self.kwargs["board"])
        return ctx

    @transaction.atomic
    def perform_update(self, serializer):
        board = serializer.instance.board
        if not can_edit_board(self.request.user, board):
            raise PermissionDenied("You do not have permission to manage labels on this board")

        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(board.id, expected_rev)
        label = serializer.save()
        publish_board_event(
            board_id=locked_board.id,
            event_type="label.updated",
            revision=locked_board.revision,
            resource_id=label.id,
            actor_id=self.request.user.id,
            data={"label": LabelSerializer(label).data},
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        board = instance.board
        if not can_edit_board(self.request.user, board):
            raise PermissionDenied("You do not have permission to manage labels on this board")

        expected_rev = extract_expected_revision(self.request)
        locked_board = lock_and_bump_board(board.id, expected_rev)
        label_id = instance.id
        instance.delete()
        publish_board_event(
            board_id=locked_board.id,
            event_type="label.deleted",
            revision=locked_board.revision,
            resource_id=label_id,
            actor_id=self.request.user.id,
            data={"label_id": label_id},
        )
