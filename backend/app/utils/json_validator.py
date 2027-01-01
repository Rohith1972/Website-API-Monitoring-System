import json
from typing import Any


def _resolve_dotted_path(payload: Any, path: str) -> tuple[bool, Any]:
    current = payload
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list):
            try:
                index = int(part)
            except ValueError:
                return False, None
            if 0 <= index < len(current):
                current = current[index]
            else:
                return False, None
        else:
            return False, None
    return True, current


def validate_response_content(
    body_text: str,
    rule: dict[str, Any] | None,
) -> tuple[bool, str | None]:
    """Validate response text/JSON safely without eval or dynamic code execution."""
    if not rule:
        return True, None

    rule_type = rule.get("type")
    target = rule.get("value", "")
    expected = rule.get("expected")

    if rule_type == "contains_text":
        if target in body_text:
            return True, f"Body contains expected text."
        return False, "Expected substring was not found in response body."

    if rule_type in ("json_path_exists", "json_path_equals"):
        try:
            parsed = json.loads(body_text)
        except json.JSONDecodeError:
            return False, "Response body is not valid JSON."

        found, value = _resolve_dotted_path(parsed, target)
        if not found:
            return False, f"JSON path '{target}' was not found."

        if rule_type == "json_path_exists":
            return True, f"JSON path '{target}' exists."

        actual_str = json.dumps(value) if isinstance(value, (dict, list)) else str(value)
        if isinstance(value, bool):
            actual_str = "true" if value else "false"

        if actual_str == str(expected):
            return True, f"JSON path '{target}' matched expected value."
        return False, f"JSON path '{target}' did not match expected value."

    return False, f"Unsupported validation rule type: {rule_type}"
