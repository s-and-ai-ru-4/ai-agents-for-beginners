import unittest

from example import (
    TEMPLATE,
    basic_render,
    required_validation_render,
    strict_render,
    render_template,
)


class TestTemplateRendering(unittest.TestCase):

    def test_normal_rendering(self):
        result = strict_render({"name": "Aarav", "topic": "Python"})
        self.assertIn("Aarav", result)
        self.assertIn("Python", result)

    def test_missing_topic_rejected(self):
        with self.assertRaises((KeyError, ValueError)):
            strict_render({"name": "Aarav"})

    def test_unknown_key_rejected(self):
        with self.assertRaises(ValueError):
            strict_render(
                {"name": "Aarav", "topic": "Python", "age": 18}
            )

    def test_literal_braces_preserved(self):
        result = strict_render(
            {"name": "{admin}", "topic": "Python {loops}"}
        )
        self.assertIn("{admin}", result)
        self.assertIn("{loops}", result)

    def test_basic_rendering(self):
        result = basic_render({"name": "Aarav", "topic": "Python"})
        self.assertIn("Aarav", result)

    def test_required_validation(self):
        result = required_validation_render(
            {"name": "Aarav", "topic": "Python"}
        )
        self.assertIn("Python", result)

    def test_missing_required_key(self):
        with self.assertRaises(ValueError):
            required_validation_render({"name": "Aarav"})

    def test_unknown_template_placeholder(self):
        with self.assertRaises(ValueError):
            render_template(
                TEMPLATE + "\nExtra: {unknown}",
                {"name": "Aarav", "topic": "Python"},
            )


if __name__ == "__main__":
    unittest.main()