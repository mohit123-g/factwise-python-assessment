import json
from django.db import IntegrityError, transaction
from user_base import UserBase
from planner.models import User
from planner.services.utils import parse_json_request, validate_string_field


class UserManager(UserBase):
    """Concrete implementation of UserBase using Django ORM."""

    def create_user(self, request: str) -> str:
        data = parse_json_request(request)
        name = validate_string_field(data, "name", max_length=64)
        display_name = validate_string_field(data, "display_name", max_length=64)

        try:
            with transaction.atomic():
                user = User.objects.create(name=name, display_name=display_name)
        except IntegrityError as exc:
            raise ValueError(f"User with name '{name}' already exists.") from exc

        return json.dumps({"id": user.id})

    def list_users(self) -> str:
        users = User.objects.all().order_by("creation_time")
        result = [
            {
                "name": user.name,
                "display_name": user.display_name,
                "creation_time": user.creation_time,
            }
            for user in users
        ]
        return json.dumps(result)

    def describe_user(self, request: str) -> str:
        data = parse_json_request(request)
        user_id = validate_string_field(data, "id", max_length=36)

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist as exc:
            raise ValueError(f"User with id '{user_id}' not found.") from exc

        return json.dumps(
            {
                "name": user.name,
                "description": user.display_name,
                "creation_time": user.creation_time,
            }
        )

    def update_user(self, request: str) -> str:
        data = parse_json_request(request)
        user_id = validate_string_field(data, "id", max_length=36)

        user_payload = data.get("user")
        if not isinstance(user_payload, dict):
            raise ValueError("Missing or invalid 'user' object.")

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist as exc:
            raise ValueError(f"User with id '{user_id}' not found.") from exc

        if "name" in user_payload and user_payload["name"] is not None:
            new_name = validate_string_field(user_payload, "name", max_length=64)
            if new_name != user.name:
                raise ValueError("User name cannot be updated.")

        if "display_name" in user_payload:
            user.display_name = validate_string_field(
                user_payload, "display_name", max_length=128
            )
            user.save(update_fields=["display_name"])

        return json.dumps({"id": user.id})

    def get_user_teams(self, request: str) -> str:
        data = parse_json_request(request)
        user_id = validate_string_field(data, "id", max_length=36)

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist as exc:
            raise ValueError(f"User with id '{user_id}' not found.") from exc

        teams = user.teams.all().order_by("creation_time")
        result = [
            {
                "name": team.name,
                "description": team.description,
                "creation_time": team.creation_time,
            }
            for team in teams
        ]
        return json.dumps(result)