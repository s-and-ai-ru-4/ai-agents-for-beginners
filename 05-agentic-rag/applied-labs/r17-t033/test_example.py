"""Unit tests for R17-T033 lexical retrieval with state trace and invariant (SIMULATION)."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import example  # noqa: E402


class LexicalRetrievalTests(unittest.TestCase):
    def test_normal_query_ranks_and_excludes_zero_score(self) -> None:
        results, trace = example.retrieve("red apple", example.DOCUMENTS)
        self.assertEqual([item["doc_id"] for item in results], ["A", "B"])
        self.assertEqual([item["score"] for item in results], [2, 1])
        self.assertEqual(
            results,
            [
                {"doc_id": "A", "score": 2, "text": "red apple"},
                {"doc_id": "B", "score": 1, "text": "green apple"},
            ],
        )
        self.assertNotIn("C", [item["doc_id"] for item in results])
        self.assertEqual(example.check_invariant(trace, results), [])

    def test_tie_break_and_case_insensitive_normalization(self) -> None:
        results_tie, trace_tie = example.retrieve("apple", example.DOCUMENTS)
        self.assertEqual([item["doc_id"] for item in results_tie], ["A", "B"])
        self.assertEqual([item["score"] for item in results_tie], [1, 1])
        self.assertEqual(example.check_invariant(trace_tie, results_tie), [])

        results_upper, trace_upper = example.retrieve("RED Apple!", example.DOCUMENTS)
        results_lower, _ = example.retrieve("red apple", example.DOCUMENTS)
        self.assertEqual(results_upper, results_lower)
        self.assertEqual(example.check_invariant(trace_upper, results_upper), [])

    def test_empty_result_still_records_all_five_steps(self) -> None:
        results, trace = example.retrieve("ocean", example.DOCUMENTS)
        self.assertEqual(results, [])
        self.assertEqual([entry["step"] for entry in trace], list(example.TRACE_STEPS))
        self.assertEqual(example.check_invariant(trace, results), [])

    def test_trace_has_exact_five_steps_and_isolated_snapshots(self) -> None:
        results, trace = example.retrieve("red apple", example.DOCUMENTS)
        self.assertEqual(
            [entry["step"] for entry in trace],
            ["normalize", "score", "filter", "rank", "output"],
        )

        # Mutating returned results must not mutate the recorded output snapshot.
        original_snapshot = [dict(item) for item in trace[-1]["state"]]
        results[0]["score"] = 999
        self.assertEqual(trace[-1]["state"], original_snapshot)

    def test_invariant_holds_for_all_fixture_queries(self) -> None:
        for query in example.QUERIES:
            with self.subTest(query=query):
                results, trace = example.retrieve(query, example.DOCUMENTS)
                violations = example.check_invariant(trace, results, example.DOCUMENTS)
                self.assertEqual(violations, [])

    def test_invariant_catches_deliberate_broken_variants(self) -> None:
        # 1. Reversed tie-break on "apple" (B before A)
        results_tie, trace_tie = example.retrieve("apple", example.DOCUMENTS)
        reversed_tie_results = list(reversed(results_tie))
        violations_tie = example.check_invariant(trace_tie, reversed_tie_results, example.DOCUMENTS)
        self.assertTrue(len(violations_tie) > 0)

        # 2. Including a score-0 document ("C") in output
        results_normal, trace_normal = example.retrieve("red apple", example.DOCUMENTS)
        with_zero_score = results_normal + [{"doc_id": "C", "score": 0, "text": "blue sky"}]
        violations_zero = example.check_invariant(trace_normal, with_zero_score, example.DOCUMENTS)
        self.assertTrue(len(violations_zero) > 0)

        # 3. Tampered score in output
        tampered = [dict(item) for item in results_normal]
        tampered[0]["score"] = 42
        violations_tampered = example.check_invariant(trace_normal, tampered, example.DOCUMENTS)
        self.assertTrue(len(violations_tampered) > 0)


if __name__ == "__main__":
    unittest.main()
