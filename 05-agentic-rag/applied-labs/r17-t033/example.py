"""LEXICAL TEST DOUBLE / SIMULATION — not a production vector search, no embeddings, no claims about real retrieval quality.

Pure Python standard-library lexical retrieval example for R17-T033.
Demonstrates query normalization, word-overlap scoring, deterministic ranking,
source attribution (doc_id), recorded state traces, and invariant checking.
"""

from __future__ import annotations

import string
from typing import Any

DOCUMENTS: dict[str, str] = {
    "A": "red apple",
    "B": "green apple",
    "C": "blue sky",
}

TRACE_STEPS: tuple[str, ...] = (
    "normalize",
    "score",
    "filter",
    "rank",
    "output",
)

QUERIES: tuple[str, ...] = ("red apple", "ocean", "apple")

_PUNCTUATION = string.punctuation


def normalize(text: str) -> set[str]:
    """Lowercase text, split on whitespace, strip basic punctuation, and return a word set."""
    tokens: set[str] = set()
    for raw_word in text.lower().split():
        cleaned = raw_word.strip(_PUNCTUATION)
        if cleaned:
            tokens.add(cleaned)
    return tokens


def retrieve(
    query: str,
    documents: dict[str, str] = DOCUMENTS,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Retrieve matching documents using lexical word overlap and record a 5-step state trace.

    Returns:
        (results, trace) where ``results`` is a list of
        ``{"doc_id": str, "score": int, "text": str}`` dicts and ``trace`` is a
        list of ``{"step": str, "state": copy}`` snapshots.
    """
    trace: list[dict[str, Any]] = []

    # 1. normalize
    query_tokens = normalize(query)
    doc_tokens = {doc_id: normalize(text) for doc_id, text in documents.items()}
    trace.append(
        {
            "step": "normalize",
            "state": {
                "query_tokens": sorted(query_tokens),
                "doc_tokens": {doc_id: sorted(tokens) for doc_id, tokens in doc_tokens.items()},
            },
        }
    )

    # 2. score (all documents, including 0)
    scores = {doc_id: len(query_tokens & tokens) for doc_id, tokens in doc_tokens.items()}
    trace.append({"step": "score", "state": dict(scores)})

    # 3. filter (exclude score 0)
    filtered_ids = [doc_id for doc_id, score in scores.items() if score > 0]
    trace.append({"step": "filter", "state": list(filtered_ids)})

    # 4. rank (score descending, ties broken by doc_id ascending)
    ranked = sorted(
        ((doc_id, scores[doc_id]) for doc_id in filtered_ids),
        key=lambda item: (-item[1], item[0]),
    )
    trace.append({"step": "rank", "state": list(ranked)})

    # 5. output (source attribution via doc_id)
    results: list[dict[str, Any]] = [
        {"doc_id": doc_id, "score": score, "text": documents[doc_id]}
        for doc_id, score in ranked
    ]
    trace.append({"step": "output", "state": [dict(item) for item in results]})

    return results, trace


def check_invariant(
    trace: list[dict[str, Any]],
    results: list[dict[str, Any]],
    documents: dict[str, str] = DOCUMENTS,
) -> list[str]:
    """Verify state-to-output invariants from the recorded trace alone.

    Returns a list of violation descriptions; an empty list means all invariants hold.
    """
    violations: list[str] = []

    step_names = [entry.get("step") for entry in trace]
    if step_names != list(TRACE_STEPS):
        violations.append(
            f"Trace steps {step_names!r} do not match expected {list(TRACE_STEPS)!r}."
        )
        return violations

    by_step = {entry["step"]: entry["state"] for entry in trace}
    score_state: dict[str, int] = by_step["score"]
    filter_state: list[str] = by_step["filter"]

    output_doc_ids = [item.get("doc_id") for item in results]
    expected_ordered_ids = sorted(
        filter_state,
        key=lambda doc_id: (-score_state.get(doc_id, 0), doc_id),
    )

    if output_doc_ids != expected_ordered_ids:
        violations.append(
            f"Output doc_ids {output_doc_ids!r} != expected ordered filter docs {expected_ordered_ids!r}."
        )

    if (len(filter_state) == 0) != (len(results) == 0):
        violations.append(
            f"Empty-filter equivalence violated: filter={filter_state!r}, output={results!r}."
        )

    for item in results:
        doc_id = item.get("doc_id")
        score = item.get("score")
        if doc_id not in documents:
            violations.append(f"Returned doc_id {doc_id!r} does not exist in fixture documents.")
        if not isinstance(score, int) or score <= 0:
            violations.append(f"Returned doc {doc_id!r} has non-positive score {score!r}.")
        if doc_id in score_state and score != score_state[doc_id]:
            violations.append(
                f"Returned score for {doc_id!r} is {score!r}, expected {score_state[doc_id]!r} from score step."
            )

    return violations


def format_run(query: str, documents: dict[str, str] = DOCUMENTS) -> str:
    """Format a single retrieval run and its trace deterministically."""
    results, trace = retrieve(query, documents)
    violations = check_invariant(trace, results, documents)
    lines = [
        f"QUERY: {query!r}",
        f"RESULTS: {results}",
        f"INVARIANT_VIOLATIONS: {violations}",
        "TRACE:",
    ]
    for entry in trace:
        lines.append(f"  - {entry['step']}: {entry['state']}")
    return "\n".join(lines)


def main() -> None:
    print("LEXICAL TEST DOUBLE / SIMULATION — not a production vector search, no embeddings, no claims about real retrieval quality.")
    print(f"DOCUMENTS: {DOCUMENTS}")
    for query in QUERIES:
        print("---")
        print(format_run(query, DOCUMENTS))


if __name__ == "__main__":
    main()
