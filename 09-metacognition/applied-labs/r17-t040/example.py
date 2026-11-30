"""R17-T040: confidence-gated escalation (answer or send for review).

Lesson: 09-metacognition ("Metacognition in AI Agents").

Contract
--------
An agent has a result with a self-reported ``confidence`` and a count of
supporting ``evidence`` items. Before it answers, it checks itself:

* ``confidence >= 0.8`` **and** ``evidence >= 2``  -> ``"answer"``
* otherwise (for example 0.79, or only one evidence item) -> ``"review"``
* ``confidence`` outside 0..1 (or NaN, or not a number) -> rejected with
  ``ValueError`` / ``TypeError``. ``evidence`` must be an int >= 0.

Both thresholds are inclusive. Values are compared exactly as given and are
not rounded (see applied question 3).

SIMULATION ONLY. Confidence and evidence values are typed into the fixture.
No model produces them, so this lab makes no claim about how well any model's
confidence is calibrated.

Run:  python3 09-metacognition/applied-labs/r17-t040/example.py
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass

CONFIDENCE_THRESHOLD = 0.8
EVIDENCE_THRESHOLD = 2


@dataclass(frozen=True)
class Decision:
    action: str            # "answer" or "review"
    reasons: tuple[str, ...]


def decide(confidence: float, evidence: int) -> Decision:
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise TypeError("confidence must be a number")
    if math.isnan(confidence) or not 0.0 <= confidence <= 1.0:
        raise ValueError(f"confidence must be within 0..1, got {confidence!r}")
    if isinstance(evidence, bool) or not isinstance(evidence, int):
        raise TypeError("evidence must be an int")
    if evidence < 0:
        raise ValueError("evidence must be >= 0")

    reasons = []
    if confidence < CONFIDENCE_THRESHOLD:
        reasons.append(f"confidence {confidence} < {CONFIDENCE_THRESHOLD}")
    if evidence < EVIDENCE_THRESHOLD:
        reasons.append(f"evidence {evidence} < {EVIDENCE_THRESHOLD}")
    if reasons:
        return Decision("review", tuple(reasons))
    return Decision("answer", ("both thresholds met",))


def outcome(confidence, evidence) -> str:
    """Return the action, or the name of the error for rejected input."""
    try:
        return decide(confidence, evidence).action
    except (TypeError, ValueError) as exc:
        return type(exc).__name__


# (description, confidence, evidence, expected)
FIXTURES = [
    ("both thresholds met exactly", 0.8, 2, "answer"),
    ("comfortably above", 0.95, 5, "answer"),
    ("confidence 0.79", 0.79, 2, "review"),
    ("one evidence item", 0.9, 1, "review"),
    ("no evidence", 1.0, 0, "review"),
    ("both below", 0.5, 1, "review"),
    ("lowest valid confidence", 0.0, 3, "review"),
    ("confidence above 1", 1.01, 3, "ValueError"),
    ("confidence below 0", -0.1, 3, "ValueError"),
    ("confidence given as percent", 80, 3, "ValueError"),
    ("confidence NaN", float("nan"), 3, "ValueError"),
    ("negative evidence", 0.9, -1, "ValueError"),
]


# Three applied questions. Each factual answer has an executable check in
# test_example.py (class AppliedQuestions) and is also checked in main().
QUESTIONS = [
    {
        "id": "Q1 predict",
        "question": "A result has confidence 0.95 and one evidence item. What does decide() return?",
        "answer": "review",
        "rationale": "Both thresholds must hold. High confidence does not make up for "
                     "missing evidence, so the evidence rule sends it to review.",
        "check": lambda: decide(0.95, 1).action == "review",
    },
    {
        "id": "Q2 diagnose",
        "question": "A teammate wrote `confidence > 0.8`. Which fixture fails, and why?",
        "answer": "'both thresholds met exactly' (0.8, 2) returns review instead of answer",
        "rationale": "The contract says >= 0.8. A strict > excludes the boundary value "
                     "itself. Every other fixture gives the same result with either "
                     "operator, so only a test at exactly 0.8 reveals the bug.",
        "check": lambda: [d for d, c, e, x in FIXTURES
                          if x in ("answer", "review")
                          and ("answer" if c > 0.8 and e >= 2 else "review") != x]
                         == ["both thresholds met exactly"],
    },
    {
        "id": "Q3 boundary policy",
        "question": "Should a computed confidence of 0.7 + 0.1 be answered?",
        "answer": "No: it is 0.7999999999999999 in floating point, so it goes to review. "
                  "Policy: compare the value as given, without rounding.",
        "rationale": "Rounding would quietly lower the threshold. Sending a value that is "
                     "a little below 0.8 to review is the safe failure, because a person "
                     "checks it. A system that wants 0.7 + 0.1 to count as 0.8 should "
                     "round where it computes the confidence and document that choice.",
        "check": lambda: (0.7 + 0.1 < 0.8) and decide(0.7 + 0.1, 2).action == "review",
    },
]


def main() -> int:
    print("R17-T040 confidence-gated escalation (simulation; values are typed, not model output)")
    print(f"answer if confidence >= {CONFIDENCE_THRESHOLD} and evidence >= {EVIDENCE_THRESHOLD}")
    ok = True
    for desc, conf, ev, expected in FIXTURES:
        actual = outcome(conf, ev)
        good = actual == expected
        ok &= good
        print(f"{desc:<30} confidence={conf!s:<5} evidence={ev:<3} expected={expected:<10} "
              f"actual={actual:<10} {'yes' if good else 'NO'}")
    print()
    for q in QUESTIONS:
        passed = q["check"]()
        ok &= passed
        print(f"{q['id']}: {q['question']}\n  answer: {q['answer']}\n  check: "
              f"{'pass' if passed else 'FAIL'}")
    print("all cases agree" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
