"""Checks for R17-T039. Run from the repository root:

    python3 -m unittest discover -s 13-agent-memory/applied-labs/r17-t039 -p "test_*.py"
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from example import FIXTURES, ConversationMemory, fill, outcome  # noqa: E402


class ContractTests(unittest.TestCase):
    def test_a_b_c_d_retains_b_c_d(self):
        self.assertEqual(fill(["A", "B", "C", "D"]), ["B", "C", "D"])

    def test_mutating_returned_list_does_not_alter_memory(self):
        memory = ConversationMemory()
        for record in "ABCD":
            memory.add(record)
        copy = memory.records()
        copy.append("X")
        copy.pop(0)
        copy[0] = "Y"
        self.assertEqual(memory.records(), ["B", "C", "D"])


class SmallestValidCases(unittest.TestCase):
    def test_new_memory_is_empty(self):
        self.assertEqual(ConversationMemory().records(), [])

    def test_one_record(self):
        self.assertEqual(fill(["A"]), ["A"])

    def test_capacity_one_keeps_only_newest(self):
        memory = ConversationMemory(1)
        memory.add("A")
        memory.add("B")
        self.assertEqual(memory.records(), ["B"])


class BoundaryCases(unittest.TestCase):
    def test_exactly_three_keeps_all(self):
        # Boundary decision: length == capacity is valid, nothing is dropped.
        self.assertEqual(fill(["A", "B", "C"]), ["A", "B", "C"])

    def test_fourth_record_drops_only_the_oldest(self):
        memory = ConversationMemory()
        for record in "ABC":
            memory.add(record)
        self.assertEqual(len(memory), 3)
        memory.add("D")
        self.assertEqual(len(memory), 3)
        self.assertEqual(memory.records(), ["B", "C", "D"])

    def test_length_never_exceeds_capacity(self):
        memory = ConversationMemory()
        for i in range(10):
            memory.add(f"r{i}")
            self.assertLessEqual(len(memory), 3)

    def test_duplicates_are_separate_records(self):
        self.assertEqual(fill(["A", "A", "A", "A"]), ["A", "A", "A"])


class InvalidCases(unittest.TestCase):
    def test_non_string_record(self):
        for bad in (None, 3, ["A"]):
            with self.assertRaises(TypeError):
                ConversationMemory().add(bad)

    def test_empty_and_blank_record(self):
        for bad in ("", "   ", "\n"):
            with self.assertRaises(ValueError):
                ConversationMemory().add(bad)

    def test_rejected_record_leaves_memory_unchanged(self):
        memory = ConversationMemory()
        for record in "ABC":
            memory.add(record)
        with self.assertRaises(ValueError):
            memory.add("")
        self.assertEqual(memory.records(), ["A", "B", "C"])

    def test_invalid_capacity(self):
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                ConversationMemory(bad)
        for bad in (True, 3.0, "3"):
            with self.assertRaises(TypeError):
                ConversationMemory(bad)


class FixtureTable(unittest.TestCase):
    def test_every_fixture_row(self):
        for kind, name, records, expected in FIXTURES:
            with self.subTest(kind=kind, name=name):
                self.assertEqual(outcome(records), expected)

    def test_fixture_covers_each_kind(self):
        kinds = {row[0] for row in FIXTURES}
        self.assertTrue({"smallest valid", "boundary", "invalid"} <= kinds)


if __name__ == "__main__":
    unittest.main()
