"""Bounded local example of deterministic agent-component routing.

This module demonstrates core concepts from Lesson 03 (AI Agentic Design
Principles): explicit routing rules, ambiguity resolution, fallback handling,
auditable decision records, and Single Responsibility component boundaries.

Architecture note (baseline -> refactored):
- Baseline (``route_request_baseline``): keeps input validation, keyword rule
  matching, priority conflict resolution, audit logging, and simulated handler
  dispatch inside one monolithic function.
- Refactored (``resolve_routing_rule`` + ``route_request``): extracts the
  single responsibility of intent matching and priority resolution into
  ``resolve_routing_rule``, leaving ``route_request`` to coordinate logging and
  simulated handler dispatch with an identical public contract and output.

All routing and handlers here are local, deterministic Python standard-library
simulations. No LLM, API key, external service, or network call is used.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import logging
import re
import sys
from typing import Any

PRIORITY_POLICY = "help (1) > calculate (2) > fallback (99)"

DEFAULT_FIXTURES: list[dict[str, str]] = [
    {
        "id": "help_basic",
        "input": "I need help resetting my workspace configuration.",
        "expected_handler": "support",
    },
    {
        "id": "calculate_basic",
        "input": "Please calculate the monthly total for 3 seats.",
        "expected_handler": "calculator",
    },
    {
        "id": "ambiguous_help_first",
        "input": "Can you help me calculate the travel budget?",
        "expected_handler": "support",
    },
    {
        "id": "ambiguous_calculate_first",
        "input": "Calculate the travel budget and help me check it.",
        "expected_handler": "support",
    },
    {
        "id": "unknown_general",
        "input": "What is the weather forecast for tomorrow?",
        "expected_handler": "fallback",
    },
    {
        "id": "boundary_substring_helpful",
        "input": "That documentation was helpful, thanks!",
        "expected_handler": "fallback",
    },
    {
        "id": "boundary_substring_recalculate",
        "input": "Let us recalculate the estimate with a calculator.",
        "expected_handler": "fallback",
    },
    {
        "id": "boundary_empty_whitespace",
        "input": "   \t\n",
        "expected_handler": "fallback",
    },
]

_HELP_PATTERN = re.compile(r"\bhelp\b")
_CALCULATE_PATTERN = re.compile(r"\bcalculate\b")


@dataclasses.dataclass(frozen=True)
class RoutingRuleDecision:
    """Result produced by the extracted intent-rule resolution component."""

    normalized_input: str
    matched_intents: list[str]
    matched_rules: list[str]
    selected_rule: str
    selected_handler: str
    priority: int
    ambiguous: bool
    reason: str


def resolve_routing_rule(request_text: str) -> RoutingRuleDecision:
    """Validate input, match whole-word intent rules, and resolve priority.

    This is the single extracted responsibility from the baseline router:
    it decides *which* rule and handler apply and *why*, without performing
    logging or invoking any handler.

    Args:
        request_text: Incoming user request string.

    Returns:
        A ``RoutingRuleDecision`` describing matched rules and chosen handler.

    Raises:
        TypeError: If ``request_text`` is not a ``str``.
    """
    if not isinstance(request_text, str):
        raise TypeError("request_text must be a str")

    normalized_input = request_text.strip().lower()
    if not normalized_input:
        return RoutingRuleDecision(
            normalized_input=normalized_input,
            matched_intents=[],
            matched_rules=[],
            selected_rule="default->fallback",
            selected_handler="fallback",
            priority=99,
            ambiguous=False,
            reason=(
                "Input is empty or whitespace-only; routed via "
                "'default->fallback' (priority 99) to handler 'fallback'."
            ),
        )

    matched_intents: list[str] = []
    matched_rules: list[str] = []

    if _HELP_PATTERN.search(normalized_input):
        matched_intents.append("help")
        matched_rules.append("help->support")
    if _CALCULATE_PATTERN.search(normalized_input):
        matched_intents.append("calculate")
        matched_rules.append("calculate->calculator")

    if len(matched_intents) > 1:
        # Explicit priority rule: help (1) takes precedence over calculate (2),
        # regardless of keyword order in the request text.
        return RoutingRuleDecision(
            normalized_input=normalized_input,
            matched_intents=matched_intents,
            matched_rules=matched_rules,
            selected_rule="help->support",
            selected_handler="support",
            priority=1,
            ambiguous=True,
            reason=(
                "Ambiguous input matched multiple intents ['help', 'calculate']; "
                f"resolved using priority policy '{PRIORITY_POLICY}' to select "
                "rule 'help->support' and handler 'support'."
            ),
        )

    if matched_intents == ["help"]:
        return RoutingRuleDecision(
            normalized_input=normalized_input,
            matched_intents=matched_intents,
            matched_rules=matched_rules,
            selected_rule="help->support",
            selected_handler="support",
            priority=1,
            ambiguous=False,
            reason=(
                "Matched whole-word intent 'help'; selected rule "
                "'help->support' (priority 1) and handler 'support'."
            ),
        )

    if matched_intents == ["calculate"]:
        return RoutingRuleDecision(
            normalized_input=normalized_input,
            matched_intents=matched_intents,
            matched_rules=matched_rules,
            selected_rule="calculate->calculator",
            selected_handler="calculator",
            priority=2,
            ambiguous=False,
            reason=(
                "Matched whole-word intent 'calculate'; selected rule "
                "'calculate->calculator' (priority 2) and handler 'calculator'."
            ),
        )

    return RoutingRuleDecision(
        normalized_input=normalized_input,
        matched_intents=matched_intents,
        matched_rules=matched_rules,
        selected_rule="default->fallback",
        selected_handler="fallback",
        priority=99,
        ambiguous=False,
        reason=(
            "No known whole-word intent matched; routed via 'default->fallback' "
            "(priority 99) to handler 'fallback'."
        ),
    )


def route_request(
    request_text: str,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    """Route a request using the refactored intent-resolution component.

    Args:
        request_text: Incoming user request string.
        logger: Optional logger used to audit the selected routing rule.

    Returns:
        A deterministic, auditable decision record dictionary.

    Raises:
        TypeError: If ``request_text`` is not a ``str``.
    """
    decision = resolve_routing_rule(request_text)
    active_logger = logger or logging.getLogger("r17_t056.router")

    active_logger.info(
        "Routing decision: rule=%s handler=%s priority=%d matched=%s",
        decision.selected_rule,
        decision.selected_handler,
        decision.priority,
        ",".join(decision.matched_rules) if decision.matched_rules else "none",
    )

    if decision.selected_handler == "support":
        simulated_response = (
            "[SIMULATED support handler] Support stub accepted request: "
            f"{decision.normalized_input!r} (no live agent or LLM invoked)."
        )
    elif decision.selected_handler == "calculator":
        simulated_response = (
            "[SIMULATED calculator handler] Calculator stub accepted request: "
            f"{decision.normalized_input!r} (no expression evaluator, model, or "
            "external service invoked)."
        )
    else:
        display_input = (
            decision.normalized_input if decision.normalized_input else "<empty>"
        )
        simulated_response = (
            "[SIMULATED fallback handler] Fallback stub handled unrouted "
            f"request: {display_input!r} (no live agent or LLM invoked)."
        )

    return {
        "input": request_text,
        "normalized_input": decision.normalized_input,
        "matched_intents": decision.matched_intents,
        "matched_rules": decision.matched_rules,
        "selected_rule": decision.selected_rule,
        "selected_handler": decision.selected_handler,
        "priority": decision.priority,
        "priority_policy": PRIORITY_POLICY,
        "ambiguous": decision.ambiguous,
        "reason": decision.reason,
        "simulated": True,
        "simulated_response": simulated_response,
    }


def route_request_baseline(
    request_text: str,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    """Pre-refactor monolithic baseline preserved for equivalence testing.

    Combines input validation, rule matching, priority resolution, logging,
    and simulated handler dispatch in a single function so automated tests
    and ``--mode compare`` can verify identical behavior against the refactored
    ``route_request`` implementation.
    """
    if not isinstance(request_text, str):
        raise TypeError("request_text must be a str")

    active_logger = logger or logging.getLogger("r17_t056.router")
    normalized_input = request_text.strip().lower()

    matched_intents: list[str] = []
    matched_rules: list[str] = []

    if normalized_input:
        if _HELP_PATTERN.search(normalized_input):
            matched_intents.append("help")
            matched_rules.append("help->support")
        if _CALCULATE_PATTERN.search(normalized_input):
            matched_intents.append("calculate")
            matched_rules.append("calculate->calculator")

    if not normalized_input:
        selected_rule = "default->fallback"
        selected_handler = "fallback"
        priority = 99
        reason = (
            "Input is empty or whitespace-only; routed via 'default->fallback' "
            "(priority 99) to handler 'fallback'."
        )
    elif len(matched_intents) > 1:
        selected_rule = "help->support"
        selected_handler = "support"
        priority = 1
        reason = (
            "Ambiguous input matched multiple intents ['help', 'calculate']; "
            f"resolved using priority policy '{PRIORITY_POLICY}' to select "
            "rule 'help->support' and handler 'support'."
        )
    elif matched_intents == ["help"]:
        selected_rule = "help->support"
        selected_handler = "support"
        priority = 1
        reason = (
            "Matched whole-word intent 'help'; selected rule 'help->support' "
            "(priority 1) and handler 'support'."
        )
    elif matched_intents == ["calculate"]:
        selected_rule = "calculate->calculator"
        selected_handler = "calculator"
        priority = 2
        reason = (
            "Matched whole-word intent 'calculate'; selected rule "
            "'calculate->calculator' (priority 2) and handler 'calculator'."
        )
    else:
        selected_rule = "default->fallback"
        selected_handler = "fallback"
        priority = 99
        reason = (
            "No known whole-word intent matched; routed via 'default->fallback' "
            "(priority 99) to handler 'fallback'."
        )

    active_logger.info(
        "Routing decision: rule=%s handler=%s priority=%d matched=%s",
        selected_rule,
        selected_handler,
        priority,
        ",".join(matched_rules) if matched_rules else "none",
    )

    if selected_handler == "support":
        simulated_response = (
            "[SIMULATED support handler] Support stub accepted request: "
            f"{normalized_input!r} (no live agent or LLM invoked)."
        )
    elif selected_handler == "calculator":
        simulated_response = (
            "[SIMULATED calculator handler] Calculator stub accepted request: "
            f"{normalized_input!r} (no expression evaluator, model, or "
            "external service invoked)."
        )
    else:
        display_input = normalized_input if normalized_input else "<empty>"
        simulated_response = (
            "[SIMULATED fallback handler] Fallback stub handled unrouted "
            f"request: {display_input!r} (no live agent or LLM invoked)."
        )

    return {
        "input": request_text,
        "normalized_input": normalized_input,
        "matched_intents": matched_intents,
        "matched_rules": matched_rules,
        "selected_rule": selected_rule,
        "selected_handler": selected_handler,
        "priority": priority,
        "priority_policy": PRIORITY_POLICY,
        "ambiguous": len(matched_intents) > 1,
        "reason": reason,
        "simulated": True,
        "simulated_response": simulated_response,
    }


class _ListLogHandler(logging.Handler):
    """Minimal in-memory log handler used to compare baseline and refactored logs."""

    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(self.format(record))


def _capture_router_call(
    router_fn: Any,
    request_text: str,
) -> tuple[dict[str, Any], list[str]]:
    """Invoke a router function with an isolated logger and capture log messages."""
    capture_logger = logging.getLogger("r17_t056.compare")
    capture_logger.setLevel(logging.INFO)
    capture_logger.propagate = False
    capture_logger.handlers.clear()

    handler = _ListLogHandler()
    handler.setFormatter(logging.Formatter("%(levelname)s:%(message)s"))
    capture_logger.addHandler(handler)
    try:
        decision = router_fn(request_text, logger=capture_logger)
    finally:
        capture_logger.removeHandler(handler)
    return decision, handler.messages


def compare_baseline_and_refactored(
    fixtures: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Compare baseline and refactored outputs and logs across fixture cases."""
    cases = fixtures if fixtures is not None else DEFAULT_FIXTURES
    comparisons: list[dict[str, Any]] = []
    all_records_equal = True
    all_logs_equal = True

    for case in cases:
        baseline_record, baseline_logs = _capture_router_call(
            route_request_baseline, case["input"]
        )
        refactored_record, refactored_logs = _capture_router_call(
            route_request, case["input"]
        )
        records_equal = baseline_record == refactored_record
        logs_equal = baseline_logs == refactored_logs
        all_records_equal = all_records_equal and records_equal
        all_logs_equal = all_logs_equal and logs_equal

        comparisons.append(
            {
                "id": case["id"],
                "input": case["input"],
                "records_equal": records_equal,
                "logs_equal": logs_equal,
                "selected_rule": refactored_record["selected_rule"],
                "selected_handler": refactored_record["selected_handler"],
                "priority": refactored_record["priority"],
                "baseline_logs": baseline_logs,
                "refactored_logs": refactored_logs,
            }
        )

    return {
        "total_cases": len(cases),
        "all_records_equal": all_records_equal,
        "all_logs_equal": all_logs_equal,
        "all_equivalent": all_records_equal and all_logs_equal,
        "cases": comparisons,
    }


