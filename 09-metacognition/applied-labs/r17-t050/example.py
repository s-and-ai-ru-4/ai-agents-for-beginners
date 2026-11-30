"""R17-T050: confidence-gated escalation, runnable concept example
(local simulation, standard library only).

Contract
  - confidence >= 0.8 AND evidence_count >= 2  -> "answer"
  - confidence < 0.8 (e.g. 0.79) OR evidence_count < 2 -> "review"
  - confidence outside 0..1 (or NaN) is REJECTED with ConfidenceRangeError.

SIMULATION: confidence and evidence counts are supplied as plain numbers.
No model, network or real service produces them here.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

CONFIDENCE_THRESHOLD = 0.8
EVIDENCE_THRESHOLD = 2

# Each public input/output of this example, connected to the lesson concept.
CONCEPT_MAP = {
    "confidence": "Uncertainty: the agent's own estimate (0..1) of how likely its answer is right.",
    "evidence_count": "Evidence sufficiency: how many supporting items back the answer.",
    "action": "Decision threshold: the outcome of comparing both inputs with their thresholds.",
    "answer": "Threshold met: the agent is allowed to respond on its own.",
    "review": "Escalation: the agent recognises its limits and hands off to a human.",
    "reason": "Self-explanation: why the agent chose that action (a metacognitive trace).",
    "ConfidenceRangeError": "Input validation: an impossible confidence is a bug, not low confidence.",
}


class ConfidenceRangeError(ValueError):
    pass


@dataclass(frozen=True)
class Decision:
    action: str            # "answer" or "review"
    reason: str
    confidence: float
    evidence_count: int


def decide(confidence, evidence_count) -> Decision:
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise TypeError("confidence must be a number")
    if math.isnan(confidence) or not 0.0 <= confidence <= 1.0:
        raise ConfidenceRangeError(f"confidence {confidence!r} outside 0..1")
    if isinstance(evidence_count, bool) or not isinstance(evidence_count, int) or evidence_count < 0:
        raise ValueError("evidence_count must be a non-negative integer")

    reasons = []
    if confidence < CONFIDENCE_THRESHOLD:
        reasons.append("low_confidence")
    if evidence_count < EVIDENCE_THRESHOLD:
        reasons.append("insufficient_evidence")
    if reasons:
        return Decision("review", "+".join(reasons), confidence, evidence_count)
    return Decision("answer", "thresholds_met", confidence, evidence_count)


FIXTURE = [
    {"id": "strong",       "confidence": 0.92, "evidence": 3},
    {"id": "boundary",     "confidence": 0.80, "evidence": 2},
    {"id": "just_below",   "confidence": 0.79, "evidence": 2},
    {"id": "one_evidence", "confidence": 0.95, "evidence": 1},
    {"id": "both_weak",    "confidence": 0.50, "evidence": 0},
    {"id": "invalid",      "confidence": 1.20, "evidence": 2},
]


def main() -> None:
    for item in FIXTURE:
        head = f"{item['id']} | confidence={item['confidence']:.2f} | evidence={item['evidence']}"
        try:
            d = decide(item["confidence"], item["evidence"])
            print(f"{head} | {d.action} | {d.reason}")
        except ConfidenceRangeError as e:
            print(f"{head} | REJECTED | {e}")
    print()
    print("Concept map:")
    for name, meaning in CONCEPT_MAP.items():
        print(f"  {name}: {meaning}")


if __name__ == "__main__":
    main()