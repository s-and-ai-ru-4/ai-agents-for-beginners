"""Deterministic agent-component routing and 3-configuration evaluation lab.

This module extends Lesson 03 (AI Agentic Design Principles) using only the
Python 3 standard library. It implements a deterministic request router with:
- Explicit whole-word, case-insensitive routing rules (help -> support,
  calculate -> calculator, unknown/empty -> fallback)
- Documented ambiguity priority (support priority 1 > calculator priority 2)
- Auditable decision records and structured rule logging
- A controlled 3-configuration local evaluation experiment on a fixed dataset

Simulation disclaimer:
    All handlers and metrics here belong to a bounded local simulation. No AI
    model, LLM, API key, GPU, or external service is used, and results do not
    represent real-world model accuracy.
"""

from __future__ import annotations

import argparse
import dataclasses
import functools
import json
import logging
import re
import sys
import time
from typing import Any


@dataclasses.dataclass(frozen=True)
class RouterConfig:
    """Configuration defining explicit intent keywords and ambiguity policy."""

    name: str
    description: str
    support_keywords: tuple[str, ...]
    calculator_keywords: tuple[str, ...]
    ambiguity_policy: str  # "priority_support" or "fallback"


CONFIGURATIONS: dict[str, RouterConfig] = {
    "strict_fallback_on_ambiguity": RouterConfig(
        name="strict_fallback_on_ambiguity",
        description=(
            "Whole-word single keywords ('help', 'calculate'); routes "
            "ambiguous dual-intent inputs conservatively to fallback."
        ),
        support_keywords=("help",),
        calculator_keywords=("calculate",),
        ambiguity_policy="fallback",
    ),
    "strict_priority": RouterConfig(
        name="strict_priority",
        description=(
            "Default contract: whole-word single keywords ('help', 'calculate') "
            "with priority rule support (1) > calculator (2) > fallback (99)."
        ),
        support_keywords=("help",),
        calculator_keywords=("calculate",),
        ambiguity_policy="priority_support",
    ),
    "expanded_priority": RouterConfig(
        name="expanded_priority",
        description=(
            "Whole-word expanded keywords (support: help/assist/support; "
            "calculator: calculate/compute/sum) with support > calculator priority."
        ),
        support_keywords=("help", "assist", "support"),
        calculator_keywords=("calculate", "compute", "sum"),
        ambiguity_policy="priority_support",
    ),
}

DEFAULT_CONFIG = CONFIGURATIONS["strict_priority"]

EVALUATION_DATASET: list[dict[str, str]] = [
    {
        "id": "normal_help",
        "category": "normal",
        "input": "I need help resetting my password.",
        "expected_handler": "support",
    },
    {
        "id": "normal_calculate",
        "category": "normal",
        "input": "Please calculate 25 * 4.",
        "expected_handler": "calculator",
    },
    {
        "id": "case_insensitive_help",
        "category": "case_insensitive",
        "input": "HELP! My account is locked.",
        "expected_handler": "support",
    },
    {
        "id": "case_insensitive_calculate",
        "category": "case_insensitive",
        "input": "CALCULATE the tax on 100.",
        "expected_handler": "calculator",
    },
    {
        "id": "ambiguous_help_first",
        "category": "ambiguous",
        "input": "Can you help me calculate the travel cost?",
        "expected_handler": "support",
    },
    {
        "id": "ambiguous_calculate_first",
        "category": "ambiguous",
        "input": "Calculate the travel cost and help me review it.",
        "expected_handler": "support",
    },
    {
        "id": "unknown_weather",
        "category": "unknown",
        "input": "What is the weather forecast today?",
        "expected_handler": "fallback",
    },
    {
        "id": "boundary_substring_helpful",
        "category": "boundary_whole_word",
        "input": "That guide was helpful, thank you.",
        "expected_handler": "fallback",
    },
    {
        "id": "boundary_substring_recalculate",
        "category": "boundary_whole_word",
        "input": "We may recalculate using a calculator later.",
        "expected_handler": "fallback",
    },
    {
        "id": "boundary_empty_whitespace",
        "category": "boundary_empty",
        "input": "   \n\t",
        "expected_handler": "fallback",
    },
    {
        "id": "paraphrase_assist",
        "category": "paraphrase",
        "input": "Please assist me with my workspace setup.",
        "expected_handler": "support",
    },
    {
        "id": "paraphrase_compute",
        "category": "paraphrase",
        "input": "Compute 18 + 24 for the invoice.",
        "expected_handler": "calculator",
    },
    {
        "id": "false_positive_polysemy",
        "category": "boundary_polysemy",
        "input": "Does this browser support offline mode?",
        "expected_handler": "fallback",
    },
]


