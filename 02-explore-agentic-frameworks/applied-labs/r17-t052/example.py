"""R17-T052: agent-component routing (local simulation, standard library only).

Contract
  help      -> support
  calculate -> calculator
  unknown   -> fallback
Ambiguity: if several rules match, the rule listed FIRST in RULES wins
(priority: help_keyword > calculate_keyword). The chosen rule is recorded in a
decision record and logged, so every routing decision is auditable.

SIMULATION: handlers are mocks. No model, network, GPU or device is used.
"""
from __future__ import annotations

import logging
import operator
import re
from dataclasses import dataclass, asdict
from typing import Optional

log = logging.getLogger("r17_t052")

ARITH = re.compile(r"(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)")
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}


@dataclass(frozen=True)
class Rule:
    name: str
    handler: str
    keywords: frozenset
    pattern: Optional[re.Pattern] = None

    def matches(self, text: str) -> bool:
        words = set(re.findall(r"[a-z]+", text.lower()))  # whole words only
        return bool(words & self.keywords) or bool(self.pattern and self.pattern.search(text))


# ORDER = PRIORITY. Earlier rules win when intent is ambiguous.
RULES = (
    Rule("help_keyword", "support", frozenset({"help", "support", "assist"})),
    Rule("calculate_keyword", "calculator",
         frozenset({"calculate", "compute", "sum", "add", "multiply"}), ARITH),
)
FALLBACK_RULE = "fallback_default"


@dataclass(frozen=True)
class Decision:
    request: str
    matched_rules: tuple
    chosen_rule: str
    handler: str
    reason: str


def route(request: str, audit_log: Optional[list] = None) -> Decision:
    if not isinstance(request, str):
        raise TypeError("request must be a string")
    matched = tuple(r for r in RULES if r.matches(request))
    if matched:
        chosen = matched[0]
        names = tuple(r.name for r in matched)
        reason = ("single match" if len(matched) == 1
                  else f"ambiguous {list(names)}; priority picks {chosen.name}")
        decision = Decision(request, names, chosen.name, chosen.handler, reason)
    else:
        decision = Decision(request, (), FALLBACK_RULE, "fallback", "no rule matched")
    log.info("routing decision: %s", asdict(decision))
    if audit_log is not None:
        audit_log.append(asdict(decision))
    return decision


def support_handler(request: str) -> str:
    return f"support: ticket opened for '{request.strip()}'"


def calculator_handler(request: str) -> str:
    m = ARITH.search(request)
    if not m:
        return "calculator: error: no arithmetic expression found"
    a, op, b = float(m.group(1)), m.group(2), float(m.group(3))
    if op == "/" and b == 0:
        return "calculator: error: division by zero"
    return f"calculator: {OPS[op](a, b):g}"


def fallback_handler(request: str) -> str:
    return "fallback: sorry, I can't handle that request"


HANDLERS = {"support": support_handler, "calculator": calculator_handler,
            "fallback": fallback_handler}


def handle(request: str, audit_log: Optional[list] = None):
    decision = route(request, audit_log)
    return decision, HANDLERS[decision.handler](request)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for text in ["I need help", "calculate 2 + 3", "what is the weather",
                 "help me calculate 2 + 3", "10 / 0"]:
        d, out = handle(text)
        print(f"{text!r:32} -> {d.handler:10} rule={d.chosen_rule:18} output={out}")