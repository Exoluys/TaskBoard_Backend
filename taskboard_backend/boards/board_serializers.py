from rest_framework import serializers

from boards.models import Board, BoardMember, Label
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


class LabelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Label
        fields = ["id", "board", "name", "color", "created_at", "updated_at"]
        read_only_fields = ["id", "board", "created_at", "updated_at"]

    def validate_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Label name cannot be blank.")
        return cleaned

    def validate(self, attrs):
        board = self.context.get("board") or (self.instance.board if self.instance else None)
        name = attrs.get("name")
        if board is not None and name is not None:
            qs = Label.objects.filter(board=board, name__iexact=name)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({"name": "A label with this name already exists on this board."})
        return attrs


class BoardDetailSerializer(serializers.ModelSerializer):
    columns = ColumnDetailSerializer(many=True, read_only=True)
    labels = LabelSerializer(many=True, read_only=True)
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
            "labels",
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
