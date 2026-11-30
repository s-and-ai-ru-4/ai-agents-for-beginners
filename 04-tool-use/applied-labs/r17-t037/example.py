from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class DispatchResult:
    ok: bool
    tool: str | None
    result: int | float | None = None
    error: dict[str, str] | None = None


def _is_valid_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _add(a: int | float, b: int | float) -> int | float:
    return a + b


def _multiply(a: int | float, b: int | float) -> int | float:
    return a * b


TOOL_ALLOWLIST: dict[str, Callable[[int | float, int | float], int | float]] = {
    "add": _add,
    "multiply": _multiply,
}


def dispatch_tool_call(raw_request: str | dict[str, Any]) -> DispatchResult:
    try:
        payload = json.loads(raw_request) if isinstance(raw_request, str) else raw_request
    except json.JSONDecodeError as exc:
        return DispatchResult(
            ok=False,
            tool=None,
            error={"code": "invalid_json", "message": f"Invalid JSON payload: {exc.msg}"},
        )

    if not isinstance(payload, dict):
        return DispatchResult(
            ok=False,
            tool=None,
            error={"code": "invalid_request", "message": "Request must be a JSON object."},
        )

    tool_name = payload.get("tool")
    if not isinstance(tool_name, str) or tool_name not in TOOL_ALLOWLIST:
        return DispatchResult(
            ok=False,
            tool=tool_name if isinstance(tool_name, str) else None,
            error={
                "code": "unknown_tool",
                "message": f"Tool '{tool_name}' is not in the allowlist.",
            },
        )

    args = payload.get("args")
    if not isinstance(args, dict):
        return DispatchResult(
            ok=False,
            tool=tool_name,
            error={"code": "invalid_args", "message": "Field 'args' must be an object."},
        )

    if set(args.keys()) != {"a", "b"}:
        return DispatchResult(
            ok=False,
            tool=tool_name,
            error={
                "code": "invalid_schema",
                "message": "Arguments must contain exact numeric keys 'a' and 'b'.",
            },
        )

    a = args.get("a")
    b = args.get("b")
    if not _is_valid_number(a) or not _is_valid_number(b):
        return DispatchResult(
            ok=False,
            tool=tool_name,
            error={
                "code": "type_error",
                "message": "Arguments 'a' and 'b' must be numbers (int or float, not bool or str).",
            },
        )

    value = TOOL_ALLOWLIST[tool_name](a, b)
    return DispatchResult(ok=True, tool=tool_name, result=value, error=None)


def run_worked_examples() -> dict[str, dict[str, Any]]:
    cases: dict[str, Any] = {
        "add_2_3": {"tool": "add", "args": {"a": 2, "b": 3}},
        "multiply_2_3": '{"tool": "multiply", "args": {"a": 2, "b": 3}}',
        "unknown_tool": {"tool": "exec_shell", "args": {"a": 2, "b": 3}},
        "string_arg_a": {"tool": "add", "args": {"a": "2", "b": 3}},
    }
    return {name: vars(dispatch_tool_call(req)) for name, req in cases.items()}


if __name__ == "__main__":
    print(json.dumps(run_worked_examples(), indent=2))
