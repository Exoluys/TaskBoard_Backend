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
    assignable_members = serializers.SerializerMethodField()
    mentionable_members = serializers.SerializerMethodField()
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
            "assignable_members",
            "mentionable_members",
            "columns",
        ]

    def get_assignable_members(self, obj):
        owner = obj.user
        result = [
            {
                "id": owner.id,
                "email": owner.email,
                "first_name": owner.first_name,
                "last_name": owner.last_name,
                "role": "owner",
            }
        ]
        for m in obj.members.all():
            if m.role == "editor":
                result.append(
                    {
                        "id": m.user.id,
                        "email": m.user.email,
                        "first_name": m.user.first_name,
                        "last_name": m.user.last_name,
                        "role": "editor",
                    }
                )
        return result

    def get_mentionable_members(self, obj):
        owner = obj.user
        result = [
            {
                "id": owner.id,
                "email": owner.email,
                "first_name": owner.first_name,
                "last_name": owner.last_name,
                "role": "owner",
            }
        ]
        for m in obj.members.all():
            result.append(
                {
                    "id": m.user.id,
                    "email": m.user.email,
                    "first_name": m.user.first_name,
                    "last_name": m.user.last_name,
                    "role": m.role,
                }
            )
        return result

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
