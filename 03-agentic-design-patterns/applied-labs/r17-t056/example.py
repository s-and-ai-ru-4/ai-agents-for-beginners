"""Bounded local example of deterministic agent-component routing (baseline).

This module demonstrates core concepts from Lesson 03 (AI Agentic Design
Principles): explicit routing rules, ambiguity resolution, fallback handling,
and auditable decision records.

All routing and handlers here are local, deterministic Python standard-library
simulations. No LLM, API key, external service, or network call is used.
"""

from __future__ import annotations

import argparse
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


def route_request(
    request_text: str,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    """Route a user request using baseline inline rule matching and dispatch.

    Args:
        request_text: Incoming user request string.
        logger: Optional logger used to audit the selected routing rule.

    Returns:
        A deterministic, auditable decision record dictionary.

    Raises:
        TypeError: If ``request_text`` is not a ``str``.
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
        # Explicit priority rule: help (1) takes precedence over calculate (2),
        # regardless of the order in which keywords appear in the input text.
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


def run_fixtures(
    fixtures: list[dict[str, str]] | None = None,
    logger: logging.Logger | None = None,
) -> list[dict[str, Any]]:
    """Run the router across all deterministic fixture cases."""
    cases = fixtures if fixtures is not None else DEFAULT_FIXTURES
    results: list[dict[str, Any]] = []
    for case in cases:
        record = route_request(case["input"], logger=logger)
        results.append({"id": case["id"], "decision": record})
    return results


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic agent-component routing example (baseline)."
    )
    parser.add_argument(
        "--input",
        dest="request_text",
        help="Single input string to route. If omitted, runs all built-in fixtures.",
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

    if args.request_text is not None:
        output: Any = route_request(args.request_text)
    else:
        output = run_fixtures()

    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
