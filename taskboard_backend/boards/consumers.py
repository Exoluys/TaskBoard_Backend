from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from boards.models import Board
from boards.permissions import can_view_board
from boards.realtime import board_group_name, user_board_group_name


@database_sync_to_async
def _check_board_access(user, board_id: int) -> int | None:
    if not user or not user.is_authenticated:
        return None
    board = Board.objects.filter(id=board_id).first()
    if not board or not can_view_board(user, board):
        return None
    return board.revision


class BoardConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.board_id = int(self.scope["url_route"]["kwargs"]["board_id"])
        self.user = self.scope.get("user")
        self.board_group = board_group_name(self.board_id)
        self.user_group = None

        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return

        revision = await _check_board_access(self.user, self.board_id)
        if revision is None:
            await self.close(code=4003)
            return

        self.user_group = user_board_group_name(self.board_id, self.user.id)
        await self.channel_layer.group_add(self.board_group, self.channel_name)
        await self.channel_layer.group_add(self.user_group, self.channel_name)
        await self.accept()

        await self.send_json({
            "type": "connection.ready",
            "board_id": self.board_id,
            "revision": revision,
        })

    async def disconnect(self, close_code):
        if hasattr(self, "board_group"):
            await self.channel_layer.group_discard(self.board_group, self.channel_name)
        if getattr(self, "user_group", None):
            await self.channel_layer.group_discard(self.user_group, self.channel_name)

    async def board_event(self, event):
        payload = event["payload"]
        if payload.get("type") == "member.removed":
            removed_ids = (payload.get("data") or {}).get("user_ids", [])
            if self.user.id in removed_ids:
                return
        await self.send_json(payload)

    async def access_revoked(self, event):
        await self.send_json({
            "type": "access.revoked",
            "board_id": self.board_id,
        })
        await self.channel_layer.group_discard(self.board_group, self.channel_name)
        await self.close(code=4003)
