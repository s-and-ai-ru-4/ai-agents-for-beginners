"""SIMULATION / MOCK — invented local teaching fixtures, no Foundry Local or real model.

Model-manifest selection scenario assessment for R17-T030.
Uses pure Python standard library only: no model download, no Foundry Local,
no GPU/NPU, no API keys, and no network access. All RAM and context numbers are
invented teaching fixtures, not claims about real models or hardware.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

# Invented teaching fixtures (not claims about real models or hardware).
FIXTURE_MANIFEST: list[dict[str, Any]] = [
    {"model_id": "A", "ram_gb": 4, "max_context": 2048},
    {"model_id": "B", "ram_gb": 8, "max_context": 4096},
]


def _validate_positive_int(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"Invalid {label} {value!r}: must be a positive integer.")
    return value


def select_eligible_models(
    manifest: Iterable[dict[str, Any]],
    ram_budget_gb: int,
    requested_context: int,
) -> dict[str, Any]:
    """Select eligible models from a synthetic manifest and explain exclusions.

    Args:
        manifest: Iterable of synthetic model entries containing ``model_id``,
            ``ram_gb``, and ``max_context``.
        ram_budget_gb: Available RAM budget in GB (must be a positive int).
        requested_context: Required context length in tokens (must be positive).

    Returns:
        Dictionary with ``ram_budget_gb``, ``requested_context``, ``admitted``
        (list of eligible ``model_id`` strings), and ``excluded`` (list of
        dicts with ``model_id``, ``ram_gb``, ``max_context``, and ``reasons``).
    """
    budget = _validate_positive_int(ram_budget_gb, "ram_budget_gb")
    req_ctx = _validate_positive_int(requested_context, "requested_context")

    admitted: list[str] = []
    excluded: list[dict[str, Any]] = []

    for entry in manifest:
        model_id = entry.get("model_id")
        if not isinstance(model_id, str) or not model_id:
            raise ValueError(f"Invalid model_id in manifest entry: {entry!r}")
        ram_gb = _validate_positive_int(entry.get("ram_gb"), f"{model_id}.ram_gb")
        max_context = _validate_positive_int(
            entry.get("max_context"), f"{model_id}.max_context"
        )

        reasons: list[str] = []
        if ram_gb > budget:
            reasons.append(f"ram_exceeded: needs {ram_gb}GB > budget {budget}GB")
        if max_context < req_ctx:
            reasons.append(
                f"context_insufficient: max {max_context} < requested {req_ctx}"
            )

        if reasons:
            excluded.append(
                {
                    "model_id": model_id,
                    "ram_gb": ram_gb,
                    "max_context": max_context,
                    "reasons": reasons,
                }
            )
        else:
            admitted.append(model_id)

    return {
        "ram_budget_gb": budget,
        "requested_context": req_ctx,
        "admitted": admitted,
        "excluded": excluded,
    }


def check_q1_predict_output() -> bool:
    """Executable check for Question 1 (predict output for RAM6 / context1024)."""
    result = select_eligible_models(
        FIXTURE_MANIFEST, ram_budget_gb=6, requested_context=1024
    )
    assert result["admitted"] == ["A"], f"Expected ['A'], got {result['admitted']}"
    assert len(result["excluded"]) == 1
    excl = result["excluded"][0]
    assert excl["model_id"] == "B"
    assert excl["reasons"] == ["ram_exceeded: needs 8GB > budget 6GB"]
    return True


def check_q2_diagnose_failure() -> bool:
    """Executable check for Question 2 (diagnose empty selection at RAM6 / context3072)."""
    result = select_eligible_models(
        FIXTURE_MANIFEST, ram_budget_gb=6, requested_context=3072
    )
    assert result["admitted"] == [], f"Expected [], got {result['admitted']}"
    by_id = {item["model_id"]: item["reasons"] for item in result["excluded"]}
    assert by_id == {
        "A": ["context_insufficient: max 2048 < requested 3072"],
        "B": ["ram_exceeded: needs 8GB > budget 6GB"],
    }
    return True


def check_q3_boundary_policy() -> bool:
    """Executable check for Question 3 (inclusive exact equality, reject non-positive)."""
    exact = select_eligible_models(
        FIXTURE_MANIFEST, ram_budget_gb=4, requested_context=2048
    )
    assert exact["admitted"] == ["A"], f"Expected ['A'], got {exact['admitted']}"

    for bad_budget, bad_ctx in ((0, 1024), (6, 0), (-1, 1024)):
        raised = False
        try:
            select_eligible_models(
                FIXTURE_MANIFEST, ram_budget_gb=bad_budget, requested_context=bad_ctx
            )
        except ValueError:
            raised = True
        assert raised, f"Expected ValueError for budget={bad_budget}, ctx={bad_ctx}"
    return True


APPLIED_QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "Q1",
        "kind": "predict_output",
        "question": (
            "With fixture A (RAM 4, context 2048) and B (RAM 8, context 4096), "
            "what does budget RAM 6 and requested context 1024 return?"
        ),
        "answer": "Admitted: ['A']; Excluded: ['B'] with reason ram_exceeded (8GB > 6GB).",
        "rationale": (
            "A satisfies both RAM (4 <= 6) and context (2048 >= 1024); "
            "B satisfies context (4096 >= 1024) but exceeds the 6GB RAM budget."
        ),
        "check_name": "check_q1_predict_output",
    },
    {
        "id": "Q2",
        "kind": "diagnose_failure",
        "question": (
            "Why does budget RAM 6 and requested context 3072 admit zero models?"
        ),
        "answer": (
            "A fails context_insufficient (max 2048 < 3072) and "
            "B fails ram_exceeded (needs 8GB > 6GB)."
        ),
        "rationale": (
            "Each model satisfies one constraint and violates the other, "
            "leaving an empty intersection of eligible entries."
        ),
        "check_name": "check_q2_diagnose_failure",
    },
    {
        "id": "Q3",
        "kind": "boundary_policy",
        "question": (
            "What boundary policy applies at exact equality (RAM 4, context 2048) "
            "versus non-positive inputs (RAM <= 0 or context <= 0)?"
        ),
        "answer": (
            "Exact equality is inclusive (admits A at RAM 4 / context 2048), "
            "while non-positive budgets or context requests raise ValueError."
        ),
        "rationale": (
            "A machine whose RAM equals the model requirement can host it under the "
            "synthetic rule, whereas zero/negative constraints are invalid inputs "
            "that must fail loudly instead of silently returning empty matches."
        ),
        "check_name": "check_q3_boundary_policy",
    },
]

QUESTION_CHECKS: dict[str, Callable[[], bool]] = {
    "check_q1_predict_output": check_q1_predict_output,
    "check_q2_diagnose_failure": check_q2_diagnose_failure,
    "check_q3_boundary_policy": check_q3_boundary_policy,
}


def evaluate_all_questions() -> list[dict[str, Any]]:
    """Run all three applied-question executable checks and collect results."""
    outcomes: list[dict[str, Any]] = []
    for item in APPLIED_QUESTIONS:
        fn = QUESTION_CHECKS[item["check_name"]]
        passed = fn()
        outcomes.append(
            {
                "id": item["id"],
                "kind": item["kind"],
                "answer": item["answer"],
                "check_passed": passed,
            }
        )
    return outcomes


def main() -> None:
    print(
        "SIMULATION / MOCK — invented local teaching fixtures, no Foundry Local or real model."
    )
    baseline = select_eligible_models(
        FIXTURE_MANIFEST, ram_budget_gb=6, requested_context=1024
    )
    print(
        f"[selection:RAM6/ctx1024] admitted={baseline['admitted']} "
        f"excluded={[ (e['model_id'], e['reasons']) for e in baseline['excluded'] ]}"
    )
    for outcome in evaluate_all_questions():
        print(
            f"[{outcome['id']}:{outcome['kind']}] check_passed={outcome['check_passed']} "
            f"answer={outcome['answer']}"
        )


if __name__ == "__main__":
    main()