def run_fixtures(
    fixtures: list[dict[str, str]] | None = None,
    logger: logging.Logger | None = None,
    use_baseline: bool = False,
) -> list[dict[str, Any]]:
    """Run the selected router across all deterministic fixture cases."""
    cases = fixtures if fixtures is not None else DEFAULT_FIXTURES
    router_fn = route_request_baseline if use_baseline else route_request
    results: list[dict[str, Any]] = []
    for case in cases:
        record = router_fn(case["input"], logger=logger)
        results.append({"id": case["id"], "decision": record})
    return results


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic agent-component routing example."
    )
    parser.add_argument(
        "--input",
        dest="request_text",
        help="Single input string to route. If omitted, runs all built-in fixtures.",
    )
    parser.add_argument(
        "--mode",
        choices=("refactored", "baseline", "compare"),
        default="refactored",
        help="Run the refactored router (default), baseline router, or equivalence check.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for the routing lab example."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s:%(name)s:%(message)s",
    )
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.mode == "compare":
        cases = (
            [{"id": "cli_input", "input": args.request_text}]
            if args.request_text is not None
            else DEFAULT_FIXTURES
        )
        comparison = compare_baseline_and_refactored(cases)
        print(json.dumps(comparison, indent=2))
        return 0 if comparison["all_equivalent"] else 1

    use_baseline = args.mode == "baseline"
    router_fn = route_request_baseline if use_baseline else route_request

    if args.request_text is not None:
        output: Any = router_fn(args.request_text)
    else:
        output = run_fixtures(use_baseline=use_baseline)

    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
