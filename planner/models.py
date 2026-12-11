import uuid
from datetime import datetime, timezone
from django.db import models


def generate_id() -> str:
    return str(uuid.uuid4())


def current_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


class User(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_id, editable=False)
    name = models.CharField(max_length=64, unique=True)
    display_name = models.CharField(max_length=128)
    creation_time = models.CharField(max_length=64, default=current_timestamp)

    def __str__(self):
        return self.name


class Team(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=generate_id, editable=False)
    name = models.CharField(max_length=64, unique=True)
    description = models.CharField(max_length=128)
    admin = models.ForeignKey(User, on_delete=models.PROTECT, related_name="administered_teams")
    users = models.ManyToManyField(User, related_name="teams", blank=True)
    creation_time = models.CharField(max_length=64, default=current_timestamp)

    def __str__(self):
        return self.name


class ProjectBoard(models.Model):
    STATUS_OPEN = "OPEN"
    STATUS_CLOSED = "CLOSED"
    STATUS_CHOICES = [
        (STATUS_OPEN, "OPEN"),
        (STATUS_CLOSED, "CLOSED"),
    ]

    id = models.CharField(primary_key=True, max_length=36, default=generate_id, editable=False)
    name = models.CharField(max_length=64)
    description = models.CharField(max_length=128)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="boards")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_OPEN)
    creation_time = models.CharField(max_length=64, default=current_timestamp)
    end_time = models.CharField(max_length=64, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["team", "name"], name="unique_board_name_per_team")
        ]

    def __str__(self):
        return f"{self.name} ({self.status})"


class Task(models.Model):
    STATUS_OPEN = "OPEN"
    STATUS_IN_PROGRESS = "IN_PROGRESS"
    STATUS_COMPLETE = "COMPLETE"
    STATUS_CHOICES = [
        (STATUS_OPEN, "OPEN"),
        (STATUS_IN_PROGRESS, "IN_PROGRESS"),
        (STATUS_COMPLETE, "COMPLETE"),
    ]
    VALID_STATUSES = {STATUS_OPEN, STATUS_IN_PROGRESS, STATUS_COMPLETE}

    id = models.CharField(primary_key=True, max_length=36, default=generate_id, editable=False)
    title = models.CharField(max_length=64)
    description = models.CharField(max_length=128)
    board = models.ForeignKey(ProjectBoard, on_delete=models.CASCADE, related_name="tasks")
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="tasks")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_OPEN)
    creation_time = models.CharField(max_length=64, default=current_timestamp)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["board", "title"], name="unique_task_title_per_board")
        ]

    def __str__(self):
        return f"{self.title} [{self.status}]"