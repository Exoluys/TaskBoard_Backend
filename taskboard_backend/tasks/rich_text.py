import json
from urllib.parse import urlparse

from rest_framework import serializers

MAX_DESCRIPTION_CHARS = 50_000
MAX_NESTING_DEPTH = 20

ALLOWED_BLOCK_NODES = {
    "doc",
    "paragraph",
    "heading",
    "bulletList",
    "orderedList",
    "listItem",
    "taskList",
    "taskItem",
    "blockquote",
}
ALLOWED_INLINE_NODES = {"text", "hardBreak"}
ALLOWED_MARKS = {"bold", "italic", "underline", "strike", "code", "link"}
ALLOWED_URL_SCHEMES = {"http", "https", "mailto"}


def is_safe_url(raw_url: str) -> bool:
    """Allow only http, https, mailto, or safe relative (/ or #) URLs."""
    if not isinstance(raw_url, str):
        return False
    cleaned = "".join(ch for ch in raw_url if ord(ch) >= 32).strip()
    if not cleaned:
        return False
    if cleaned.startswith(("/", "#")):
        return not cleaned.startswith("//")
    parsed = urlparse(cleaned)
    return parsed.scheme.lower() in ALLOWED_URL_SCHEMES and bool(parsed.netloc or parsed.path)


def _sanitize_marks(marks: object) -> list[dict]:
    if marks is None:
        return []
    if not isinstance(marks, list):
        raise serializers.ValidationError("Invalid marks format in description.")

    sanitized: list[dict] = []
    for mark in marks:
        if not isinstance(mark, dict):
            raise serializers.ValidationError("Invalid mark entry in description.")
        mark_type = mark.get("type")
        if mark_type not in ALLOWED_MARKS:
            raise serializers.ValidationError(f"Unsupported formatting mark: {mark_type}")

        if mark_type == "link":
            attrs = mark.get("attrs") or {}
            if not isinstance(attrs, dict):
                raise serializers.ValidationError("Invalid link attributes.")
            href = attrs.get("href", "")
            if not is_safe_url(href):
                raise serializers.ValidationError("Unsafe or invalid link URL.")
            sanitized.append(
                {
                    "type": "link",
                    "attrs": {
                        "href": href.strip(),
                        "target": "_blank",
                        "rel": "noopener noreferrer nofollow",
                    },
                }
            )
        else:
            sanitized.append({"type": mark_type})
    return sanitized


def _sanitize_node(node: object, depth: int = 0) -> dict:
    if depth > MAX_NESTING_DEPTH:
        raise serializers.ValidationError("Description nesting exceeds maximum allowed depth.")
    if not isinstance(node, dict):
        raise serializers.ValidationError("Invalid node in description.")

    node_type = node.get("type")
    if node_type not in ALLOWED_BLOCK_NODES and node_type not in ALLOWED_INLINE_NODES:
        raise serializers.ValidationError(f"Unsupported content node: {node_type}")

    if node_type == "text":
        text = node.get("text")
        if not isinstance(text, str):
            raise serializers.ValidationError("Text node must contain a string.")
        out: dict = {"type": "text", "text": text}
        marks = _sanitize_marks(node.get("marks"))
        if marks:
            out["marks"] = marks
        return out

    if node_type == "hardBreak":
        return {"type": "hardBreak"}

    out = {"type": node_type}

    if node_type == "heading":
        attrs = node.get("attrs") or {}
        level = attrs.get("level") if isinstance(attrs, dict) else None
        if level not in (1, 2):
            raise serializers.ValidationError("Heading level must be 1 or 2.")
        out["attrs"] = {"level": level}
    elif node_type == "orderedList":
        attrs = node.get("attrs") or {}
        start = attrs.get("start", 1) if isinstance(attrs, dict) else 1
        if isinstance(start, bool) or not isinstance(start, int) or start < 1:
            start = 1
        out["attrs"] = {"start": start}
    elif node_type == "taskItem":
        attrs = node.get("attrs") or {}
        if not isinstance(attrs, dict):
            raise serializers.ValidationError("Invalid taskItem attributes.")
        checked = attrs.get("checked", False)
        if not isinstance(checked, bool):
            raise serializers.ValidationError("taskItem 'checked' attribute must be a boolean.")
        out["attrs"] = {"checked": checked}

    content = node.get("content")
    if content is not None:
        if not isinstance(content, list):
            raise serializers.ValidationError("Node content must be a list.")
        children = [_sanitize_node(child, depth + 1) for child in content]

        if node_type == "taskList" and any(c["type"] != "taskItem" for c in children):
            raise serializers.ValidationError("taskList may only contain taskItem nodes.")
        if node_type in ("bulletList", "orderedList") and any(
            c["type"] != "listItem" for c in children
        ):
            raise serializers.ValidationError(f"{node_type} may only contain listItem nodes.")
        if node_type == "doc" and any(c["type"] in ALLOWED_INLINE_NODES for c in children):
            raise serializers.ValidationError("doc root may only contain block nodes.")

        out["content"] = children

    return out


def _has_meaningful_content(node: dict) -> bool:
    if node.get("type") == "text":
        return bool(node.get("text", "").strip())
    if node.get("type") == "taskItem":
        return True
    for child in node.get("content") or []:
        if _has_meaningful_content(child):
            return True
    return False


def validate_and_sanitize_description(value: str) -> str:
    """Validate and sanitize Tiptap JSON descriptions while preserving plain text."""
    if len(value) > MAX_DESCRIPTION_CHARS:
        raise serializers.ValidationError(
            f"Description exceeds maximum length of {MAX_DESCRIPTION_CHARS} characters."
        )

    if not value or not value.strip():
        return ""

    stripped = value.lstrip()
    if stripped.startswith("{"):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return value

        if isinstance(parsed, dict) and "type" in parsed:
            if parsed.get("type") != "doc":
                raise serializers.ValidationError("Rich-text description root must be a 'doc' node.")
            sanitized = _sanitize_node(parsed, depth=0)
            if not _has_meaningful_content(sanitized):
                return ""
            return json.dumps(sanitized, separators=(",", ":"))

    return value
