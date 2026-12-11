import json
from django.db import IntegrityError, transaction
from team_base import TeamBase
from planner.models import Team, User
from planner.services.utils import parse_json_request, validate_string_field

MAX_TEAM_USERS = 50


class TeamManager(TeamBase):
    """Concrete implementation of TeamBase using Django ORM."""

    @transaction.atomic
    def create_team(self, request: str) -> str:
        data = parse_json_request(request)
        name = validate_string_field(data, "name", max_length=64)
        description = validate_string_field(data, "description", max_length=128)
        admin_id = validate_string_field(data, "admin", max_length=36)

        try:
            admin = User.objects.get(id=admin_id)
        except User.DoesNotExist as exc:
            raise ValueError(f"Admin user with id '{admin_id}' not found.") from exc

        try:
            with transaction.atomic():
                team = Team.objects.create(name=name, description=description, admin=admin)
        except IntegrityError as exc:
            raise ValueError(f"Team with name '{name}' already exists.") from exc

        team.users.add(admin)
        return json.dumps({"id": team.id})

    def list_teams(self) -> str:
        teams = Team.objects.select_related("admin").all().order_by("creation_time")
        result = [
            {
                "name": team.name,
                "description": team.description,
                "creation_time": team.creation_time,
                "admin": team.admin_id,
            }
            for team in teams
        ]
        return json.dumps(result)

    def describe_team(self, request: str) -> str:
        data = parse_json_request(request)
        team_id = validate_string_field(data, "id", max_length=36)

        try:
            team = Team.objects.get(id=team_id)
        except Team.DoesNotExist as exc:
            raise ValueError(f"Team with id '{team_id}' not found.") from exc

        return json.dumps(
            {
                "name": team.name,
                "description": team.description,
                "creation_time": team.creation_time,
                "admin": team.admin_id,
            }
        )

    @transaction.atomic
    def update_team(self, request: str) -> str:
        data = parse_json_request(request)
        team_id = validate_string_field(data, "id", max_length=36)

        team_payload = data.get("team")
        if not isinstance(team_payload, dict):
            raise ValueError("Missing or invalid 'team' object.")

        try:
            team = Team.objects.get(id=team_id)
        except Team.DoesNotExist as exc:
            raise ValueError(f"Team with id '{team_id}' not found.") from exc

        if "name" in team_payload:
            team.name = validate_string_field(team_payload, "name", max_length=64)

        if "description" in team_payload:
            team.description = validate_string_field(
                team_payload, "description", max_length=128
            )

        new_admin = None
        if "admin" in team_payload:
            admin_id = validate_string_field(team_payload, "admin", max_length=36)
            try:
                new_admin = User.objects.get(id=admin_id)
            except User.DoesNotExist as exc:
                raise ValueError(f"Admin user with id '{admin_id}' not found.") from exc
            team.admin = new_admin

        try:
            with transaction.atomic():
                team.save()
        except IntegrityError as exc:
            raise ValueError(f"Team with name '{team.name}' already exists.") from exc

        if new_admin is not None:
            if not team.users.filter(id=new_admin.id).exists():
                if team.users.count() >= MAX_TEAM_USERS:
                    raise ValueError(
                        f"Cannot assign new admin: team already has max {MAX_TEAM_USERS} users."
                    )
                team.users.add(new_admin)

        return json.dumps({"id": team.id})

    @transaction.atomic
    def add_users_to_team(self, request: str):
        data = parse_json_request(request)
        team_id = validate_string_field(data, "id", max_length=36)
        user_ids = data.get("users")

        if not isinstance(user_ids, list) or not user_ids:
            raise ValueError("'users' must be a non-empty list of user IDs.")
        if len(user_ids) > MAX_TEAM_USERS:
            raise ValueError(f"Cannot add more than {MAX_TEAM_USERS} users at once.")

        try:
            team = Team.objects.get(id=team_id)
        except Team.DoesNotExist as exc:
            raise ValueError(f"Team with id '{team_id}' not found.") from exc

        unique_ids = list(dict.fromkeys(user_ids))
        users = list(User.objects.filter(id__in=unique_ids))
        if len(users) != len(unique_ids):
            found_ids = {u.id for u in users}
            missing = [uid for uid in unique_ids if uid not in found_ids]
            raise ValueError(f"Users not found: {missing}")

        existing_ids = set(team.users.values_list("id", flat=True))
        new_users = [u for u in users if u.id not in existing_ids]

        if len(existing_ids) + len(new_users) > MAX_TEAM_USERS:
            raise ValueError(f"Team cannot exceed {MAX_TEAM_USERS} users.")

        team.users.add(*new_users)
        return json.dumps({"id": team.id, "added": len(new_users)})

    @transaction.atomic
    def remove_users_from_team(self, request: str):
        data = parse_json_request(request)
        team_id = validate_string_field(data, "id", max_length=36)
        user_ids = data.get("users")

        if not isinstance(user_ids, list) or not user_ids:
            raise ValueError("'users' must be a non-empty list of user IDs.")
        if len(user_ids) > MAX_TEAM_USERS:
            raise ValueError(f"Cannot remove more than {MAX_TEAM_USERS} users at once.")

        try:
            team = Team.objects.get(id=team_id)
        except Team.DoesNotExist as exc:
            raise ValueError(f"Team with id '{team_id}' not found.") from exc

        unique_ids = list(dict.fromkeys(user_ids))
        if team.admin_id in unique_ids:
            raise ValueError("Cannot remove the team admin. Reassign admin first.")

        users = list(User.objects.filter(id__in=unique_ids))
        if len(users) != len(unique_ids):
            found_ids = {u.id for u in users}
            missing = [uid for uid in unique_ids if uid not in found_ids]
            raise ValueError(f"Users not found: {missing}")

        team.users.remove(*users)
        return json.dumps({"id": team.id, "removed": len(users)})

    def list_team_users(self, request: str):
        data = parse_json_request(request)
        team_id = validate_string_field(data, "id", max_length=36)

        try:
            team = Team.objects.get(id=team_id)
        except Team.DoesNotExist as exc:
            raise ValueError(f"Team with id '{team_id}' not found.") from exc

        users = team.users.all().order_by("creation_time")
        result = [
            {
                "id": user.id,
                "name": user.name,
                "display_name": user.display_name,
            }
            for user in users
        ]
        return json.dumps(result)