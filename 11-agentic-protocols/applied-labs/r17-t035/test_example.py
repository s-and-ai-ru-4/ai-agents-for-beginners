import unittest

from example import BoundedConversationMemory, RetentionPolicy, prove_equivalence


class TestBoundedConversationMemoryRefactor(unittest.TestCase):
    def test_abcd_retains_bcd_in_arrival_order(self) -> None:
        memory = BoundedConversationMemory()
        for item in ("A", "B", "C", "D"):
            memory.add(item)
        self.assertEqual(memory.snapshot(), ["B", "C", "D"])

    def test_mutating_returned_list_does_not_alter_stored_memory(self) -> None:
        memory = BoundedConversationMemory()
        memory.add("A")
        memory.add("B")
        view = memory.snapshot()
        view.append("MUTATED")
        view[0] = "CHANGED"
        self.assertEqual(memory.snapshot(), ["A", "B"])

    def test_zero_capacity_and_negative_capacity_boundaries(self) -> None:
        zero_mem = BoundedConversationMemory(policy=RetentionPolicy(max_records=0))
        self.assertEqual(zero_mem.add("A"), [])
        with self.assertRaises(ValueError):
            RetentionPolicy(max_records=-1)

    def test_baseline_and_refactored_equivalence(self) -> None:
        proof = prove_equivalence()
        self.assertTrue(proof["equivalent_stepwise"])
        self.assertEqual(proof["refactored_final"], ["B", "C", "D"])

    def test_deliberate_wrong_expectation_fails(self) -> None:
        memory = BoundedConversationMemory()
        for item in ("A", "B", "C", "D"):
            memory.add(item)
        with self.assertRaises(AssertionError):
            self.assertEqual(memory.snapshot(), ["A", "B", "C"])


if __name__ == "__main__":
    unittest.main()
