# FactWise Team Project Planner

A Django-based team project planner implementing the `UserBase`, `TeamBase`, and `ProjectBoardBase` interfaces for managing users, teams, project boards, and tasks.

## Architecture & Design Decisions
* **Framework**: Built with Django. The core business logic lives in `planner/services/` (`UserManager`, `TeamManager`, `ProjectBoardManager`), extending the provided abstract base classes directly with JSON-string input/output contracts.
* **Persistence (`db/db.sqlite3`)**: Uses Django's local SQLite file stored inside the `db/` directory. This satisfies local file storage while providing ACID transactions, indexed lookups, and database-level uniqueness constraints without exposing storage internals to callers.
* **API Layer**: Thin Django views in `planner/views.py` expose all 18 operations under `/api/`, delegating directly to the service classes so both direct Python calls and HTTP calls share identical validation and behavior.
* **Board Export**: `export_board` writes a formatted ASCII progress report grouped by task status (`OPEN`, `IN_PROGRESS`, `COMPLETE`) into the `out/` directory.

## Assumptions & Rationale
1. **`add_task` requires `board_id`**: The base docstring omitted `board_id` and labeled `user_id` as `<team id>`. The implementation requires `board_id` (to bind the task to an `OPEN` board) and treats `user_id` as the assigned user.
2. **`describe_user` output key**: Returns `"description"` mapped to the user's `display_name` to match the base docstring's exact JSON schema.
3. **Team Admin Membership**: When a team is created (or its admin is updated), the admin is automatically included as a team member and cannot be removed until a new admin is assigned.
4. **Closed Board Immutability**: Tasks cannot be added or have their status updated once a board is `CLOSED`.
5. **Timestamps**: `creation_time` defaults to UTC ISO-8601 if omitted in `create_board` or `add_task`.

## Setup & Running
```bash
python -m venv venv
venv\Scripts\activate      # On Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py test
python manage.py runserver