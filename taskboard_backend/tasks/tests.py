import json

from django.contrib.auth import get_user_model
from knox.models import AuthToken
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from boards.models import Board, BoardMember
from columns.models import Column
from tasks.models import Task
from tasks.rich_text import is_safe_url, validate_and_sanitize_description

User = get_user_model()


class TaskRichTextDescriptionTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="rt_owner@example.com",
            password="Password123!",
            first_name="Owner",
            last_name="User",
        )
        self.editor = User.objects.create_user(
            email="rt_editor@example.com",
            password="Password123!",
            first_name="Editor",
            last_name="User",
        )
        self.viewer = User.objects.create_user(
            email="rt_viewer@example.com",
            password="Password123!",
            first_name="Viewer",
            last_name="User",
        )
        self.board = Board.objects.create(user=self.owner, name="Rich Text Board")
        self.column = Column.objects.create(board=self.board, name="To Do", position=0)
        BoardMember.objects.create(board=self.board, user=self.editor, role="editor")
        BoardMember.objects.create(board=self.board, user=self.viewer, role="viewer")

        self.legacy_task = Task.objects.create(
            column=self.column,
            title="Legacy Plain Task",
            description="Existing plain text\nSecond line",
            position=0,
        )

    def _client_for(self, user) -> APIClient:
        client = APIClient()
        token = AuthToken.objects.create(user)[1]
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def _sample_rich_doc(self) -> str:
        return json.dumps(
            {
                "type": "doc",
                "content": [
                    {
                        "type": "heading",
                        "attrs": {"level": 1},
                        "content": [{"type": "text", "text": "Scope"}],
                    },
                    {
                        "type": "paragraph",
                        "content": [
                            {"type": "text", "text": "Bold", "marks": [{"type": "bold"}]},
                            {"type": "text", "text": " and "},
                            {
                                "type": "text",
                                "text": "link",
                                "marks": [
                                    {"type": "link", "attrs": {"href": "https://kanly.app"}}
                                ],
                            },
                        ],
                    },
                    {
                        "type": "taskList",
                        "content": [
                            {
                                "type": "taskItem",
                                "attrs": {"checked": True},
                                "content": [
                                    {
                                        "type": "paragraph",
                                        "content": [{"type": "text", "text": "Done item"}],
                                    }
                                ],
                            }
                        ],
                    },
                ],
            }
        )

    def test_create_and_retrieve_rich_text_description(self):
        client = self._client_for(self.editor)
        rich_json = self._sample_rich_doc()

        res = client.post(
            "/api/tasks/",
            {"column": self.column.id, "title": "Rich Task", "description": rich_json},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        task_id = res.data["id"]
        get_res = client.get(f"/api/tasks/{task_id}/")
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        parsed = json.loads(get_res.data["description"])
        self.assertEqual(parsed["type"], "doc")
        self.assertEqual(parsed["content"][0]["type"], "heading")
        self.assertEqual(parsed["content"][2]["type"], "taskList")

    def test_update_legacy_plain_text_and_empty_description(self):
        client = self._client_for(self.owner)

        # Legacy plain-text task remains readable as-is
        get_legacy = client.get(f"/api/tasks/{self.legacy_task.id}/")
        self.assertEqual(get_legacy.data["description"], "Existing plain text\nSecond line")

        # Empty Tiptap doc normalizes to empty string
        empty_doc = json.dumps({"type": "doc", "content": [{"type": "paragraph"}]})
        patch_empty = client.patch(
            f"/api/tasks/{self.legacy_task.id}/",
            {"description": empty_doc},
            format="json",
        )
        self.assertEqual(patch_empty.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_empty.data["description"], "")

        # Update with valid rich-text doc
        rich_json = self._sample_rich_doc()
        patch_rich = client.patch(
            f"/api/tasks/{self.legacy_task.id}/",
            {"description": rich_json},
            format="json",
        )
        self.assertEqual(patch_rich.status_code, status.HTTP_200_OK)
        self.assertEqual(json.loads(patch_rich.data["description"])["type"], "doc")

    def test_rejects_unsafe_nodes_marks_and_malicious_links(self):
        client = self._client_for(self.editor)

        # Disallowed node type (e.g., script / iframe)
        bad_node = json.dumps(
            {
                "type": "doc",
                "content": [{"type": "script", "content": [{"type": "text", "text": "alert(1)"}]}],
            }
        )
        res_node = client.post(
            "/api/tasks/",
            {"column": self.column.id, "title": "Bad Node", "description": bad_node},
            format="json",
        )
        self.assertEqual(res_node.status_code, status.HTTP_400_BAD_REQUEST)

        # Malicious javascript: link
        bad_link = json.dumps(
            {
                "type": "doc",
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {
                                "type": "text",
                                "text": "Click",
                                "marks": [
                                    {"type": "link", "attrs": {"href": "javascript:alert(1)"}}
                                ],
                            }
                        ],
                    }
                ],
            }
        )
        res_link = client.post(
            "/api/tasks/",
            {"column": self.column.id, "title": "Bad Link", "description": bad_link},
            format="json",
        )
        self.assertEqual(res_link.status_code, status.HTTP_400_BAD_REQUEST)

        # Viewer still forbidden
        viewer_client = self._client_for(self.viewer)
        res_viewer = viewer_client.patch(
            f"/api/tasks/{self.legacy_task.id}/",
            {"description": self._sample_rich_doc()},
            format="json",
        )
        self.assertEqual(res_viewer.status_code, status.HTTP_403_FORBIDDEN)

    def test_url_scheme_and_sanitizer_unit_checks(self):
        self.assertTrue(is_safe_url("https://example.com/path"))
        self.assertTrue(is_safe_url("http://localhost:5173"))
        self.assertTrue(is_safe_url("mailto:team@kanly.app"))
        self.assertTrue(is_safe_url("/boards/1"))
        self.assertFalse(is_safe_url("javascript:alert(1)"))
        self.assertFalse(is_safe_url("data:text/html,<script>alert(1)</script>"))
        self.assertFalse(is_safe_url("vbscript:msgbox(1)"))
        self.assertFalse(is_safe_url("//evil.example.com"))
        self.assertEqual(validate_and_sanitize_description("   "), "")
        self.assertEqual(validate_and_sanitize_description("Plain text"), "Plain text")

    def test_size_nesting_and_checklist_structure_limits(self):
        from rest_framework.exceptions import ValidationError
        from tasks.rich_text import MAX_DESCRIPTION_CHARS, MAX_NESTING_DEPTH

        with self.assertRaises(ValidationError):
            validate_and_sanitize_description("x" * (MAX_DESCRIPTION_CHARS + 1))

        # Excessive nesting depth
        node = {"type": "paragraph", "content": [{"type": "text", "text": "deep"}]}
        for _ in range(MAX_NESTING_DEPTH + 2):
            node = {"type": "blockquote", "content": [node]}
        with self.assertRaises(ValidationError):
            validate_and_sanitize_description(json.dumps({"type": "doc", "content": [node]}))

        # Invalid checklist child node
        bad_checklist = json.dumps(
            {
                "type": "doc",
                "content": [{"type": "taskList", "content": [{"type": "paragraph"}]}],
            }
        )
        with self.assertRaises(ValidationError):
            validate_and_sanitize_description(bad_checklist)

        # Invalid taskItem checked type
        bad_checked = json.dumps(
            {
                "type": "doc",
                "content": [
                    {
                        "type": "taskList",
                        "content": [{"type": "taskItem", "attrs": {"checked": "yes"}}],
                    }
                ],
            }
        )
        with self.assertRaises(ValidationError):
            validate_and_sanitize_description(bad_checked)


class TaskCompletionTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="comp-owner@example.com",
            password="Password123!",
            first_name="Comp",
            last_name="Owner",
        )
        self.editor = User.objects.create_user(
            email="comp-editor@example.com",
            password="Password123!",
            first_name="Comp",
            last_name="Editor",
        )
        self.viewer = User.objects.create_user(
            email="comp-viewer@example.com",
            password="Password123!",
            first_name="Comp",
            last_name="Viewer",
        )
        self.outsider = User.objects.create_user(
            email="comp-outsider@example.com",
            password="Password123!",
            first_name="Comp",
            last_name="Outsider",
        )
        self.board = Board.objects.create(user=self.owner, name="Completion Board")
        BoardMember.objects.create(board=self.board, user=self.editor, role="editor")
        BoardMember.objects.create(board=self.board, user=self.viewer, role="viewer")
        self.column = Column.objects.create(board=self.board, name="To Do", position=0)

        self.t0 = Task.objects.create(column=self.column, title="Task 0", position=0)
        self.t1 = Task.objects.create(column=self.column, title="Task 1", position=1)
        self.t2 = Task.objects.create(column=self.column, title="Task 2", position=2)

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_complete_and_restore_task_ordering_and_idempotency(self):
        client = self._client_for(self.owner)

        # Complete t0 -> moves to bottom (position 2), t1 -> 0, t2 -> 1
        res = client.post(f"/api/tasks/{self.t0.id}/complete/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["task"]["is_completed"])
        self.assertIsNotNone(res.data["task"]["completed_at"])
        self.assertEqual(res.data["task"]["position"], 2)

        self.t1.refresh_from_db()
        self.t2.refresh_from_db()
        self.assertEqual(self.t1.position, 0)
        self.assertEqual(self.t2.position, 1)

        # Idempotent repeat complete
        res_repeat = client.post(f"/api/tasks/{self.t0.id}/complete/")
        self.assertEqual(res_repeat.status_code, status.HTTP_200_OK)
        self.assertEqual(res_repeat.data["details"], "Already completed")
        self.assertEqual(res_repeat.data["task"]["position"], 2)

        # Restore t0 -> placed after active tasks (still position 2 since t1, t2 are active)
        res_restore = client.post(f"/api/tasks/{self.t0.id}/restore/")
        self.assertEqual(res_restore.status_code, status.HTTP_200_OK)
        self.assertFalse(res_restore.data["task"]["is_completed"])
        self.assertIsNone(res_restore.data["task"]["completed_at"])

        # Idempotent repeat restore
        res_restore_repeat = client.post(f"/api/tasks/{self.t0.id}/restore/")
        self.assertEqual(res_restore_repeat.status_code, status.HTTP_200_OK)
        self.assertEqual(res_restore_repeat.data["details"], "Already active")

    def test_permissions_for_complete_restore_and_listing(self):
        # Unauthenticated
        anon = APIClient()
        self.assertEqual(anon.post(f"/api/tasks/{self.t0.id}/complete/").status_code, status.HTTP_401_UNAUTHORIZED)

        # Viewer & outsider cannot complete or restore
        for user in (self.viewer, self.outsider):
            c = self._client_for(user)
            self.assertEqual(c.post(f"/api/tasks/{self.t0.id}/complete/").status_code, status.HTTP_403_FORBIDDEN)
            self.assertEqual(c.post(f"/api/tasks/{self.t0.id}/restore/").status_code, status.HTTP_403_FORBIDDEN)

        # Editor can complete and restore
        editor_client = self._client_for(self.editor)
        self.assertEqual(editor_client.post(f"/api/tasks/{self.t0.id}/complete/").status_code, status.HTTP_200_OK)

        # Outsider cannot see completed task in /api/tasks/
        outsider_client = self._client_for(self.outsider)
        outsider_tasks = outsider_client.get("/api/tasks/").data
        self.assertEqual(len(outsider_tasks), 0)

        # Viewer can see completed task in /api/tasks/
        viewer_client = self._client_for(self.viewer)
        viewer_tasks = viewer_client.get("/api/tasks/").data
        self.assertEqual(len(viewer_tasks), 3)


class TaskReminderAndNotificationTests(APITestCase):
    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone

        self.now = timezone.now()
        self.future_due = (self.now + timedelta(days=3)).replace(hour=12, minute=0, second=0, microsecond=0)
        self.later_due = (self.now + timedelta(days=5)).replace(hour=12, minute=0, second=0, microsecond=0)
        self.past_due = (self.now - timedelta(days=2)).replace(hour=12, minute=0, second=0, microsecond=0)

        self.owner = User.objects.create_user(
            email="rem-owner@example.com", password="Password123!", first_name="Rem", last_name="Owner"
        )
        self.editor = User.objects.create_user(
            email="rem-editor@example.com", password="Password123!", first_name="Rem", last_name="Editor"
        )
        self.viewer = User.objects.create_user(
            email="rem-viewer@example.com", password="Password123!", first_name="Rem", last_name="Viewer"
        )
        self.board = Board.objects.create(user=self.owner, name="Reminder Board")
        BoardMember.objects.create(board=self.board, user=self.editor, role="editor")
        BoardMember.objects.create(board=self.board, user=self.viewer, role="viewer")
        self.column = Column.objects.create(board=self.board, name="To Do", position=0)

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_reminder_lifecycle_and_dispatch_idempotency(self):
        from tasks.models import Notification, TaskReminder
        from tasks.reminders import dispatch_due_reminders

        client = self._client_for(self.owner)
        res = client.post(
            "/api/tasks/",
            {"column": self.column.id, "title": "Due Task", "due_date": self.future_due.isoformat()},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        task_id = res.data["id"]

        rem = TaskReminder.objects.get(task_id=task_id)
        self.assertEqual(rem.status, "pending")
        self.assertEqual(rem.remind_at.hour, 9)

        # Update due_date -> updates remind_at
        client.patch(f"/api/tasks/{task_id}/", {"due_date": self.later_due.isoformat()}, format="json")
        rem.refresh_from_db()
        self.assertEqual(rem.remind_at.date(), self.later_due.date())

        # Complete task -> cancels pending reminder
        client.post(f"/api/tasks/{task_id}/complete/")
        rem.refresh_from_db()
        self.assertEqual(rem.status, "cancelled")

        # Restore task with future due_date -> reschedules pending reminder
        client.post(f"/api/tasks/{task_id}/restore/")
        rem.refresh_from_db()
        self.assertEqual(rem.status, "pending")

        # Dispatch at remind_at -> notifies owner & editor only (not viewer), and is idempotent
        sent = dispatch_due_reminders(now=rem.remind_at)
        self.assertEqual(sent, 1)
        self.assertEqual(Notification.objects.filter(user=self.owner, notification_type="due_reminder").count(), 1)
        self.assertEqual(Notification.objects.filter(user=self.editor, notification_type="due_reminder").count(), 1)
        self.assertEqual(Notification.objects.filter(user=self.viewer).count(), 0)

        # Second dispatch does not duplicate
        self.assertEqual(dispatch_due_reminders(now=rem.remind_at), 0)
        self.assertEqual(Notification.objects.filter(notification_type="due_reminder").count(), 2)

        # Notification API & mark-read
        notif_res = client.get("/api/tasks/notifications/")
        self.assertEqual(notif_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(notif_res.data), 1)
        notif_id = notif_res.data[0]["id"]

        # Viewer cannot mark owner's notification read
        viewer_client = self._client_for(self.viewer)
        self.assertEqual(
            viewer_client.post(f"/api/tasks/notifications/{notif_id}/read/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Owner marks read
        read_res = client.post(f"/api/tasks/notifications/{notif_id}/read/")
        self.assertEqual(read_res.status_code, status.HTTP_200_OK)
        self.assertTrue(read_res.data["is_read"])

    def test_restore_past_due_does_not_schedule_reminder(self):
        from tasks.models import TaskReminder

        client = self._client_for(self.owner)
        task = Task.objects.create(column=self.column, title="Past Due", due_date=self.past_due, is_completed=True)
        client.post(f"/api/tasks/{task.id}/restore/")
        self.assertFalse(TaskReminder.objects.filter(task=task, status="pending").exists())


class BoardLabelTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="lbl-owner@example.com", password="Password123!", first_name="Lbl", last_name="Owner"
        )
        self.editor = User.objects.create_user(
            email="lbl-editor@example.com", password="Password123!", first_name="Lbl", last_name="Editor"
        )
        self.viewer = User.objects.create_user(
            email="lbl-viewer@example.com", password="Password123!", first_name="Lbl", last_name="Viewer"
        )
        self.outsider = User.objects.create_user(
            email="lbl-outsider@example.com", password="Password123!", first_name="Lbl", last_name="Outsider"
        )
        self.board = Board.objects.create(user=self.owner, name="Label Board")
        self.other_board = Board.objects.create(user=self.outsider, name="Other Board")
        BoardMember.objects.create(board=self.board, user=self.editor, role="editor")
        BoardMember.objects.create(board=self.board, user=self.viewer, role="viewer")
        self.column = Column.objects.create(board=self.board, name="To Do", position=0)
        self.task = Task.objects.create(column=self.column, title="Labeled Task", position=0)

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_label_crud_permissions_and_validation(self):
        from boards.models import Label

        owner_client = self._client_for(self.owner)
        editor_client = self._client_for(self.editor)
        viewer_client = self._client_for(self.viewer)
        outsider_client = self._client_for(self.outsider)

        # Owner & editor can create
        res1 = owner_client.post(
            f"/api/boards/{self.board.id}/labels/",
            {"name": "Backend", "color": "#536B4F"},
            format="json",
        )
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        lbl_id = res1.data["id"]

        res2 = editor_client.post(
            f"/api/boards/{self.board.id}/labels/",
            {"name": "Urgent", "color": "#8F3838"},
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)

        # Case-insensitive duplicate rejected
        dup_res = owner_client.post(
            f"/api/boards/{self.board.id}/labels/",
            {"name": "backend", "color": "#829777"},
            format="json",
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Arbitrary hex color rejected
        bad_color = owner_client.post(
            f"/api/boards/{self.board.id}/labels/",
            {"name": "Neon", "color": "#FF00FF"},
            format="json",
        )
        self.assertEqual(bad_color.status_code, status.HTTP_400_BAD_REQUEST)

        # Viewer can list, cannot create/edit/delete
        self.assertEqual(viewer_client.get(f"/api/boards/{self.board.id}/labels/").status_code, status.HTTP_200_OK)
        self.assertEqual(
            viewer_client.post(
                f"/api/boards/{self.board.id}/labels/", {"name": "V", "color": "#536B4F"}, format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            viewer_client.patch(
                f"/api/boards/{self.board.id}/labels/{lbl_id}/", {"name": "X"}, format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Outsider has no access
        self.assertEqual(
            outsider_client.get(f"/api/boards/{self.board.id}/labels/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Assign label to task; cross-board label rejected
        foreign_lbl = Label.objects.create(board=self.other_board, name="Foreign", color="#536B4F")
        bad_assign = owner_client.patch(
            f"/api/tasks/{self.task.id}/",
            {"label_ids": [foreign_lbl.id]},
            format="json",
        )
        self.assertEqual(bad_assign.status_code, status.HTTP_400_BAD_REQUEST)

        good_assign = owner_client.patch(
            f"/api/tasks/{self.task.id}/",
            {"label_ids": [lbl_id]},
            format="json",
        )
        self.assertEqual(good_assign.status_code, status.HTTP_200_OK)
        self.assertEqual(len(good_assign.data["labels"]), 1)

        # Deleting label unlinks from task without deleting task
        del_res = editor_client.delete(f"/api/boards/{self.board.id}/labels/{lbl_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.task.refresh_from_db()
        self.assertEqual(self.task.labels.count(), 0)


class TaskCommentTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="cmt-owner@example.com", password="Password123!", first_name="Cmt", last_name="Owner"
        )
        self.editor = User.objects.create_user(
            email="cmt-editor@example.com", password="Password123!", first_name="Cmt", last_name="Editor"
        )
        self.viewer = User.objects.create_user(
            email="cmt-viewer@example.com", password="Password123!", first_name="Cmt", last_name="Viewer"
        )
        self.outsider = User.objects.create_user(
            email="cmt-outsider@example.com", password="Password123!", first_name="Cmt", last_name="Outsider"
        )
        self.board = Board.objects.create(user=self.owner, name="Comment Board")
        BoardMember.objects.create(board=self.board, user=self.editor, role="editor")
        BoardMember.objects.create(board=self.board, user=self.viewer, role="viewer")
        self.column = Column.objects.create(board=self.board, name="To Do", position=0)
        self.task = Task.objects.create(column=self.column, title="Task 1", position=0)
        self.other_task = Task.objects.create(column=self.column, title="Task 2", position=1)

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_comment_crud_permissions_moderation_and_cascade(self):
        from tasks.models import TaskComment

        owner_client = self._client_for(self.owner)
        editor_client = self._client_for(self.editor)
        viewer_client = self._client_for(self.viewer)
        outsider_client = self._client_for(self.outsider)

        # Validation: empty & >5000 chars rejected
        self.assertEqual(
            owner_client.post(f"/api/tasks/{self.task.id}/comments/", {"body": "   "}, format="json").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            owner_client.post(
                f"/api/tasks/{self.task.id}/comments/", {"body": "a" * 5001}, format="json"
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Editor creates comment
        res = editor_client.post(
            f"/api/tasks/{self.task.id}/comments/", {"body": "  Hello world  "}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["body"], "Hello world")
        cmt_id = res.data["id"]

        # Viewer can read, cannot create/edit/delete
        self.assertEqual(viewer_client.get(f"/api/tasks/{self.task.id}/comments/").status_code, status.HTTP_200_OK)
        self.assertEqual(
            viewer_client.post(f"/api/tasks/{self.task.id}/comments/", {"body": "Hi"}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Outsider has no access
        self.assertEqual(
            outsider_client.get(f"/api/tasks/{self.task.id}/comments/").status_code, status.HTTP_403_FORBIDDEN
        )

        # Cross-task access returns 404
        self.assertEqual(
            owner_client.get(f"/api/tasks/{self.other_task.id}/comments/{cmt_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # Owner cannot edit editor's comment, but can delete it for moderation
        self.assertEqual(
            owner_client.patch(
                f"/api/tasks/{self.task.id}/comments/{cmt_id}/", {"body": "Hacked"}, format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            owner_client.delete(f"/api/tasks/{self.task.id}/comments/{cmt_id}/").status_code,
            status.HTTP_204_NO_CONTENT,
        )

        # Cascade delete when task is deleted
        TaskComment.objects.create(task=self.task, author=self.owner, body="Cascade me")
        self.task.delete()
        self.assertEqual(TaskComment.objects.count(), 0)


class TaskActivityTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="act-owner@example.com", password="Password123!", first_name="Act", last_name="Owner"
        )
        self.viewer = User.objects.create_user(
            email="act-viewer@example.com", password="Password123!", first_name="Act", last_name="Viewer"
        )
        self.outsider = User.objects.create_user(
            email="act-outsider@example.com", password="Password123!", first_name="Act", last_name="Outsider"
        )
        self.board = Board.objects.create(user=self.owner, name="Activity Board")
        BoardMember.objects.create(board=self.board, user=self.viewer, role="viewer")
        self.col1 = Column.objects.create(board=self.board, name="To Do", position=0)
        self.col2 = Column.objects.create(board=self.board, name="Done", position=1)

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_activity_recording_permissions_and_immutability(self):
        owner_client = self._client_for(self.owner)
        viewer_client = self._client_for(self.viewer)
        outsider_client = self._client_for(self.outsider)

        # Create task -> task.created
        res = owner_client.post(
            "/api/tasks/", {"column": self.col1.id, "title": "Init"}, format="json"
        )
        task_id = res.data["id"]

        # Update title & priority (no-op description) -> only 2 activities
        owner_client.patch(
            f"/api/tasks/{task_id}/", {"title": "Updated", "priority": "high"}, format="json"
        )

        # Move to col2 -> task.moved
        owner_client.patch(
            f"/api/tasks/{task_id}/move/", {"column": self.col2.id, "position": 0}, format="json"
        )

        # Complete & restore -> task.completed, task.restored
        owner_client.post(f"/api/tasks/{task_id}/complete/")
        owner_client.post(f"/api/tasks/{task_id}/restore/")

        # Viewer can read newest-first; outsider gets 403
        act_res = viewer_client.get(f"/api/tasks/{task_id}/activity/")
        self.assertEqual(act_res.status_code, status.HTTP_200_OK)
        actions = [a["action"] for a in act_res.data]
        self.assertIn("task.restored", actions)
        self.assertIn("task.created", actions)
        self.assertIn("task.title_changed", actions)
        self.assertIn("task.priority_changed", actions)
        self.assertIn("task.moved", actions)
        self.assertIn("task.completed", actions)

        self.assertEqual(
            outsider_client.get(f"/api/tasks/{task_id}/activity/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Immutable: POST rejected with 405
        self.assertEqual(
            owner_client.post(f"/api/tasks/{task_id}/activity/", {"action": "fake"}, format="json").status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )


class ActivityNotificationTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="an-owner@example.com", password="Password123!", first_name="An", last_name="Owner"
        )
        self.editor = User.objects.create_user(
            email="an-editor@example.com", password="Password123!", first_name="An", last_name="Editor"
        )
        self.viewer = User.objects.create_user(
            email="an-viewer@example.com", password="Password123!", first_name="An", last_name="Viewer"
        )
        self.outsider = User.objects.create_user(
            email="an-outsider@example.com", password="Password123!", first_name="An", last_name="Outsider"
        )
        self.board = Board.objects.create(user=self.owner, name="Notif Board")
        BoardMember.objects.create(board=self.board, user=self.editor, role="editor")
        BoardMember.objects.create(board=self.board, user=self.viewer, role="viewer")
        self.col1 = Column.objects.create(board=self.board, name="To Do", position=0)
        self.col2 = Column.objects.create(board=self.board, name="Done", position=1)
        self.task = Task.objects.create(column=self.col1, title="Notif Task", position=0)

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_activity_notifications_recipients_and_no_op_exclusion(self):
        from tasks.models import Notification

        owner_client = self._client_for(self.owner)
        editor_client = self._client_for(self.editor)

        # Editor comments -> owner notified, editor (actor) & viewer excluded
        editor_client.post(f"/api/tasks/{self.task.id}/comments/", {"body": "Ping"}, format="json")
        self.assertEqual(
            Notification.objects.filter(user=self.owner, notification_type="comment_created").count(), 1
        )
        self.assertEqual(Notification.objects.filter(user=self.editor).count(), 0)
        self.assertEqual(Notification.objects.filter(user=self.viewer).count(), 0)
        self.assertEqual(Notification.objects.filter(user=self.outsider).count(), 0)

        # Owner moves task to col2 -> editor notified, owner excluded
        owner_client.patch(
            f"/api/tasks/{self.task.id}/move/", {"column": self.col2.id, "position": 0}, format="json"
        )
        self.assertEqual(
            Notification.objects.filter(user=self.editor, notification_type="task_moved").count(), 1
        )

        # No-op move (same column, same position) -> no notification
        owner_client.patch(
            f"/api/tasks/{self.task.id}/move/", {"column": self.col2.id, "position": 0}, format="json"
        )
        self.assertEqual(Notification.objects.filter(notification_type="task_moved").count(), 1)

        # Owner completes task -> editor notified; repeat complete -> no duplicate
        owner_client.post(f"/api/tasks/{self.task.id}/complete/")
        owner_client.post(f"/api/tasks/{self.task.id}/complete/")
        self.assertEqual(
            Notification.objects.filter(user=self.editor, notification_type="task_completed").count(), 1
        )


class TaskAssignmentTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="asg-owner@example.com", password="Password123!", first_name="Asg", last_name="Owner"
        )
        self.editor = User.objects.create_user(
            email="asg-editor@example.com", password="Password123!", first_name="Asg", last_name="Editor"
        )
        self.viewer = User.objects.create_user(
            email="asg-viewer@example.com", password="Password123!", first_name="Asg", last_name="Viewer"
        )
        self.outsider = User.objects.create_user(
            email="asg-outsider@example.com", password="Password123!", first_name="Asg", last_name="Outsider"
        )
        self.board = Board.objects.create(user=self.owner, name="Assign Board")
        self.other_board = Board.objects.create(user=self.editor, name="Other Assign Board")
        self.editor_member = BoardMember.objects.create(board=self.board, user=self.editor, role="editor")
        BoardMember.objects.create(board=self.board, user=self.viewer, role="viewer")
        self.col = Column.objects.create(board=self.board, name="To Do", position=0)
        self.other_col = Column.objects.create(board=self.other_board, name="To Do", position=0)

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_assignment_permissions_notifications_activity_and_member_removal(self):
        from tasks.models import Notification, TaskActivity

        owner_client = self._client_for(self.owner)
        viewer_client = self._client_for(self.viewer)

        # Create task with duplicate self-assign + spoofed created_by -> deduped, created_by=owner, no notification
        res = owner_client.post(
            "/api/tasks/",
            {
                "column": self.col.id,
                "title": "Assigned Task",
                "assignee_ids": [self.owner.id, self.owner.id],
                "created_by": self.editor.id,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["created_by"], self.owner.id)
        self.assertEqual(res.data["assignee_ids"], [self.owner.id])
        self.assertEqual(Notification.objects.filter(notification_type="task_assigned").count(), 0)
        task_id = res.data["id"]

        # Reject viewer & outsider assignees
        self.assertEqual(
            owner_client.patch(
                f"/api/tasks/{task_id}/", {"assignee_ids": [self.viewer.id]}, format="json"
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            owner_client.patch(
                f"/api/tasks/{task_id}/", {"assignee_ids": [self.outsider.id]}, format="json"
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Viewer cannot assign
        self.assertEqual(
            viewer_client.patch(
                f"/api/tasks/{task_id}/", {"assignee_ids": [self.owner.id]}, format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Partial update without assignee_ids preserves existing assignees
        owner_client.patch(f"/api/tasks/{task_id}/", {"title": "Renamed"}, format="json")
        self.assertEqual(list(Task.objects.get(id=task_id).assignees.values_list("id", flat=True)), [self.owner.id])

        # Add editor alongside owner -> notifies only editor, records activity
        upd = owner_client.patch(
            f"/api/tasks/{task_id}/", {"assignee_ids": [self.owner.id, self.editor.id]}, format="json"
        )
        self.assertEqual(upd.status_code, status.HTTP_200_OK)
        self.assertEqual(set(upd.data["assignee_ids"]), {self.owner.id, self.editor.id})
        self.assertEqual(Notification.objects.filter(user=self.editor, notification_type="task_assigned").count(), 1)
        self.assertEqual(Notification.objects.filter(user=self.owner, notification_type="task_assigned").count(), 0)
        self.assertEqual(TaskActivity.objects.filter(task_id=task_id, action="task.assignee_changed").count(), 1)

        # No-op reassign -> no duplicate notification or activity
        owner_client.patch(
            f"/api/tasks/{task_id}/", {"assignee_ids": [self.owner.id, self.editor.id]}, format="json"
        )
        self.assertEqual(Notification.objects.filter(user=self.editor, notification_type="task_assigned").count(), 1)
        self.assertEqual(TaskActivity.objects.filter(task_id=task_id, action="task.assignee_changed").count(), 1)

        # Other board task assigned to editor stays intact when editor is removed from self.board; owner remains on task_id
        other_task = Task.objects.create(column=self.other_col, title="Other")
        other_task.assignees.add(self.editor)
        owner_client.delete(f"/api/boards/{self.board.id}/members/{self.editor_member.id}/")
        self.assertEqual(list(Task.objects.get(id=task_id).assignees.values_list("id", flat=True)), [self.owner.id])
        self.assertEqual(list(other_task.assignees.values_list("id", flat=True)), [self.editor.id])

        # Empty array clears all assignees
        clear_res = owner_client.patch(f"/api/tasks/{task_id}/", {"assignee_ids": []}, format="json")
        self.assertEqual(clear_res.status_code, status.HTTP_200_OK)
        self.assertEqual(clear_res.data["assignee_ids"], [])


class BoardInvitationNotificationTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="inv-owner@example.com", password="Password123!", first_name="Inv", last_name="Owner"
        )
        self.editor = User.objects.create_user(
            email="inv-editor@example.com", password="Password123!", first_name="Inv", last_name="Editor"
        )
        self.invitee = User.objects.create_user(
            email="inv-user@example.com", password="Password123!", first_name="Inv", last_name="User"
        )
        self.outsider = User.objects.create_user(
            email="inv-outsider@example.com", password="Password123!", first_name="Inv", last_name="Outsider"
        )
        self.board = Board.objects.create(user=self.owner, name="Invite Board")
        BoardMember.objects.create(board=self.board, user=self.editor, role="editor")

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_owner_only_invitation_and_notification(self):
        from tasks.models import Notification

        owner_client = self._client_for(self.owner)
        editor_client = self._client_for(self.editor)
        outsider_client = self._client_for(self.outsider)

        # Editor and outsider cannot invite
        self.assertEqual(
            editor_client.post(
                f"/api/boards/{self.board.id}/members/",
                {"members": [{"user": self.invitee.id, "role": "viewer"}]},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            outsider_client.post(
                f"/api/boards/{self.board.id}/members/",
                {"members": [{"user": self.invitee.id, "role": "viewer"}]},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Owner invites invitee -> creates board_invitation notification for invitee only
        res = owner_client.post(
            f"/api/boards/{self.board.id}/members/",
            {"members": [{"user": self.invitee.id, "role": "editor"}]},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Notification.objects.filter(user=self.invitee, notification_type="board_invitation").count(), 1
        )
        self.assertEqual(Notification.objects.filter(user=self.owner).count(), 0)
        self.assertEqual(Notification.objects.filter(user=self.editor).count(), 0)

        # Invitee can read their notification via API (task is null)
        invitee_client = self._client_for(self.invitee)
        notif_res = invitee_client.get("/api/tasks/notifications/")
        self.assertEqual(notif_res.status_code, status.HTTP_200_OK)
        self.assertEqual(notif_res.data[0]["notification_type"], "board_invitation")
        self.assertIsNone(notif_res.data[0]["task"])


class CommentMentionTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="mnt-owner@example.com", password="Password123!", first_name="Mnt", last_name="Owner"
        )
        self.editor = User.objects.create_user(
            email="mnt-editor@example.com", password="Password123!", first_name="Mnt", last_name="Editor"
        )
        self.outsider = User.objects.create_user(
            email="mnt-outsider@example.com", password="Password123!", first_name="Mnt", last_name="Outsider"
        )
        self.board = Board.objects.create(user=self.owner, name="Mention Board")
        BoardMember.objects.create(board=self.board, user=self.editor, role="editor")
        self.col = Column.objects.create(board=self.board, name="To Do", position=0)
        self.task = Task.objects.create(column=self.col, title="Mention Task", position=0)

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_mention_notifies_board_member_only_and_excludes_self_and_outsider(self):
        from tasks.models import Notification

        owner_client = self._client_for(self.owner)
        res = owner_client.post(
            f"/api/tasks/{self.task.id}/comments/",
            {"body": f"Hey @{self.editor.email} @{self.owner.email} @{self.outsider.email}"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Notification.objects.filter(user=self.editor, notification_type="mention").count(), 1)
        self.assertEqual(Notification.objects.filter(user=self.owner, notification_type="mention").count(), 0)
        self.assertEqual(Notification.objects.filter(user=self.outsider).count(), 0)

        # Outsider mention token rejected with 400
        bad_res = owner_client.post(
            f"/api/tasks/{self.task.id}/comments/",
            {"body": f"Hi @[Mnt Outsider](user:{self.outsider.id})"},
            format="json",
        )
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Self-mention token stripped to ordinary text; editor notified; no self-notification
        res2 = owner_client.post(
            f"/api/tasks/{self.task.id}/comments/",
            {"body": f"Hi @[Mnt Owner](user:{self.owner.id}) @[Mnt Editor](user:{self.editor.id})"},
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        self.assertNotIn(f"(user:{self.owner.id})", res2.data["body"])
        self.assertIn(f"@[Mnt Editor](user:{self.editor.id})", res2.data["body"])
        self.assertEqual(Notification.objects.filter(user=self.owner, notification_type="mention").count(), 0)
        self.assertEqual(Notification.objects.filter(user=self.editor, notification_type="mention").count(), 2)


class TaskAttachmentTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="att-owner@example.com", password="Password123!", first_name="Att", last_name="Owner"
        )
        self.viewer = User.objects.create_user(
            email="att-viewer@example.com", password="Password123!", first_name="Att", last_name="Viewer"
        )
        self.outsider = User.objects.create_user(
            email="att-outsider@example.com", password="Password123!", first_name="Att", last_name="Outsider"
        )
        self.board = Board.objects.create(user=self.owner, name="Attachment Board")
        BoardMember.objects.create(board=self.board, user=self.viewer, role="viewer")
        self.col = Column.objects.create(board=self.board, name="To Do", position=0)
        self.task = Task.objects.create(column=self.col, title="Attachment Task", position=0)

    def _client_for(self, user):
        client = APIClient()
        _, token = AuthToken.objects.create(user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def test_attachment_upload_download_delete_permissions_and_validation(self):
        import shutil
        import tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        from tasks.models import TaskActivity

        tmp_media = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=tmp_media):
                owner_client = self._client_for(self.owner)
                viewer_client = self._client_for(self.viewer)
                outsider_client = self._client_for(self.outsider)

                # Disallowed extension rejected
                bad_file = SimpleUploadedFile("evil.exe", b"mz", content_type="application/octet-stream")
                self.assertEqual(
                    owner_client.post(
                        f"/api/tasks/{self.task.id}/attachments/", {"file": bad_file}, format="multipart"
                    ).status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

                # Viewer cannot upload
                good_file = SimpleUploadedFile("notes.txt", b"hello world", content_type="text/plain")
                self.assertEqual(
                    viewer_client.post(
                        f"/api/tasks/{self.task.id}/attachments/", {"file": good_file}, format="multipart"
                    ).status_code,
                    status.HTTP_403_FORBIDDEN,
                )

                # Owner uploads -> 201, activity recorded
                good_file2 = SimpleUploadedFile("notes.txt", b"hello world", content_type="text/plain")
                res = owner_client.post(
                    f"/api/tasks/{self.task.id}/attachments/", {"file": good_file2}, format="multipart"
                )
                self.assertEqual(res.status_code, status.HTTP_201_CREATED)
                att_id = res.data["id"]
                self.assertEqual(res.data["original_filename"], "notes.txt")
                self.assertNotIn("file", res.data)
                self.assertNotIn("file_url", res.data)
                self.assertEqual(res.data["download_path"], f"/api/tasks/{self.task.id}/attachments/{att_id}/download/")
                self.assertTrue(TaskActivity.objects.filter(task=self.task, action="attachment.added").exists())

                # Public /media/ URL is not served
                self.assertEqual(
                    owner_client.get("/media/task_attachments/2026/12/notes.txt").status_code,
                    status.HTTP_404_NOT_FOUND,
                )

                # Viewer can list & download; outsider gets 403
                self.assertEqual(
                    viewer_client.get(f"/api/tasks/{self.task.id}/attachments/").status_code, status.HTTP_200_OK
                )
                dl = viewer_client.get(f"/api/tasks/{self.task.id}/attachments/{att_id}/download/")
                self.assertEqual(dl.status_code, status.HTTP_200_OK)
                self.assertEqual(dl["X-Content-Type-Options"], "nosniff")
                self.assertEqual(b"".join(dl.streaming_content), b"hello world")
                self.assertEqual(
                    outsider_client.get(f"/api/tasks/{self.task.id}/attachments/").status_code,
                    status.HTTP_403_FORBIDDEN,
                )

                # Viewer cannot delete; owner deletes -> 204
                self.assertEqual(
                    viewer_client.delete(f"/api/tasks/{self.task.id}/attachments/{att_id}/").status_code,
                    status.HTTP_403_FORBIDDEN,
                )
                self.assertEqual(
                    owner_client.delete(f"/api/tasks/{self.task.id}/attachments/{att_id}/").status_code,
                    status.HTTP_204_NO_CONTENT,
                )
                self.assertTrue(TaskActivity.objects.filter(task=self.task, action="attachment.removed").exists())
        finally:
            shutil.rmtree(tmp_media, ignore_errors=True)
