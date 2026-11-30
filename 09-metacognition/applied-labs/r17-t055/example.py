"""R17-T055: confidence-gated escalation behind a callable interface
(local simulation, standard library only).

Contract
  - confidence >= 0.8 AND evidence_count >= 2  -> "answer"
  - confidence < 0.8 (e.g. 0.79) OR evidence_count < 2 -> "review"
  - confidence outside 0..1 (or NaN) is REJECTED with ConfidenceRangeError.
Interface
  - The external dependency is any callable: ServiceFn = Callable[[str], dict]
    returning {"confidence": float, "evidence": [..]}.
  - local_adapter is the deterministic offline adapter used here.
Failure policy (fail closed): service error or malformed response -> "review".

SIMULATION: no model, network or real service is used.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass
from typing import Callable, Optional

CONFIDENCE_THRESHOLD = 0.8
EVIDENCE_THRESHOLD = 2

ServiceFn = Callable[[str], dict]

# What this mock does NOT establish about a real service.
MOCK_LIMITS = (
    "Real confidence calibration: a real model's 0.9 need not mean 90% correct.",
    "Evidence quality: counting items says nothing about relevance or correctness.",
    "Latency, timeouts, rate limits, retries and cost of a real service.",
    "Authentication, outages, and response-schema changes in a real service.",
    "Non-determinism: a real service may return different values for the same query.",
)


class ConfidenceRangeError(ValueError):
    pass


class ServiceError(RuntimeError):
    pass


@dataclass(frozen=True)
class Decision:
    action: str            # "answer" or "review"
    reason: str
    confidence: Optional[float]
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


FIXTURE_RESPONSES = {
    "high":            {"confidence": 0.92, "evidence": ["doc1", "doc2", "doc3"]},
    "exact_threshold": {"confidence": 0.80, "evidence": ["doc1", "doc2"]},
    "just_below":      {"confidence": 0.79, "evidence": ["doc1", "doc2"]},
    "one_evidence":    {"confidence": 0.95, "evidence": ["doc1"]},
    "out_of_range":    {"confidence": 1.20, "evidence": ["doc1", "doc2"]},
}


def local_adapter(query: str) -> dict:
    """Deterministic offline adapter: looks the query up in a fixed table."""
    try:
        return copy.deepcopy(FIXTURE_RESPONSES[query])
    except KeyError:
        raise ServiceError(f"no fixture for {query!r}")


def route(query: str, service: ServiceFn = local_adapter) -> Decision:
    try:
        response = service(query)
    except ServiceError:
        return Decision("review", "service_unavailable", None, 0)
    try:
        confidence = response["confidence"]
        evidence = response["evidence"]
    except (KeyError, TypeError):
        return Decision("review", "malformed_response", None, 0)
    if not isinstance(evidence, (list, tuple)):
        return Decision("review", "malformed_response", None, 0)
    return decide(confidence, len(evidence))


if __name__ == "__main__":
    for q in FIXTURE_RESPONSES:
        try:
            print(f"{q:16} -> {route(q)}")
        except ConfidenceRangeError as e:
            print(f"{q:16} -> REJECTED: {e}")
    print(f"{'unknown_query':16} -> {route('nope')}")
    print("This mock does NOT establish:")
    for item in MOCK_LIMITS:
        print(" -", item)