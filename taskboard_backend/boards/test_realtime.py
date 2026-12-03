from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from knox.models import AuthToken
from rest_framework import status
from rest_framework.test import APIClient

from backend.asgi import application
from boards.models import Board, BoardMember
from columns.models import Column
from tasks.models import Task

User = get_user_model()


class RealtimeBoardSyncTests(TransactionTestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            email="alice@example.com", password="Password123!", first_name="Alice", last_name="A"
        )
        self.bob = User.objects.create_user(
            email="bob@example.com", password="Password123!", first_name="Bob", last_name="B"
        )
        self.viewer = User.objects.create_user(
            email="viewer_rt@example.com", password="Password123!", first_name="View", last_name="V"
        )
        self.outsider = User.objects.create_user(
            email="outsider@example.com", password="Password123!", first_name="Out", last_name="O"
        )

        self.board = Board.objects.create(user=self.alice, name="Realtime Board")
        self.col_1 = Column.objects.create(board=self.board, name="To Do", position=0)
        self.col_2 = Column.objects.create(board=self.board, name="In Progress", position=1)
        self.task_a = Task.objects.create(column=self.col_1, title="Task A", position=0)
        self.task_b = Task.objects.create(column=self.col_1, title="Task B", position=1)

        self.bob_member = BoardMember.objects.create(
            board=self.board, user=self.bob, role="editor"
        )
        self.viewer_member = BoardMember.objects.create(
            board=self.board, user=self.viewer, role="viewer"
        )

        self.alice_token = AuthToken.objects.create(self.alice)[1]
        self.bob_token = AuthToken.objects.create(self.bob)[1]
        self.viewer_token = AuthToken.objects.create(self.viewer)[1]
        self.outsider_token = AuthToken.objects.create(self.outsider)[1]

    def _api(self, token: str) -> APIClient:
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    async def _connect_ws(self, token: str, board_id: int):
        comm = WebsocketCommunicator(
            application, f"/ws/boards/{board_id}/?token={token}"
        )
        connected, _ = await comm.connect()
        return comm, connected

    async def test_scenarios_a_to_e_realtime_events(self):
        alice_ws, a_ok = await self._connect_ws(self.alice_token, self.board.id)
        bob_ws, b_ok = await self._connect_ws(self.bob_token, self.board.id)
        self.assertTrue(a_ok)
        self.assertTrue(b_ok)

        # Drain connection.ready
        ready_a = await alice_ws.receive_json_from()
        ready_b = await bob_ws.receive_json_from()
        self.assertEqual(ready_a["type"], "connection.ready")
        self.assertEqual(ready_b["type"], "connection.ready")

        # SCENARIO A: Alice creates a task -> Bob receives task.created
        res_create = await sync_to_async(
            lambda: self._api(self.alice_token).post(
                "/api/tasks/",
                {"column": self.col_1.id, "title": "New Live Task"},
                format="json",
            )
        )()
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)
        created_task_id = res_create.data["id"]

        ev_bob = await bob_ws.receive_json_from()
        await alice_ws.receive_json_from()
        self.assertEqual(ev_bob["type"], "task.created")
        self.assertEqual(ev_bob["resource_id"], created_task_id)
        self.assertEqual(ev_bob["data"]["task"]["title"], "New Live Task")

        # SCENARIO B: Alice moves task to col_2 -> Bob receives task.moved
        res_move = await sync_to_async(
            lambda: self._api(self.alice_token).patch(
                f"/api/tasks/{created_task_id}/move/",
                {"column": self.col_2.id, "position": 0},
                format="json",
            )
        )()
        self.assertEqual(res_move.status_code, status.HTTP_200_OK)
        ev_move = await bob_ws.receive_json_from()
        await alice_ws.receive_json_from()
        self.assertEqual(ev_move["type"], "task.moved")
        self.assertEqual(ev_move["data"]["task"]["column"], self.col_2.id)

        # SCENARIO C: Bob edits task -> Alice receives task.updated
        res_edit = await sync_to_async(
            lambda: self._api(self.bob_token).patch(
                f"/api/tasks/{created_task_id}/",
                {"title": "Edited by Bob", "description": "Synced description"},
                format="json",
            )
        )()
        self.assertEqual(res_edit.status_code, status.HTTP_200_OK)
        ev_edit = await alice_ws.receive_json_from()
        await bob_ws.receive_json_from()
        self.assertEqual(ev_edit["type"], "task.updated")
        self.assertEqual(ev_edit["data"]["task"]["title"], "Edited by Bob")
        self.assertEqual(ev_edit["data"]["task"]["description"], "Synced description")

        # SCENARIO D: Alice deletes task -> Bob receives task.deleted
        res_del = await sync_to_async(
            lambda: self._api(self.alice_token).delete(f"/api/tasks/{created_task_id}/")
        )()
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)
        ev_del = await bob_ws.receive_json_from()
        await alice_ws.receive_json_from()
        self.assertEqual(ev_del["type"], "task.deleted")
        self.assertEqual(ev_del["resource_id"], created_task_id)

        # SCENARIO E: Alice creates column -> Bob receives column.created
        res_col = await sync_to_async(
            lambda: self._api(self.alice_token).post(
                "/api/columns/",
                {"board": self.board.id, "name": "Done"},
                format="json",
            )
        )()
        self.assertEqual(res_col.status_code, status.HTTP_201_CREATED)
        ev_col = await bob_ws.receive_json_from()
        await alice_ws.receive_json_from()
        self.assertEqual(ev_col["type"], "column.created")
        self.assertEqual(ev_col["data"]["column"]["name"], "Done")

        await alice_ws.disconnect()
        await bob_ws.disconnect()

    def test_scenario_f_and_g_concurrent_moves_and_stale_revision(self):
        alice_api = self._api(self.alice_token)
        bob_api = self._api(self.bob_token)

        initial_rev = self.board.revision

        # SCENARIO F: Alice moves task_a -> col_2, Bob moves task_b -> col_2
        r1 = alice_api.patch(
            f"/api/tasks/{self.task_a.id}/move/",
            {"column": self.col_2.id, "position": 0, "expected_revision": initial_rev},
            format="json",
        )
        self.assertEqual(r1.status_code, status.HTTP_200_OK)

        # SCENARIO G: Bob sends stale expected_revision -> rejected with 409 Conflict
        r_stale = bob_api.patch(
            f"/api/tasks/{self.task_b.id}/move/",
            {"column": self.col_2.id, "position": 0, "expected_revision": initial_rev},
            format="json",
        )
        self.assertEqual(r_stale.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(r_stale.data["code"], "stale_revision")

        # Bob retries with fresh revision -> both tasks preserved with valid positions
        fresh_rev = r1.data["revision"]
        r2 = bob_api.patch(
            f"/api/tasks/{self.task_b.id}/move/",
            {"column": self.col_2.id, "position": 1, "expected_revision": fresh_rev},
            format="json",
        )
        self.assertEqual(r2.status_code, status.HTTP_200_OK)

        col2_tasks = list(Task.objects.filter(column=self.col_2).order_by("position"))
        self.assertEqual([t.id for t in col2_tasks], [self.task_a.id, self.task_b.id])
        self.assertEqual([t.position for t in col2_tasks], [0, 1])

    async def test_scenarios_h_i_j_reconnect_revocation_and_viewer(self):
        # Outsider cannot connect to board WebSocket
        outsider_ws, out_ok = await self._connect_ws(self.outsider_token, self.board.id)
        self.assertFalse(out_ok)

        # SCENARIO J: Viewer receives events but cannot mutate
        viewer_ws, v_ok = await self._connect_ws(self.viewer_token, self.board.id)
        bob_ws, b_ok = await self._connect_ws(self.bob_token, self.board.id)
        self.assertTrue(v_ok)
        self.assertTrue(b_ok)
        await viewer_ws.receive_json_from()
        await bob_ws.receive_json_from()

        res_viewer_mut = await sync_to_async(
            lambda: self._api(self.viewer_token).post(
                "/api/tasks/", {"column": self.col_1.id, "title": "Blocked"}, format="json"
            )
        )()
        self.assertEqual(res_viewer_mut.status_code, status.HTTP_403_FORBIDDEN)

        # SCENARIO H: Bob disconnects, Alice creates a task, Bob reconnects and sees bumped revision
        await bob_ws.disconnect()
        res_task = await sync_to_async(
            lambda: self._api(self.alice_token).post(
                "/api/tasks/", {"column": self.col_1.id, "title": "While Disconnected"}, format="json"
            )
        )()
        self.assertEqual(res_task.status_code, status.HTTP_201_CREATED)

        ev_viewer = await viewer_ws.receive_json_from()
        self.assertEqual(ev_viewer["type"], "task.created")

        bob_ws2, b_ok2 = await self._connect_ws(self.bob_token, self.board.id)
        self.assertTrue(b_ok2)
        ready_bob2 = await bob_ws2.receive_json_from()
        self.assertGreater(ready_bob2["revision"], 1)

        # SCENARIO I: Alice removes Bob -> Bob's WS receives access.revoked and closes
        res_remove = await sync_to_async(
            lambda: self._api(self.alice_token).delete(
                f"/api/boards/{self.board.id}/members/{self.bob_member.id}/"
            )
        )()
        self.assertEqual(res_remove.status_code, status.HTTP_204_NO_CONTENT)

        ev_revoked = await bob_ws2.receive_json_from()
        self.assertEqual(ev_revoked["type"], "access.revoked")
        close_msg = await bob_ws2.receive_output()
        self.assertEqual(close_msg["type"], "websocket.close")
        self.assertEqual(close_msg["code"], 4003)

        # Subsequent reconnect by Bob is rejected
        bob_ws3, b_ok3 = await self._connect_ws(self.bob_token, self.board.id)
        self.assertFalse(b_ok3)

        await viewer_ws.disconnect()
