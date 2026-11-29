
import unittest

from example import canonical_json, create_receipt, verify_receipt


class TestCryptographicReceipts(unittest.TestCase):

    def setUp(self):
        self.action = {
            "tool": "send_email",
            "recipient": "student@example.com",
            "subject": "Meeting update"
        }
        self.receipt = create_receipt(self.action)

    def test_reordered_keys_preserve_receipt(self):
        reordered = {
            "subject": "Meeting update",
            "recipient": "student@example.com",
            "tool": "send_email"
        }
        self.assertEqual(create_receipt(reordered), self.receipt)
        self.assertTrue(verify_receipt(reordered, self.receipt))

    def test_changed_argument_invalidates_receipt(self):
        modified = {
            "tool": "send_email",
            "recipient": "attacker@example.com",
            "subject": "Meeting update"
        }
        self.assertNotEqual(create_receipt(modified), self.receipt)
        self.assertFalse(verify_receipt(modified, self.receipt))

    def test_invalid_receipt_is_rejected(self):
        self.assertFalse(verify_receipt(self.action, "wrong_receipt"))

    def test_canonical_json_sorts_keys(self):
        first = {"b": 2, "a": 1}
        second = {"a": 1, "b": 2}
        self.assertEqual(canonical_json(first), canonical_json(second))

    def test_receipt_is_sha256(self):
        self.assertEqual(len(self.receipt), 64)
        self.assertTrue(all(c in "0123456789abcdef" for c in self.receipt))

    def test_wrong_digest_fails(self):
        wrong_receipt = "0" * 64
        self.assertFalse(verify_receipt(self.action, wrong_receipt))


if __name__ == "__main__":
    unittest.main()
