import unittest

from example import (
    BoundedConversationMemory,
    ExperimentConfig,
    evaluate_configuration,
    run_comparison,
)


class TestBoundedConversationMemory(unittest.TestCase):
    def test_empty_initial_state_returns_copy(self) -> None:
        mem = BoundedConversationMemory(max_size=3)
        records = mem.get_records()
        self.assertEqual(records, [])
        records.append("external")
        self.assertEqual(mem.get_records(), [])

    def test_abcd_retains_bcd_in_order(self) -> None:
        mem = BoundedConversationMemory(max_size=3)
        for item in ["A", "B", "C", "D"]:
            mem.add(item)
        self.assertEqual(mem.get_records(), ["B", "C", "D"])

    def test_mutating_returned_list_does_not_alter_stored_memory(self) -> None:
        mem = BoundedConversationMemory(max_size=3)
        for item in ["A", "B", "C", "D"]:
            mem.add(item)
        exposed = mem.get_records()
        exposed.pop()
        exposed.insert(0, "Z")
        self.assertEqual(mem.get_records(), ["B", "C", "D"])

    def test_zero_capacity_boundary(self) -> None:
        mem = BoundedConversationMemory(max_size=0)
        mem.add("A")
        self.assertEqual(mem.get_records(), [])

    def test_negative_capacity_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            BoundedConversationMemory(max_size=-1)

    def test_comparison_configurations_pass_contract(self) -> None:
        results = run_comparison()
        self.assertEqual(len(results), 3)
        for row in results:
            self.assertEqual(row["contract_pass_rate"], 1.0)
            self.assertTrue(row["isolation_intact"])

    def test_deliberate_wrong_expectation_fails_as_expected(self) -> None:
        bad_cfg = ExperimentConfig(
            name="intentional_mismatch",
            max_size=3,
            inputs=["A", "B", "C", "D"],
            expected_retained=["A", "B", "C"],
        )
        res = evaluate_configuration(bad_cfg)
        with self.assertRaises(AssertionError):
            self.assertEqual(res["actual"], res["expected"])


if __name__ == "__main__":
    unittest.main()