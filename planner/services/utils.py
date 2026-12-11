import json
from typing import Any, Dict


def parse_json_request(request: str) -> Dict[str, Any]:
    if not isinstance(request, str):
        raise ValueError("Request must be a JSON string.")
    try:
        data = json.loads(request)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON input: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("JSON payload must be an object.")
    return data


def validate_string_field(
    data: Dict[str, Any],
    field: str,
    max_length: int,
    required: bool = True,
    allow_empty: bool = False,
) -> str:
    if field not in data or data[field] is None:
        if required:
            raise ValueError(f"Missing required field: '{field}'.")
        return ""

    value = data[field]
    if not isinstance(value, str):
        raise ValueError(f"Field '{field}' must be a string.")

    stripped = value.strip()
    if not allow_empty and not stripped:
        raise ValueError(f"Field '{field}' cannot be empty.")
    if len(stripped) > max_length:
        raise ValueError(f"Field '{field}' cannot exceed {max_length} characters.")
    return stripped