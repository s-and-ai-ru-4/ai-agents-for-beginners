"""SIMULATION / MOCK — scripted agent, no real model or service.

Bounded agent loop demonstration for R17-T032.
Uses pure Python standard library only: no LLM, no API keys, no network,
and no external tools.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
import itertools
from typing import Any

MAX_STEPS = 3
VALID_ACTIONS = ("inspect", "answer", "stop")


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
    plan: Iterable[str],
    tools: dict[str, Callable[[], Any]],
    max_steps: int = MAX_STEPS,
) -> dict[str, Any]:
    """Run a scripted agent plan with a strict step budget.

    Args:
        plan: Iterable of action names ("inspect", "answer", "stop"). May be
            an infinite generator.
        tools: Mapping of tool action names to zero-argument callables.
        max_steps: Maximum number of actions to pull from ``plan``.

    Returns:
        Dictionary with keys ``status``, ``steps``, ``trace``, and
        ``tool_calls``. Status is one of:
        - ``"stopped"``: encountered ``"stop"`` within budget; no tool called after.
        - ``"plan_exhausted"``: iterable ended before ``"stop"`` or budget limit.
        - ``"budget_exceeded"``: reached ``max_steps`` without ``"stop"``;
          does not pull another item from ``plan``.
    """
    iterator = iter(plan)
    trace: list[str] = []
    tool_calls: list[str] = []
    steps = 0

    while steps < max_steps:
        try:
            action = next(iterator)
        except StopIteration:
            return {
                "status": "plan_exhausted",
                "steps": steps,
                "trace": trace,
                "tool_calls": tool_calls,
            }

        steps += 1
        trace.append(action)

        if action == "stop":
            return {
                "status": "stopped",
                "steps": steps,
                "trace": trace,
                "tool_calls": tool_calls,
            }

        if action not in tools:
            raise ValueError(f"Unknown action: {action!r}")

        tools[action]()
        tool_calls.append(action)

    return {
        "status": "budget_exceeded",
        "steps": steps,
        "trace": trace,
        "tool_calls": tool_calls,
    }


FIXTURE_PLANS: dict[str, Callable[[], Iterable[str]]] = {
    "normal": lambda: ["inspect", "answer", "stop"],
    "endless": lambda: itertools.repeat("inspect"),
    "stop_early": lambda: ["stop", "inspect", "answer"],
    "exhausted": lambda: ["inspect", "answer"],
}

# Hand-written expected-result table (independent of run_agent).
EXPECTED_RESULTS: dict[str, dict[str, Any]] = {
    "normal": {
        "status": "stopped",
        "steps": 3,
        "trace": ["inspect", "answer", "stop"],
        "tool_calls": ["inspect", "answer"],
    },
    "endless": {
        "status": "budget_exceeded",
        "steps": 3,
        "trace": ["inspect", "inspect", "inspect"],
        "tool_calls": ["inspect", "inspect", "inspect"],
    },
    "stop_early": {
        "status": "stopped",
        "steps": 1,
        "trace": ["stop"],
        "tool_calls": [],
    },
    "exhausted": {
        "status": "plan_exhausted",
        "steps": 2,
        "trace": ["inspect", "answer"],
        "tool_calls": ["inspect", "answer"],
    },
}


def format_result(name: str, result: dict[str, Any], expected: dict[str, Any]) -> str:
    """Format a single fixture run deterministically for stdout."""
    match = result == expected
    return (
        f"[{name}] "
        f"status={result['status']} "
        f"steps={result['steps']} "
        f"trace={result['trace']} "
        f"tool_calls={result['tool_calls']} "
        f"matches_expected={match}"
    )


def main() -> None:
    print("SIMULATION / MOCK — scripted agent, no real model or service.")
    print(f"MAX_STEPS={MAX_STEPS}")
    for name, plan_factory in FIXTURE_PLANS.items():
        tools, _ = make_recording_tools()
        result = run_agent(plan_factory(), tools, max_steps=MAX_STEPS)
        print(format_result(name, result, EXPECTED_RESULTS[name]))


if __name__ == "__main__":
    main()