@functools.lru_cache(maxsize=64)
def _keyword_pattern(keyword: str) -> re.Pattern[str]:
    """Compile and cache a case-insensitive whole-word regex for a keyword."""
    return re.compile(rf"\b{re.escape(keyword)}\b")


def _match_whole_words(text: str, keywords: tuple[str, ...]) -> list[str]:
    """Return keywords that match as whole words in normalized lowercase text."""
    matched: list[str] = []
    for keyword in keywords:
        if _keyword_pattern(keyword).search(text):
            matched.append(keyword)
    return matched


def route_request(
    request_text: str,
    config: RouterConfig | None = None,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    """Route a request deterministically and return an auditable decision record.

    Args:
        request_text: User request string.
        config: Router configuration; defaults to ``DEFAULT_CONFIG``
            (``strict_priority``).
        logger: Optional logger for recording the chosen routing rule.

    Returns:
        Deterministic dictionary documenting matched rules, selected handler,
        priority, ambiguity status, reason, and simulated handler output.

    Raises:
        TypeError: If ``request_text`` is not a ``str``.
        ValueError: If ``config.ambiguity_policy`` is unsupported.
    """
    if not isinstance(request_text, str):
        raise TypeError("request_text must be a str")

    cfg = config or DEFAULT_CONFIG
    if cfg.ambiguity_policy not in ("priority_support", "fallback"):
        raise ValueError(f"Unsupported ambiguity_policy: {cfg.ambiguity_policy!r}")

    active_logger = logger or logging.getLogger("r17_t059.router")
    normalized_input = request_text.strip().lower()

    if not normalized_input:
        selected_rule = "empty_input->fallback"
        selected_handler = "fallback"
        priority = 99
        matched_intents: list[str] = []
        matched_rules: list[str] = []
        is_ambiguous = False
        reason = (
            "Input is empty or whitespace-only; routed via "
            "'empty_input->fallback' (priority 99) to handler 'fallback'."
        )
    else:
        support_hits = _match_whole_words(normalized_input, cfg.support_keywords)
        calc_hits = _match_whole_words(normalized_input, cfg.calculator_keywords)

        matched_intents = []
        matched_rules = []
        if support_hits:
            matched_intents.append("support")
            matched_rules.extend(f"{kw}->support" for kw in support_hits)
        if calc_hits:
            matched_intents.append("calculator")
            matched_rules.extend(f"{kw}->calculator" for kw in calc_hits)

        is_ambiguous = bool(support_hits and calc_hits)

        if is_ambiguous:
            if cfg.ambiguity_policy == "priority_support":
                selected_rule = f"{support_hits[0]}->support"
                selected_handler = "support"
                priority = 1
                reason = (
                    f"Ambiguous input matched {matched_rules}; resolved by "
                    "priority rule support (1) > calculator (2) > fallback (99), "
                    f"selecting '{selected_rule}'."
                )
            else:
                selected_rule = "ambiguous->fallback"
                selected_handler = "fallback"
                priority = 99
                reason = (
                    f"Ambiguous input matched {matched_rules}; conservative "
                    "ambiguity_policy='fallback' routed to 'fallback'."
                )
        elif support_hits:
            selected_rule = f"{support_hits[0]}->support"
            selected_handler = "support"
            priority = 1
            reason = (
                f"Matched whole-word keyword '{support_hits[0]}'; selected "
                f"rule '{selected_rule}' (priority 1) and handler 'support'."
            )
        elif calc_hits:
            selected_rule = f"{calc_hits[0]}->calculator"
            selected_handler = "calculator"
            priority = 2
            reason = (
                f"Matched whole-word keyword '{calc_hits[0]}'; selected "
                f"rule '{selected_rule}' (priority 2) and handler 'calculator'."
            )
        else:
            selected_rule = "default->fallback"
            selected_handler = "fallback"
            priority = 99
            reason = (
                "No configured whole-word keyword matched; routed via "
                "'default->fallback' (priority 99) to handler 'fallback'."
            )

    active_logger.info(
        "config=%s rule=%s handler=%s priority=%d ambiguous=%s matched=%s",
        cfg.name,
        selected_rule,
        selected_handler,
        priority,
        is_ambiguous,
        ",".join(matched_rules) if matched_rules else "none",
    )

    if selected_handler == "support":
        simulated_response = (
            "[SIMULATED support handler] Support stub accepted request: "
            f"{normalized_input!r} (no LLM or live helpdesk invoked)."
        )
    elif selected_handler == "calculator":
        simulated_response = (
            "[SIMULATED calculator handler] Calculator stub accepted request: "
            f"{normalized_input!r} (no expression evaluator or LLM invoked)."
        )
    else:
        display_input = normalized_input if normalized_input else "<empty>"
        simulated_response = (
            "[SIMULATED fallback handler] Fallback stub handled unrouted "
            f"request: {display_input!r} (no LLM or live service invoked)."
        )

    return {
        "config_name": cfg.name,
        "input": request_text,
        "normalized_input": normalized_input,
        "matched_intents": matched_intents,
        "matched_rules": matched_rules,
        "selected_rule": selected_rule,
        "selected_handler": selected_handler,
        "priority": priority,
        "ambiguity_policy": cfg.ambiguity_policy,
        "ambiguous": is_ambiguous,
        "reason": reason,
        "simulated": True,
        "simulated_response": simulated_response,
    }


def evaluate_configuration(
    config: RouterConfig,
    dataset: list[dict[str, str]] | None = None,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    """Evaluate one configuration across the fixed local dataset."""
    cases = dataset if dataset is not None else EVALUATION_DATASET
    correct_count = 0
    incorrect_count = 0
    fallback_count = 0
    ambiguous_count = 0
    ambiguous_priority_resolved_count = 0
    per_case: list[dict[str, Any]] = []

    # Pre-compile patterns for this configuration before timing so Config 1
    # does not pay cold regex compilation overhead relative to Config 2 and 3.
    for kw in config.support_keywords + config.calculator_keywords:
        _keyword_pattern(kw)

    start_ns = time.perf_counter_ns()
    for case in cases:
        decision = route_request(case["input"], config=config, logger=logger)
        is_correct = decision["selected_handler"] == case["expected_handler"]
        if is_correct:
            correct_count += 1
        else:
            incorrect_count += 1
        if decision["selected_handler"] == "fallback":
            fallback_count += 1
        if decision["ambiguous"]:
            ambiguous_count += 1
            if decision["selected_handler"] == "support":
                ambiguous_priority_resolved_count += 1

        per_case.append(
            {
                "id": case["id"],
                "category": case["category"],
                "input": case["input"],
                "expected_handler": case["expected_handler"],
                "actual_handler": decision["selected_handler"],
                "selected_rule": decision["selected_rule"],
                "ambiguous": decision["ambiguous"],
                "correct": is_correct,
            }
        )
    elapsed_ms = round((time.perf_counter_ns() - start_ns) / 1_000_000, 4)

    total_cases = len(cases)
    fixture_correctness_pct = (
        round((correct_count / total_cases) * 100.0, 1) if total_cases else 0.0
    )

    return {
        "config_name": config.name,
        "description": config.description,
        "support_keywords": list(config.support_keywords),
        "calculator_keywords": list(config.calculator_keywords),
        "ambiguity_policy": config.ambiguity_policy,
        "total_cases": total_cases,
        "correct_count": correct_count,
        "incorrect_count": incorrect_count,
        "fixture_correctness_pct": fixture_correctness_pct,
        "fallback_count": fallback_count,
        "ambiguous_count": ambiguous_count,
        "ambiguous_resolved_to_support": ambiguous_priority_resolved_count,
        "elapsed_ms": elapsed_ms,
        "cases": per_case,
        "simulated": True,
    }


def run_experiment(
    dataset: list[dict[str, str]] | None = None,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    """Run the controlled 3-configuration evaluation on the fixed dataset."""
    cases = dataset if dataset is not None else EVALUATION_DATASET
    results = [
        evaluate_configuration(cfg, dataset=cases, logger=logger)
        for cfg in CONFIGURATIONS.values()
    ]
    return {
        "dataset_size": len(cases),
        "configurations_compared": len(results),
        "results": results,
        "simulated": True,
        "simulation_note": (
            "Local deterministic evaluation experiment only; percentages measure "
            "match against this fixed 13-case fixture, not real-world AI accuracy."
        ),
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic agent-component routing and evaluation lab."
    )
    parser.add_argument(
        "--input",
        dest="request_text",
        help="Single request text to route. Omit to run the 3-config evaluation.",
    )
    parser.add_argument(
        "--config",
        choices=tuple(CONFIGURATIONS.keys()),
        help="Optional configuration name (defaults to strict_priority for --input).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for single routing calls and the 3-config evaluation."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s:%(name)s:%(message)s",
    )
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.request_text is not None:
        cfg = CONFIGURATIONS[args.config] if args.config else DEFAULT_CONFIG
        decision = route_request(args.request_text, config=cfg)
        print(json.dumps(decision, indent=2))
        return 0

    if args.config is not None:
        summary = evaluate_configuration(CONFIGURATIONS[args.config])
        print(json.dumps(summary, indent=2))
        return 0

    experiment = run_experiment()
    print(json.dumps(experiment, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
