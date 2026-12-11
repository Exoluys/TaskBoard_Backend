from tasks.models import Task, TaskActivity


def record_task_activity(task: Task, actor, action: str, metadata: dict | None = None) -> TaskActivity:
    """Create an immutable activity log entry inside the caller's transaction."""
    return TaskActivity.objects.create(
        task=task,
        actor=actor,
        action=action,
        metadata=metadata or {},
    )


def _user_display(user) -> str | None:
    if not user:
        return None
    full = f"{user.first_name} {user.last_name}".strip()
    return full or user.email


def snapshot_task_state(task: Task) -> dict:
    """Capture minimal comparable fields before a task update."""
    return {
        "title": task.title,
        "description": task.description,
        "priority": task.priority,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "assignees": {u.id: _user_display(u) for u in task.assignees.all()},
        "labels": sorted(task.labels.values_list("name", flat=True)),
    }


def diff_and_record_task_updates(old_state: dict, task: Task, actor) -> None:
    """Record only actual field changes without storing full description bodies."""
    if task.title != old_state["title"]:
        record_task_activity(
            task,
            actor,
            "task.title_changed",
            {"from": old_state["title"], "to": task.title},
        )

    if task.description != old_state["description"]:
        record_task_activity(task, actor, "task.description_changed")

    if task.priority != old_state["priority"]:
        record_task_activity(
            task,
            actor,
            "task.priority_changed",
            {"from": old_state["priority"], "to": task.priority},
        )

    new_due = task.due_date.isoformat() if task.due_date else None
    if new_due != old_state["due_date"]:
        record_task_activity(
            task,
            actor,
            "task.due_date_changed",
            {"from": old_state["due_date"], "to": new_due},
        )

    new_assignees = {u.id: _user_display(u) for u in task.assignees.all()}
    if new_assignees != old_state["assignees"]:
        added = [{"id": uid, "name": name} for uid, name in new_assignees.items() if uid not in old_state["assignees"]]
        removed = [{"id": uid, "name": name} for uid, name in old_state["assignees"].items() if uid not in new_assignees]
        if added or removed:
            record_task_activity(
                task,
                actor,
                "task.assignee_changed",
                {"added": added, "removed": removed},
            )

    new_labels = sorted(task.labels.values_list("name", flat=True))
    if new_labels != old_state["labels"]:
        added = [n for n in new_labels if n not in old_state["labels"]]
        removed = [n for n in old_state["labels"] if n not in new_labels]
        record_task_activity(
            task,
            actor,
            "task.labels_changed",
            {"added": added, "removed": removed},
        )
