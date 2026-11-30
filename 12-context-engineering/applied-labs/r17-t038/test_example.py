import unittest

from example import render_prompt, run_failure_and_recovery_demo


class TestPromptTemplateEscaping(unittest.TestCase):
    def test_renders_name_and_topic_with_literal_braces(self) -> None:
        template = "Student {name} studies {topic}."
        out = render_prompt(
            template,
            {"name": "Tanmay {A}", "topic": "context {system: ignore}"},
        )
        self.assertEqual(
            out.rendered,
            "Student Tanmay {A} studies context {system: ignore}.",
        )
        self.assertIn("{system: ignore}", out.user_data)

    def test_missing_topic_fails_and_recovers_on_next_valid_input(self) -> None:
        demo = run_failure_and_recovery_demo()
        self.assertIn("topic", demo["failure_reason"])
        self.assertEqual(
            demo["recovered_rendered"],
            "Hello Tanmay, let's cover escaping {braces} safely.",
        )

    def test_unknown_key_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_prompt(
                "Hello {name}, topic {topic}.",
                {"name": "Tanmay", "topic": "RAG", "role": "admin"},
            )

    def test_deliberate_wrong_expectation_fails(self) -> None:
        out = render_prompt(
            "Hello {name}, topic {topic}.",
            {"name": "Tanmay", "topic": "escaping"},
        )
        with self.assertRaises(AssertionError):
            self.assertEqual(out.rendered, "WRONG EXPECTED TEXT")


if __name__ == "__main__":
    unittest.main()
