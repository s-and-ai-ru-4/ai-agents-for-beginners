"""Checks for R17-T044. Run from the repository root:

    python3 -m unittest discover -s 11-agentic-protocols/applied-labs/r17-t044 -p "test_*.py"
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from example import BoundedMemory, Step, invariant_violations, run_with_trace  # noqa: E402


class ContractTests(unittest.TestCase):
    def test_a_b_c_d_retains_b_c_d(self):
        memory = BoundedMemory()
        for record in "ABCD":
            memory.add(record)
        self.assertEqual(memory.snapshot(), ["B", "C", "D"])

    def test_mutating_returned_list_does_not_change_memory(self):
        memory = BoundedMemory()
        for record in "ABC":
            memory.add(record)
        copy = memory.snapshot()
        copy.append("X")
        copy[0] = "Y"
        copy.clear()
        self.assertEqual(memory.snapshot(), ["A", "B", "C"])


class TraceTests(unittest.TestCase):
    def test_trace_of_fixture(self):
        final, trace = run_with_trace(list("ABCD"))
        self.assertEqual([s.state for s in trace],
                         [("A",), ("A", "B"), ("A", "B", "C"), ("B", "C", "D")])
        self.assertEqual([s.evicted for s in trace], [None, None, None, "A"])
        self.assertEqual(final, ["B", "C", "D"])

    def test_invariant_holds_for_many_lengths_and_capacities(self):
        for capacity in (1, 2, 3, 5):
            for n in range(0, 9):
                inputs = [f"r{i}" for i in range(n)]
                with self.subTest(capacity=capacity, n=n):
                    final, trace = run_with_trace(inputs, capacity)
                    self.assertEqual(invariant_violations(inputs, trace, final, capacity), [])

    def test_empty_input_gives_empty_trace_and_output(self):
        final, trace = run_with_trace([])
        self.assertEqual((final, trace), ([], []))
        self.assertEqual(invariant_violations([], trace, final), [])


class InvariantCatchesErrors(unittest.TestCase):
    """The invariant check must reject wrong states and wrong outputs."""

    def test_wrong_final_output_detected(self):
        inputs = list("ABCD")
        _, trace = run_with_trace(inputs)
        self.assertTrue(invariant_violations(inputs, trace, ["A", "B", "C"]))

    def test_wrong_intermediate_state_detected(self):
        inputs = list("ABCD")
        final, trace = run_with_trace(inputs)
        trace[2] = Step(2, "C", None, ("C", "B", "A"))  # wrong order
        self.assertTrue(invariant_violations(inputs, trace, final))

    def test_overfull_state_detected(self):
        inputs = list("ABCD")
        final, trace = run_with_trace(inputs)
        trace[3] = Step(3, "D", "A", ("A", "B", "C", "D"))
        self.assertTrue(invariant_violations(inputs, trace, final))


class FailureTests(unittest.TestCase):
    def test_invalid_capacity(self):
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                BoundedMemory(bad)
        for bad in (2.5, "3", True):
            with self.assertRaises(TypeError):
                BoundedMemory(bad)


if __name__ == "__main__":
    unittest.main()
