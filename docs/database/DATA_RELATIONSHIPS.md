# Data Relationships

> **Purpose:** Entity-relationship model, ownership hierarchy, and cascade behaviors.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
  CustomUser ||--o{ Board : "owns (boards)"
  CustomUser ||--o{ BoardMember : "collaborates"
  Board ||--o{ BoardMember : "has (members)"
  Board ||--o{ Column : "contains (columns)"
  Column ||--o{ Task : "contains (tasks)"
```

---

## 2. Ownership & Cascade Rules

- **`CustomUser` -> `Board` (`CASCADE`):** Deleting a user deletes all boards they own, which cascades to `BoardMember`, `Column`, and `Task`.
- **`Board` -> `BoardMember` (`CASCADE`):** A user cannot be added as a `BoardMember` on a board they already own (enforced in `BoardMemberApi.perform_create`, not at the DB level).
- **`Board` -> `Column` (`CASCADE`):** Deleting a board deletes all its columns and tasks.
- **`Column` -> `Task` (`CASCADE`):** At the API level, `ColumnDetailApi.perform_destroy` blocks deleting a non-empty column (`instance.tasks.exists()` -> `400 Bad Request`).
