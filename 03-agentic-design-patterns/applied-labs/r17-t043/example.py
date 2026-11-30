"""R17-T043: route requests to named handlers with an auditable decision record.

Lesson: 03-agentic-design-patterns ("AI Agentic Design Principles").

Contract
--------
* ``help``      -> ``support`` handler
* ``calculate`` -> ``calculator`` handler
* anything else -> ``fallback`` handler
* When more than one intent is detected (ambiguous request), the rule that is
  first in ``RULES`` wins. Documented priority: ``help`` before ``calculate``,
  so a person who asks for help reaches support even if they also mention a
  calculation.
* Every call appends a ``Decision`` to the router's audit log: the request,
  the detected intents, every matching rule, the chosen rule, the handler and
  the reason.

Offline service adapter
-----------------------
In a real agent, intent detection is an external dependency: an LLM or a
language-understanding service. Here it sits behind one callable interface,
``IntentDetector = Callable[[str], list[str]]``. ``keyword_detector`` is the
deterministic local adapter used by default. A real service adapter could be
passed in instead without changing ``Router``.

SIMULATION ONLY. The local adapter matches keywords. It does NOT establish the
behaviour of any real service: its accuracy on free-form text, its latency,
timeouts, rate limits, authentication, cost, non-determinism, confidence
scores or handling of other languages. Those need separate testing against the
real service with its own credentials. This task does not need them.

Run:  python3 03-agentic-design-patterns/applied-labs/r17-t043/example.py
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from typing import Callable

IntentDetector = Callable[[str], list[str]]
Handler = Callable[[str], str]

# Priority order: earlier rules win when several intents are detected.
RULES: list[tuple[str, str]] = [
    ("help", "support"),
    ("calculate", "calculator"),
]
FALLBACK = "fallback"

# Keywords used by the local adapter only.
KEYWORDS: dict[str, tuple[str, ...]] = {
    "help": ("help", "support", "stuck"),
    "calculate": ("calculate", "compute", "sum", "add"),
}


def keyword_detector(text: str) -> list[str]:
    """Deterministic local adapter: return intents whose keywords appear in text."""
    words = set(re.findall(r"[a-z]+", text.lower()))
    return [intent for intent, keys in KEYWORDS.items() if words & set(keys)]


def support(text: str) -> str:
    return f"support: a person will follow up on {text!r}"


def calculator(text: str) -> str:
    return f"calculator: queued {text!r} for the calculator tool"


def fallback(text: str) -> str:
    return f"fallback: no rule matched {text!r}; please rephrase"


HANDLERS: dict[str, Handler] = {"support": support, "calculator": calculator, FALLBACK: fallback}


@dataclass(frozen=True)
class Decision:
    request: str
    detected: tuple[str, ...]
    matched_rules: tuple[str, ...]
    chosen_rule: str | None
    handler: str
    reason: str
    output: str


@dataclass
class Router:
    detect: IntentDetector = keyword_detector
    rules: list[tuple[str, str]] = field(default_factory=lambda: list(RULES))
    handlers: dict[str, Handler] = field(default_factory=lambda: dict(HANDLERS))
    audit_log: list[Decision] = field(default_factory=list)

    def route(self, request: str) -> Decision:
        if not isinstance(request, str):
            raise TypeError(f"request must be str, got {type(request).__name__}")
        try:
            detected = tuple(self.detect(request))
            error = None
        except Exception as exc:  # the external dependency failed
            detected, error = (), f"detector error: {type(exc).__name__}: {exc}"

        matched = tuple(intent for intent, _ in self.rules if intent in detected)
        if error:
            chosen, handler, reason = None, FALLBACK, error
        elif not matched:
            chosen, handler = None, FALLBACK
            reason = f"no rule for detected intents {list(detected)}"
        else:
            chosen = matched[0]
            handler = dict(self.rules)[chosen]
            reason = ("single rule matched" if len(matched) == 1 else
                      f"ambiguous {list(matched)}; priority picks {chosen!r}")

        decision = Decision(request, detected, matched, chosen, handler, reason,
                            self.handlers[handler](request))
        self.audit_log.append(decision)
        return decision


# Inputs and expected handler / chosen rule.
FIXTURES: list[tuple[str, str, str | None]] = [
    ("I need help with my booking", "support", "help"),
    ("please calculate 2 + 3", "calculator", "calculate"),
    ("what is the weather in Paris", FALLBACK, None),
    ("help me calculate my refund", "support", "help"),  # ambiguous
    ("", FALLBACK, None),  # smallest input
]


def main() -> int:
    print("R17-T043 intent routing (simulation; local keyword adapter, no real service)")
    router = Router()
    ok = True
    for text, want_handler, want_rule in FIXTURES:
        d = router.route(text)
        good = d.handler == want_handler and d.chosen_rule == want_rule
        ok &= good
        print(f"{text!r:34} expected={want_handler:<10} actual={d.handler:<10} "
              f"rule={d.chosen_rule!s:<9} {'yes' if good else 'NO'}  ({d.reason})")
    print(f"audit log entries: {len(router.audit_log)}")
    print("all cases agree" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
