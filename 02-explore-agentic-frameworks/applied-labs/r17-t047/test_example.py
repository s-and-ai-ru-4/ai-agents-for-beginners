import unittest
from example import route_request


class TestRouting(unittest.TestCase):

    def test_help_routes_to_support(self):
        result = route_request("help me")
        self.assertEqual(result["request"], "help me")
        self.assertEqual(result["handler"], "support")
        self.assertEqual(result["rule"], "help_keyword")
    def test_calculate_routes_to_calculator(self):
        result = route_request("calculate 2 + 3")
        self.assertEqual(result["handler"], "calculator")

    def test_unknown_routes_to_fallback(self):
        result = route_request("weather today")
        self.assertEqual(result["handler"], "fallback")

    def test_help_has_priority(self):
        result = route_request("help me calculate")
        self.assertEqual(result["handler"], "support")
        self.assertEqual(result["rule"], "help_keyword")

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            route_request(None)

    def test_recovery_after_invalid_input(self):
        with self.assertRaises(ValueError):
            route_request(None)

        result = route_request("help me")
        self.assertEqual(result["handler"], "support")


if __name__ == "__main__":
    unittest.main()