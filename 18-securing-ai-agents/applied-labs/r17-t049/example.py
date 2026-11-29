
import json
import hashlib


def canonical_json(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def create_receipt(action):
    canonical_data = canonical_json(action)
    return hashlib.sha256(canonical_data.encode()).hexdigest()


def verify_receipt(action, receipt):
    return create_receipt(action) == receipt


def main():
    action = {
        "tool": "send_email",
        "recipient": "student@example.com",
        "subject": "Meeting update"
    }

    receipt = create_receipt(action)

    # Scenario 1: Reordering keys should not change the receipt.
    reordered_action = {
        "subject": "Meeting update",
        "tool": "send_email",
        "recipient": "student@example.com"
    }

    check1 = verify_receipt(reordered_action, receipt)
    print("Q1 - Reordered keys:", check1)
    assert check1 is True

    # Scenario 2: Changing an action argument should invalidate the receipt.
    modified_action = {
        "tool": "send_email",
        "recipient": "attacker@example.com",
        "subject": "Meeting update"
    }

    check2 = verify_receipt(modified_action, receipt)
    print("Q2 - Modified argument accepted:", check2)
    assert check2 is False

    # Scenario 3: Invalid receipt must be rejected (fail-closed policy).
    invalid_receipt = "invalid_receipt_value"
    check3 = verify_receipt(action, invalid_receipt)
    print("Q3 - Invalid receipt accepted:", check3)
    assert check3 is False

    print("\nAll scenario checks passed.")


if __name__ == "__main__":
    main()
