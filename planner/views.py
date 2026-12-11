import json
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from planner.services.user_service import UserManager
from planner.services.team_service import TeamManager
from planner.services.board_service import ProjectBoardManager

user_manager = UserManager()
team_manager = TeamManager()
board_manager = ProjectBoardManager()


def _dispatch(fn, request, expect_body: bool = True):
    try:
        if expect_body:
            raw_body = request.body.decode("utf-8")
            result = fn(raw_body)
        else:
            result = fn()
        return HttpResponse(result, content_type="application/json", status=200)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception as exc:
        return JsonResponse({"error": f"Internal error: {exc}"}, status=500)


# --- User Views ---
@csrf_exempt
@require_http_methods(["POST"])
def create_user_view(request):
    return _dispatch(user_manager.create_user, request)


@csrf_exempt
@require_http_methods(["GET"])
def list_users_view(request):
    return _dispatch(user_manager.list_users, request, expect_body=False)


@csrf_exempt
@require_http_methods(["POST"])
def describe_user_view(request):
    return _dispatch(user_manager.describe_user, request)


@csrf_exempt
@require_http_methods(["PUT", "PATCH", "POST"])
def update_user_view(request):
    return _dispatch(user_manager.update_user, request)


@csrf_exempt
@require_http_methods(["POST"])
def get_user_teams_view(request):
    return _dispatch(user_manager.get_user_teams, request)


# --- Team Views ---
@csrf_exempt
@require_http_methods(["POST"])
def create_team_view(request):
    return _dispatch(team_manager.create_team, request)


@csrf_exempt
@require_http_methods(["GET"])
def list_teams_view(request):
    return _dispatch(team_manager.list_teams, request, expect_body=False)


@csrf_exempt
@require_http_methods(["POST"])
def describe_team_view(request):
    return _dispatch(team_manager.describe_team, request)


@csrf_exempt
@require_http_methods(["PUT", "PATCH", "POST"])
def update_team_view(request):
    return _dispatch(team_manager.update_team, request)


@csrf_exempt
@require_http_methods(["POST"])
def add_users_to_team_view(request):
    return _dispatch(team_manager.add_users_to_team, request)


@csrf_exempt
@require_http_methods(["POST"])
def remove_users_from_team_view(request):
    return _dispatch(team_manager.remove_users_from_team, request)


@csrf_exempt
@require_http_methods(["POST"])
def list_team_users_view(request):
    return _dispatch(team_manager.list_team_users, request)


# --- Board & Task Views ---
@csrf_exempt
@require_http_methods(["POST"])
def create_board_view(request):
    return _dispatch(board_manager.create_board, request)


@csrf_exempt
@require_http_methods(["POST"])
def close_board_view(request):
    return _dispatch(board_manager.close_board, request)


@csrf_exempt
@require_http_methods(["POST"])
def add_task_view(request):
    return _dispatch(board_manager.add_task, request)


@csrf_exempt
@require_http_methods(["PUT", "PATCH", "POST"])
def update_task_status_view(request):
    return _dispatch(board_manager.update_task_status, request)


@csrf_exempt
@require_http_methods(["POST"])
def list_boards_view(request):
    return _dispatch(board_manager.list_boards, request)


@csrf_exempt
@require_http_methods(["POST"])
def export_board_view(request):
    return _dispatch(board_manager.export_board, request)