import unittest

from example import (
    LOCAL_DOCUMENTS,
    local_lexical_search_adapter,
    retrieve_with_attribution,
    run_retrieval_demo,
)


class TestOfflineLexicalRetrievalAdapter(unittest.TestCase):
    def test_red_apple_ranks_a_before_b_with_source_ids(self) -> None:
        hits = retrieve_with_attribution("red apple")
        self.assertEqual([h.doc_id for h in hits], ["A", "B"])
        self.assertEqual(hits[0].score, 2)
        self.assertEqual(hits[1].score, 1)

    def test_ocean_returns_no_match(self) -> None:
        hits = retrieve_with_attribution("ocean")
        self.assertEqual(hits, [])

    def test_tie_broken_by_doc_id(self) -> None:
        hits = retrieve_with_attribution("apple")
        self.assertEqual([h.doc_id for h in hits], ["A", "B"])

    def test_custom_callable_adapter_injection(self) -> None:
        def custom_adapter(_query: str, _docs: dict[str, str]) -> list[tuple[str, int]]:
            return [("C", 5)]

        hits = retrieve_with_attribution("anything", search_fn=custom_adapter, documents=LOCAL_DOCUMENTS)
        self.assertEqual([(h.doc_id, h.score) for h in hits], [("C", 5)])

    def test_deliberate_wrong_expectation_fails(self) -> None:
        hits = retrieve_with_attribution("red apple")
        with self.assertRaises(AssertionError):
            self.assertEqual([h.doc_id for h in hits], ["B", "A"])


if __name__ == "__main__":
    unittest.main()
