from rest_framework import serializers

from boards.models import Board, BoardMember
from boards.permissions import get_user_board_role
from columns.column_seralizers import ColumnDetailSerializer


class BoardSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Board
        fields = [
            "id",
            "name",
            "revision",
            "role",
            "is_owner",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "revision",
            "role",
            "is_owner",
            "created_at",
            "updated_at",
        ]

    def get_role(self, obj):
        request = self.context.get("request")
        if not request:
            return None
        return get_user_board_role(request.user, obj)

    def get_is_owner(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return obj.user_id == request.user.id


class BoardDetailSerializer(serializers.ModelSerializer):
    columns = ColumnDetailSerializer(many=True, read_only=True)
    role = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Board
        fields = [
            "id",
            "name",
            "revision",
            "role",
            "is_owner",
            "created_at",
            "updated_at",
            "columns",
        ]

    def get_role(self, obj):
        request = self.context.get("request")
        if not request:
            return None
        return get_user_board_role(request.user, obj)

    def get_is_owner(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return obj.user_id == request.user.id


class BoardMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = BoardMember
        fields = [
            "id",
            "user",
            "role"
        ]


class BoardMembersSerializer(serializers.Serializer):
    members = BoardMemberSerializer(many=True)
