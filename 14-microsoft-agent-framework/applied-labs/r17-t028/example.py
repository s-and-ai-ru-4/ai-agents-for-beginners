"""SIMULATION / MOCK — scripted agent, no real model or service.

Bounded agent loop with invalid/missing-data handling and recovery for R17-T028.
Uses pure Python standard library only: no LLM, no API keys, no network,
and no external tools.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
import itertools
from typing import Any

MAX_STEPS = 3
VALID_ACTIONS = ("inspect", "answer", "stop")


class AgentInputError(ValueError):
    """Raised when a scripted agent plan is missing, empty, or contains an invalid action."""


def make_recording_tools(
    call_log: list[str] | None = None,
) -> tuple[dict[str, Callable[[], str]], list[str]]:
    """Create fake recording tools for 'inspect' and 'answer'."""
    log = call_log if call_log is not None else []

    def inspect_tool() -> str:
        log.append("inspect")
        return "mock_inspect_result"

    def answer_tool() -> str:
        log.append("answer")
        return "mock_answer_result"

    tools: dict[str, Callable[[], str]] = {
        "inspect": inspect_tool,
        "answer": answer_tool,
    }
    return tools, log


def run_agent(
    plan: Iterable[str] | None,
    tools: dict[str, Callable[[], Any]],
    max_steps: int = MAX_STEPS,
) -> dict[str, Any]:
    """Run a scripted agent plan with a strict step budget and input validation.

    Args:
        plan: Iterable of action names ("inspect", "answer", "stop"). May be an
            infinite generator. Must not be None or empty.
        tools: Mapping of tool action names to zero-argument callables.
        max_steps: Maximum number of actions to pull from ``plan`` (must be >= 1).

    Returns:
        Dictionary with keys ``status``, ``steps``, ``trace``, and ``tool_calls``.
        Status is one of:
        - ``"stopped"``: encountered ``"stop"`` within budget; no tool called after.
        - ``"budget_exceeded"``: reached ``max_steps`` without ``"stop"``;
          does not pull another item from ``plan``.
        - ``"plan_exhausted"``: finite non-empty iterable ended before ``"stop"``
          or budget limit.

    Raises:
        AgentInputError: If ``max_steps < 1``, ``plan`` is ``None``, ``plan`` is
            empty, or any pulled action is missing/invalid.
    """
    if max_steps < 1:
        raise AgentInputError(f"Invalid max_steps {max_steps!r}: must be >= 1.")
    if plan is None:
        raise AgentInputError(
            "Missing plan: expected a non-empty iterable of actions, got None."
        )

    iterator = iter(plan)
    trace: list[str] = []
    tool_calls: list[str] = []
    steps = 0

    while steps < max_steps:
        try:
            action = next(iterator)
        except StopIteration:
            if steps == 0:
                raise AgentInputError(
                    "Empty plan: expected at least one action in ('inspect', 'answer', 'stop')."
                )
            return {
                "status": "plan_exhausted",
                "steps": steps,
                "trace": trace,
                "tool_calls": tool_calls,
            }

        steps += 1
        if not isinstance(action, str) or not action:
            raise AgentInputError(
                f"Invalid action {action!r} at step {steps}: action must be a non-empty string."
            )
        trace.append(action)

        if action == "stop":
            return {
                "status": "stopped",
                "steps": steps,
                "trace": trace,
                "tool_calls": tool_calls,
            }

        if action not in VALID_ACTIONS or action not in tools:
            raise AgentInputError(
                f"Invalid action {action!r} at step {steps}: allowed actions are {VALID_ACTIONS}."
            )

        tools[action]()
        tool_calls.append(action)

    return {
        "status": "budget_exceeded",
        "steps": steps,
        "trace": trace,
        "tool_calls": tool_calls,
    }


def run_with_recovery(
    requests: list[tuple[str, Iterable[str] | None]],
    max_steps: int = MAX_STEPS,
) -> list[dict[str, Any]]:
    """Run a sequence of scripted agent requests, isolating errors and recovering.

    Each request gets a fresh tool recorder so an invalid or missing-data failure
    does not corrupt subsequent valid requests.
    """
    results: list[dict[str, Any]] = []
    previous_failed = False

    for name, plan in requests:
        tools, call_log = make_recording_tools()
        try:
            outcome = run_agent(plan, tools, max_steps=max_steps)
            results.append(
                {
                    "name": name,
                    **outcome,
                    "recorded_tool_log": call_log,
                    "recovered_after_error": previous_failed,
                    "error": None,
                }
            )
            previous_failed = False
        except AgentInputError as exc:
            results.append(
                {
                    "name": name,
                    "status": "error",
                    "steps": 0,
                    "trace": [],
                    "tool_calls": [],
                    "recorded_tool_log": call_log,
                    "recovered_after_error": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            previous_failed = True

    return results


def build_default_requests() -> list[tuple[str, Iterable[str] | None]]:
    """Construct deterministic local fixtures covering normal, boundary, error, and recovery."""
    return [
        ("normal", ["inspect", "answer", "stop"]),
        ("endless", itertools.repeat("inspect")),
        ("stop_early", ["stop", "inspect", "answer"]),
        ("missing_plan", None),
        ("recovery_after_missing", ["inspect", "answer", "stop"]),
        ("invalid_action", ["inspect", "delete_db", "stop"]),
        ("recovery_after_invalid_action", ["inspect", "answer", "stop"]),
    ]


def format_run_line(entry: dict[str, Any]) -> str:
    """Format a single run entry deterministically for stdout."""
    if entry["status"] == "error":
        return (
            f"[{entry['name']}] status=error "
            f"recorded_tool_log={entry['recorded_tool_log']} "
            f"error={entry['error']}"
        )
    return (
        f"[{entry['name']}] status={entry['status']} "
        f"steps={entry['steps']} trace={entry['trace']} "
        f"tool_calls={entry['tool_calls']} "
        f"recovered_after_error={entry['recovered_after_error']}"
    )


def main() -> None:
    print("SIMULATION / MOCK — scripted agent, no real model or service.")
    print(f"MAX_STEPS={MAX_STEPS}")
    for entry in run_with_recovery(build_default_requests(), max_steps=MAX_STEPS):
        print(format_run_line(entry))


if __name__ == "__main__":
    main()
