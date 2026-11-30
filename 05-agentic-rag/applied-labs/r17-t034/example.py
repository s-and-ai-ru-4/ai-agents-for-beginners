from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class RetrievedHit:
    doc_id: str
    score: int
    text: str


LOCAL_DOCUMENTS: dict[str, str] = {
    "A": "red apple",
    "B": "green apple",
    "C": "blue sky",
}

SearchBackend = Callable[[str, dict[str, str]], list[tuple[str, int]]]


def tokenize_lowercase_words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def local_lexical_search_adapter(
    query: str,
    documents: dict[str, str] = LOCAL_DOCUMENTS,
) -> list[tuple[str, int]]:
    """Deterministic local lexical test double over lowercase word sets (not vector search)."""
    query_terms = tokenize_lowercase_words(query)
    if not query_terms:
        return []

    scored: list[tuple[str, int]] = []
    for doc_id, content in documents.items():
        doc_terms = tokenize_lowercase_words(content)
        overlap = len(query_terms & doc_terms)
        if overlap > 0:
            scored.append((doc_id, overlap))

    scored.sort(key=lambda pair: (-pair[1], pair[0]))
    return scored


def retrieve_with_attribution(
    query: str,
    search_fn: SearchBackend = local_lexical_search_adapter,
    documents: dict[str, str] = LOCAL_DOCUMENTS,
) -> list[RetrievedHit]:
    ranked = search_fn(query, documents)
    return [
        RetrievedHit(doc_id=doc_id, score=score, text=documents[doc_id])
        for doc_id, score in ranked
        if doc_id in documents
    ]


def run_retrieval_demo() -> dict[str, object]:
    red_apple_hits = retrieve_with_attribution("red apple")
    ocean_hits = retrieve_with_attribution("ocean")
    return {
        "documents": LOCAL_DOCUMENTS,
        "red_apple_ranking": [
            {"doc_id": h.doc_id, "score": h.score, "text": h.text} for h in red_apple_hits
        ],
        "ocean_results": [
            {"doc_id": h.doc_id, "score": h.score, "text": h.text} for h in ocean_hits
        ],
    }


if __name__ == "__main__":
    print(run_retrieval_demo())
