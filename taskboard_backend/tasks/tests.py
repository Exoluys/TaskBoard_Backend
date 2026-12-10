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
