import unittest

from example import dispatch_tool_call, run_worked_examples


class TestTypedToolDispatch(unittest.TestCase):
    def test_add_2_3_returns_5(self) -> None:
        out = dispatch_tool_call({"tool": "add", "args": {"a": 2, "b": 3}})
        self.assertTrue(out.ok)
        self.assertEqual(out.tool, "add")
        self.assertEqual(out.result, 5)
        self.assertIsNone(out.error)

    def test_multiply_2_3_returns_6(self) -> None:
        out = dispatch_tool_call('{"tool": "multiply", "args": {"a": 2, "b": 3}}')
        self.assertTrue(out.ok)
        self.assertEqual(out.tool, "multiply")
        self.assertEqual(out.result, 6)
        self.assertIsNone(out.error)

    def test_unknown_tool_returns_structured_error_without_side_effect(self) -> None:
        out = dispatch_tool_call({"tool": "delete_all", "args": {"a": 2, "b": 3}})
        self.assertFalse(out.ok)
        self.assertIsNone(out.result)
        self.assertIsNotNone(out.error)
        self.assertEqual(out.error["code"], "unknown_tool")

    def test_string_arg_a_returns_structured_error(self) -> None:
        out = dispatch_tool_call({"tool": "add", "args": {"a": "2", "b": 3}})
        self.assertFalse(out.ok)
        self.assertIsNone(out.result)
        self.assertIsNotNone(out.error)
        self.assertEqual(out.error["code"], "type_error")

    def test_worked_examples_match_contract(self) -> None:
        worked = run_worked_examples()
        self.assertEqual(worked["add_2_3"]["result"], 5)
        self.assertEqual(worked["multiply_2_3"]["result"], 6)
        self.assertFalse(worked["unknown_tool"]["ok"])
        self.assertFalse(worked["string_arg_a"]["ok"])

    def test_deliberate_wrong_expectation_fails(self) -> None:
        out = dispatch_tool_call({"tool": "add", "args": {"a": 2, "b": 3}})
        with self.assertRaises(AssertionError):
            self.assertEqual(out.result, 999)


if __name__ == "__main__":
    unittest.main()
