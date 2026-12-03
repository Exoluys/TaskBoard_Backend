from django.contrib.auth import get_user_model
from knox.models import AuthToken
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from boards.models import Board, BoardMember
from columns.models import Column
from tasks.models import Task

User = get_user_model()


class SharedBoardRBACTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@example.com",
            password="Password123!",
            first_name="Owner",
            last_name="User",
        )
        self.editor = User.objects.create_user(
            email="editor@example.com",
            password="Password123!",
            first_name="Editor",
            last_name="User",
        )
        self.viewer = User.objects.create_user(
            email="viewer@example.com",
            password="Password123!",
            first_name="Viewer",
            last_name="User",
        )
        self.stranger = User.objects.create_user(
            email="stranger@example.com",
            password="Password123!",
            first_name="Stranger",
            last_name="User",
        )

        self.board = Board.objects.create(user=self.owner, name="Shared Roadmap")
        self.col_todo = Column.objects.create(board=self.board, name="To Do", position=0)
        self.col_doing = Column.objects.create(board=self.board, name="Doing", position=1)
        self.col_empty = Column.objects.create(board=self.board, name="Empty", position=2)

        self.task_1 = Task.objects.create(
            column=self.col_todo, title="Task 1", position=0, priority="medium"
        )
        self.task_2 = Task.objects.create(
            column=self.col_todo, title="Task 2", position=1, priority="high"
        )

        self.editor_member = BoardMember.objects.create(
            board=self.board, user=self.editor, role="editor"
        )
        self.viewer_member = BoardMember.objects.create(
            board=self.board, user=self.viewer, role="viewer"
        )

        # Secondary board owned by stranger (for cross-board isolation checks)
        self.other_board = Board.objects.create(user=self.stranger, name="Private Board")
        self.other_col = Column.objects.create(board=self.other_board, name="Private Col", position=0)
        self.other_member = BoardMember.objects.create(
            board=self.other_board, user=self.viewer, role="viewer"
        )

    def _client_for(self, user) -> APIClient:
        client = APIClient()
        if user is not None:
            token = AuthToken.objects.create(user)[1]
            client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    # A. Board visibility & L. Unauthenticated access
    def test_unauthenticated_access_rejected(self):
        anon = self._client_for(None)
        self.assertEqual(anon.get("/api/boards/").status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            anon.get(f"/api/boards/{self.board.id}/details/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(anon.get("/api/columns/").status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(anon.get("/api/tasks/").status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            anon.get(f"/api/boards/{self.board.id}/members/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_board_list_visibility_and_roles(self):
        # Owner sees own board with role="owner"
        res_owner = self._client_for(self.owner).get("/api/boards/")
        self.assertEqual(res_owner.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_owner.data), 1)
        self.assertEqual(res_owner.data[0]["id"], self.board.id)
        self.assertEqual(res_owner.data[0]["role"], "owner")
        self.assertTrue(res_owner.data[0]["is_owner"])

        # Editor sees shared board with role="editor"
        res_editor = self._client_for(self.editor).get("/api/boards/")
        self.assertEqual(res_editor.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_editor.data), 1)
        self.assertEqual(res_editor.data[0]["id"], self.board.id)
        self.assertEqual(res_editor.data[0]["role"], "editor")
        self.assertFalse(res_editor.data[0]["is_owner"])

        # Viewer sees both shared boards with role="viewer"
        res_viewer = self._client_for(self.viewer).get("/api/boards/")
        self.assertEqual(res_viewer.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_viewer.data), 2)
        roles_by_id = {b["id"]: b["role"] for b in res_viewer.data}
        self.assertEqual(roles_by_id[self.board.id], "viewer")
        self.assertEqual(roles_by_id[self.other_board.id], "viewer")

        # Stranger does not see owner's board
        res_stranger = self._client_for(self.stranger).get("/api/boards/")
        self.assertEqual(res_stranger.status_code, status.HTTP_200_OK)
        self.assertEqual([b["id"] for b in res_stranger.data], [self.other_board.id])

    # B. Board detail access & C. Nested columns and tasks
    def test_board_details_nested_access(self):
        for user, expected_role in [
            (self.owner, "owner"),
            (self.editor, "editor"),
            (self.viewer, "viewer"),
        ]:
            res = self._client_for(user).get(f"/api/boards/{self.board.id}/details/")
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            self.assertEqual(res.data["role"], expected_role)
            self.assertEqual(len(res.data["columns"]), 3)
            self.assertEqual(len(res.data["columns"][0]["tasks"]), 2)

        # Stranger gets 404
        res_stranger = self._client_for(self.stranger).get(f"/api/boards/{self.board.id}/details/")
        self.assertEqual(res_stranger.status_code, status.HTTP_404_NOT_FOUND)

    # D. Owner permissions
    def test_owner_can_update_and_delete_board(self):
        owner_client = self._client_for(self.owner)
        res_patch = owner_client.patch(
            f"/api/boards/{self.board.id}/", {"name": "Renamed Roadmap"}, format="json"
        )
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_patch.data["name"], "Renamed Roadmap")

        temp_board = Board.objects.create(user=self.owner, name="Temp")
        res_del = owner_client.delete(f"/api/boards/{temp_board.id}/")
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)

    # E. Editor permissions
    def test_editor_can_edit_columns_and_tasks_but_not_board_or_members(self):
        client = self._client_for(self.editor)

        # Cannot rename or delete board
        self.assertEqual(
            client.patch(f"/api/boards/{self.board.id}/", {"name": "Hack"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.delete(f"/api/boards/{self.board.id}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Cannot manage members
        self.assertEqual(
            client.get(f"/api/boards/{self.board.id}/members/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.post(
                f"/api/boards/{self.board.id}/members/",
                {"members": [{"user": self.stranger.id, "role": "viewer"}]},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Can create, rename, and delete empty column
        col_res = client.post(
            "/api/columns/", {"board": self.board.id, "name": "Review"}, format="json"
        )
        self.assertEqual(col_res.status_code, status.HTTP_201_CREATED)
        new_col_id = col_res.data["id"]

        self.assertEqual(
            client.patch(f"/api/columns/{new_col_id}/", {"name": "QA"}, format="json").status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            client.delete(f"/api/columns/{new_col_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )

        # Can create, update, and delete task
        task_res = client.post(
            "/api/tasks/",
            {"column": self.col_doing.id, "title": "Editor Task", "priority": "high"},
            format="json",
        )
        self.assertEqual(task_res.status_code, status.HTTP_201_CREATED)
        new_task_id = task_res.data["id"]

        self.assertEqual(
            client.patch(
                f"/api/tasks/{new_task_id}/", {"title": "Updated Editor Task"}, format="json"
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            client.delete(f"/api/tasks/{new_task_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )

    # F. Viewer permissions
    def test_viewer_is_strictly_read_only(self):
        client = self._client_for(self.viewer)

        # Can read
        self.assertEqual(client.get(f"/api/boards/{self.board.id}/").status_code, status.HTTP_200_OK)
        self.assertEqual(client.get(f"/api/columns/{self.col_todo.id}/").status_code, status.HTTP_200_OK)
        self.assertEqual(client.get(f"/api/tasks/{self.task_1.id}/").status_code, status.HTTP_200_OK)

        # Cannot write board, columns, tasks, or members
        self.assertEqual(
            client.patch(f"/api/boards/{self.board.id}/", {"name": "X"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.post("/api/columns/", {"board": self.board.id, "name": "X"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.patch(f"/api/columns/{self.col_todo.id}/", {"name": "X"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.patch(f"/api/columns/{self.col_todo.id}/move/", {"position": 1}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.delete(f"/api/columns/{self.col_empty.id}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.post("/api/tasks/", {"column": self.col_todo.id, "title": "X"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.patch(f"/api/tasks/{self.task_1.id}/", {"title": "X"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.patch(
                f"/api/tasks/{self.task_1.id}/move/",
                {"column": self.col_doing.id, "position": 0},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.delete(f"/api/tasks/{self.task_1.id}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            client.get(f"/api/boards/{self.board.id}/members/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    # G. Member management & K. Membership revocation
    def test_member_management_and_revocation(self):
        owner_client = self._client_for(self.owner)

        # Cannot add owner as member
        res_self = owner_client.post(
            f"/api/boards/{self.board.id}/members/",
            {"members": [{"user": self.owner.id, "role": "editor"}]},
            format="json",
        )
        self.assertEqual(res_self.status_code, status.HTTP_400_BAD_REQUEST)

        # Cannot add duplicate member
        res_dup = owner_client.post(
            f"/api/boards/{self.board.id}/members/",
            {"members": [{"user": self.editor.id, "role": "viewer"}]},
            format="json",
        )
        self.assertEqual(res_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Cannot manipulate a member belonging to another board
        res_cross = owner_client.delete(
            f"/api/boards/{self.board.id}/members/{self.other_member.id}/"
        )
        self.assertEqual(res_cross.status_code, status.HTTP_404_NOT_FOUND)

        # Owner updates viewer -> editor
        res_promote = owner_client.patch(
            f"/api/boards/{self.board.id}/members/{self.viewer_member.id}/",
            {"role": "editor"},
            format="json",
        )
        self.assertEqual(res_promote.status_code, status.HTTP_200_OK)
        self.assertEqual(res_promote.data["role"], "editor")

        # Owner removes editor -> immediate revocation
        res_remove = owner_client.delete(
            f"/api/boards/{self.board.id}/members/{self.editor_member.id}/"
        )
        self.assertEqual(res_remove.status_code, status.HTTP_204_NO_CONTENT)

        editor_client = self._client_for(self.editor)
        self.assertEqual(editor_client.get("/api/boards/").data, [])
        self.assertEqual(
            editor_client.get(f"/api/boards/{self.board.id}/details/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            editor_client.get(f"/api/tasks/{self.task_1.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

    # H. Task movement, I. Column movement, & J. Cross-board prevention
    def test_task_and_column_movement_and_cross_board_guard(self):
        editor_client = self._client_for(self.editor)

        # Same-column task reorder: move task_2 (pos 1) -> pos 0
        res_same = editor_client.patch(
            f"/api/tasks/{self.task_2.id}/move/",
            {"column": self.col_todo.id, "position": 0},
            format="json",
        )
        self.assertEqual(res_same.status_code, status.HTTP_200_OK)
        self.task_1.refresh_from_db()
        self.task_2.refresh_from_db()
        self.assertEqual(self.task_2.position, 0)
        self.assertEqual(self.task_1.position, 1)

        # Cross-column task move: move task_2 -> col_doing (pos 0)
        res_cross_col = editor_client.patch(
            f"/api/tasks/{self.task_2.id}/move/",
            {"column": self.col_doing.id, "position": 0},
            format="json",
        )
        self.assertEqual(res_cross_col.status_code, status.HTTP_200_OK)
        self.task_1.refresh_from_db()
        self.task_2.refresh_from_db()
        self.assertEqual(self.task_2.column_id, self.col_doing.id)
        self.assertEqual(self.task_2.position, 0)
        self.assertEqual(self.task_1.position, 0)

        # Column move: move col_empty (pos 2) -> pos 0
        res_col_move = editor_client.patch(
            f"/api/columns/{self.col_empty.id}/move/",
            {"position": 0},
            format="json",
        )
        self.assertEqual(res_col_move.status_code, status.HTTP_200_OK)
        self.col_empty.refresh_from_db()
        self.assertEqual(self.col_empty.position, 0)

        # Cross-board move prevention: editor cannot move task into stranger's board column
        res_cross_board = editor_client.patch(
            f"/api/tasks/{self.task_2.id}/move/",
            {"column": self.other_col.id, "position": 0},
            format="json",
        )
        self.assertEqual(res_cross_board.status_code, status.HTTP_403_FORBIDDEN)
