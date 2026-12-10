from django.db import models
from django.db.models.functions import Lower

from backend import settings


class Board(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="boards"
    )
    name = models.CharField(max_length=225)
    revision = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class BoardMember(models.Model):
    ROLE_CHOICES = [
        ("editor", "Editor"),
        ("viewer", "Viewer")
    ]

    board = models.ForeignKey(
        Board,
        on_delete=models.CASCADE,
        related_name="members"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default="viewer"
    )


    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["board", "user"],
                name="unique_board_member"
            )
        ]


class Label(models.Model):
    PALETTE = [
        ("#536B4F", "Forest"),
        ("#829777", "Sage"),
        ("#7A5C28", "Amber"),
        ("#944A24", "Terracotta"),
        ("#8F3838", "Crimson"),
        ("#4A6572", "Slate"),
    ]

    board = models.ForeignKey(
        Board,
        on_delete=models.CASCADE,
        related_name="labels",
    )
    name = models.CharField(max_length=40)
    color = models.CharField(max_length=7, choices=PALETTE, default="#536B4F")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "board",
                name="unique_board_label_name_ci",
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.board_id})"
