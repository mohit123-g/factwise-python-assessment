import json
import os
import re
from django.conf import settings
from django.db import IntegrityError, transaction
from project_board_base import ProjectBoardBase
from planner.models import ProjectBoard, Task, Team, User, current_timestamp
from planner.services.utils import parse_json_request, validate_string_field


class ProjectBoardManager(ProjectBoardBase):
    """Concrete implementation of ProjectBoardBase using Django ORM."""

    def create_board(self, request: str):
        data = parse_json_request(request)
        name = validate_string_field(data, "name", max_length=64)
        description = validate_string_field(data, "description", max_length=128)
        team_id = validate_string_field(data, "team_id", max_length=36)
        creation_time = (
            validate_string_field(data, "creation_time", max_length=64, required=False)
            or current_timestamp()
        )

        try:
            team = Team.objects.get(id=team_id)
        except Team.DoesNotExist as exc:
            raise ValueError(f"Team with id '{team_id}' not found.") from exc

        try:
            with transaction.atomic():
                board = ProjectBoard.objects.create(
                    name=name,
                    description=description,
                    team=team,
                    creation_time=creation_time,
                )
        except IntegrityError as exc:
            raise ValueError(
                f"Board with name '{name}' already exists for team '{team_id}'."
            ) from exc

        return json.dumps({"id": board.id})

    def close_board(self, request: str) -> str:
        data = parse_json_request(request)
        board_id = validate_string_field(data, "id", max_length=36)

        try:
            board = ProjectBoard.objects.get(id=board_id)
        except ProjectBoard.DoesNotExist as exc:
            raise ValueError(f"Board with id '{board_id}' not found.") from exc

        if board.status == ProjectBoard.STATUS_CLOSED:
            raise ValueError(f"Board '{board_id}' is already closed.")

        incomplete_exists = board.tasks.exclude(status=Task.STATUS_COMPLETE).exists()
        if incomplete_exists:
            raise ValueError(
                "Cannot close board: all tasks must be marked as COMPLETE first."
            )

        board.status = ProjectBoard.STATUS_CLOSED
        board.end_time = current_timestamp()
        board.save(update_fields=["status", "end_time"])

        return json.dumps({"id": board.id, "status": board.status, "end_time": board.end_time})

    def add_task(self, request: str) -> str:
        data = parse_json_request(request)
        title = validate_string_field(data, "title", max_length=64)
        description = validate_string_field(data, "description", max_length=128)
        user_id = validate_string_field(data, "user_id", max_length=36)
        board_id = validate_string_field(data, "board_id", max_length=36)
        creation_time = (
            validate_string_field(data, "creation_time", max_length=64, required=False)
            or current_timestamp()
        )

        try:
            board = ProjectBoard.objects.get(id=board_id)
        except ProjectBoard.DoesNotExist as exc:
            raise ValueError(f"Board with id '{board_id}' not found.") from exc

        if board.status != ProjectBoard.STATUS_OPEN:
            raise ValueError("Cannot add task to a CLOSED board.")

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist as exc:
            raise ValueError(f"User with id '{user_id}' not found.") from exc

        try:
            with transaction.atomic():
                task = Task.objects.create(
                    title=title,
                    description=description,
                    board=board,
                    user=user,
                    creation_time=creation_time,
                )
        except IntegrityError as exc:
            raise ValueError(
                f"Task with title '{title}' already exists in board '{board_id}'."
            ) from exc

        return json.dumps({"id": task.id})

    def update_task_status(self, request: str):
        data = parse_json_request(request)
        task_id = validate_string_field(data, "id", max_length=36)
        status = validate_string_field(data, "status", max_length=16)

        if status not in Task.VALID_STATUSES:
            raise ValueError(
                f"Invalid status '{status}'. Must be one of: OPEN, IN_PROGRESS, COMPLETE."
            )

        try:
            task = Task.objects.select_related("board").get(id=task_id)
        except Task.DoesNotExist as exc:
            raise ValueError(f"Task with id '{task_id}' not found.") from exc

        if task.board.status != ProjectBoard.STATUS_OPEN:
            raise ValueError("Cannot update task status on a CLOSED board.")

        task.status = status
        task.save(update_fields=["status"])
        return json.dumps({"id": task.id, "status": task.status})

    def list_boards(self, request: str) -> str:
        data = parse_json_request(request)
        team_id = validate_string_field(data, "id", max_length=36)

        if not Team.objects.filter(id=team_id).exists():
            raise ValueError(f"Team with id '{team_id}' not found.")

        boards = ProjectBoard.objects.filter(
            team_id=team_id, status=ProjectBoard.STATUS_OPEN
        ).order_by("creation_time")

        result = [{"id": board.id, "name": board.name} for board in boards]
        return json.dumps(result)

    def export_board(self, request: str) -> str:
        data = parse_json_request(request)
        board_id = validate_string_field(data, "id", max_length=36)

        try:
            board = ProjectBoard.objects.select_related("team", "team__admin").get(id=board_id)
        except ProjectBoard.DoesNotExist as exc:
            raise ValueError(f"Board with id '{board_id}' not found.") from exc

        tasks = list(board.tasks.select_related("user").all().order_by("creation_time"))
        total = len(tasks)
        grouped = {
            Task.STATUS_OPEN: [t for t in tasks if t.status == Task.STATUS_OPEN],
            Task.STATUS_IN_PROGRESS: [t for t in tasks if t.status == Task.STATUS_IN_PROGRESS],
            Task.STATUS_COMPLETE: [t for t in tasks if t.status == Task.STATUS_COMPLETE],
        }
        completed = len(grouped[Task.STATUS_COMPLETE])
        pct = int((completed / total) * 100) if total > 0 else 0
        bar_filled = pct // 5
        progress_bar = f"[{'#' * bar_filled}{'-' * (20 - bar_filled)}] {pct}% ({completed}/{total})"

        lines = [
            "=" * 78,
            f"  PROJECT BOARD: {board.name}",
            "=" * 78,
            f"  Board ID    : {board.id}",
            f"  Team        : {board.team.name} (Admin: {board.team.admin.display_name})",
            f"  Description : {board.description}",
            f"  Status      : {board.status}",
            f"  Created At  : {board.creation_time}",
            f"  Closed At   : {board.end_time or 'N/A'}",
            f"  Progress    : {progress_bar}",
            "-" * 78,
            "",
        ]

        section_labels = [
            (Task.STATUS_OPEN, "OPEN TASKS"),
            (Task.STATUS_IN_PROGRESS, "IN PROGRESS TASKS"),
            (Task.STATUS_COMPLETE, "COMPLETED TASKS"),
        ]

        for status_key, heading in section_labels:
            bucket = grouped[status_key]
            lines.append(f"## {heading} ({len(bucket)})")
            lines.append("-" * 78)
            if not bucket:
                lines.append("  (No tasks)")
            else:
                for idx, task in enumerate(bucket, start=1):
                    lines.append(f"  {idx}. {task.title}  [Assignee: {task.user.display_name} (@{task.user.name})]")
                    lines.append(f"     Description : {task.description}")
                    lines.append(f"     Created At  : {task.creation_time}")
            lines.append("")

        lines.append("=" * 78)

        safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", board.name).strip("_") or "board"
        file_name = f"board_{safe_name}_{board.id[:8]}.txt"
        out_dir = getattr(settings, "OUT_DIR", settings.BASE_DIR / "out")
        os.makedirs(out_dir, exist_ok=True)
        file_path = os.path.join(out_dir, file_name)

        with open(file_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))

        return json.dumps({"out_file": file_name})