"""Runnable concept example: tamper-evident action receipts (Lesson 18).

This minimal local example extends Lesson 18 ("Securing AI Agents with
Cryptographic Receipts") using only the Python 3 standard library.

Lesson connection:
1. Canonical serialization: sorts keys and fixes separators so equivalent
   JSON objects produce identical UTF-8 bytes.
2. Integrity digest: hashes canonical bytes with SHA-256 to detect changes
   to action names, arguments, or optional action IDs.
3. Verification & recovery: recalculates the digest to detect tampering,
   rejects malformed/empty inputs clearly, and shows recovery once corrected.

What this does NOT prove (security boundary):
- SHA-256 detects modifications ONLY when compared against a trusted digest.
- A bare SHA-256 hash is NOT a digital signature and does NOT authenticate who
  created the receipt; anyone who edits an action can recompute a matching hash.
- This local concept simulation performs no real flight booking, LLM call, or
  external action and is NOT a production security system.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import hmac
import json
import re
import sys
from collections.abc import Mapping
from typing import Any

RECEIPT_TYPE = "concept.action_receipt.sha256.v1"

SECURITY_WARNING = (
    "SHA-256 detects content changes when compared against a trusted digest "
    "only; a hash alone is NOT a digital signature, does NOT authenticate who "
    "created the receipt, and can be recomputed by an attacker who modifies "
    "both the action and the stored digest."
)

SIMULATION_NOTE = (
    "Local runnable concept simulation only; no real external action, API, "
    "LLM, or production security boundary is executed."
)

_DIGEST_REGEX = re.compile(r"^sha256:[0-9a-f]{64}$")

SAMPLE_ACTION: dict[str, Any] = {
    "action_id": "act-001",
    "action_name": "book_flight",
    "arguments": {
        "origin": "SYD",
        "destination": "LAX",
        "flight": "QF11",
        "seats": 2,
    },
}

REORDERED_SAMPLE_ACTION: dict[str, Any] = {
    "arguments": {
        "seats": 2,
        "flight": "QF11",
        "destination": "LAX",
        "origin": "SYD",
    },
    "action_name": "book_flight",
    "action_id": "act-001",
}


class ReceiptError(ValueError):
    """Raised when an action record or receipt input is invalid or malformed."""

    def __init__(
        self,
        error_code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Return a structured dictionary describing the validation failure."""
        return {
            "valid": False,
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
            "security_warning": SECURITY_WARNING,
            "simulated": True,
        }


def _validate_and_normalize_action(record: Any) -> dict[str, Any]:
    """Validate an action record containing action_name, arguments, and optional action_id."""
    if not isinstance(record, Mapping):
        raise ReceiptError(
            "invalid_action_type",
            "Action record must be a JSON object/mapping.",
            {"received_type": type(record).__name__},
        )

    if len(record) == 0:
        raise ReceiptError(
            "empty_action_record",
            "Action record must not be empty; required fields are 'action_name' and 'arguments'.",
            {"required_fields": ["action_name", "arguments"]},
        )

    action_name = record.get("action_name")
    if not isinstance(action_name, str) or not action_name.strip():
        raise ReceiptError(
            "invalid_action_name",
            "Action record must define a non-empty string 'action_name'.",
            {"received": action_name},
        )

    if "arguments" not in record or not isinstance(record["arguments"], Mapping):
        raise ReceiptError(
            "invalid_arguments",
            "Action record must define 'arguments' as a JSON object/mapping.",
            {"received_type": type(record.get("arguments")).__name__},
        )

    normalized: dict[str, Any] = {
        "action_name": action_name,
        "arguments": copy.deepcopy(dict(record["arguments"])),
    }

    if "action_id" in record and record["action_id"] is not None:
        action_id = record["action_id"]
        if not isinstance(action_id, str) or not action_id.strip():
            raise ReceiptError(
                "invalid_action_id",
                "Optional 'action_id' must be a non-empty string when provided.",
                {"received": action_id},
            )
        normalized["action_id"] = action_id

    return normalized


def canonicalize_action(record: Mapping[str, Any]) -> str:
    """Serialize an action record into deterministic UTF-8 canonical JSON.

    Uses ``sort_keys=True``, ``separators=(",", ":")``, ``ensure_ascii=False``,
    and ``allow_nan=False`` so equivalent records with reordered keys produce
    byte-identical JSON output.
    """
    normalized = _validate_and_normalize_action(record)
    try:
        return json.dumps(
            normalized,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ReceiptError(
            "non_serializable_action",
            f"Action record could not be serialized to strict JSON: {exc}",
            {"reason": str(exc)},
        ) from exc


def compute_sha256_digest(canonical_json: str) -> str:
    """Compute a prefixed SHA-256 hex digest from canonical UTF-8 JSON text."""
    digest_hex = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()
    return f"sha256:{digest_hex}"


def create_action_receipt(action_record: Mapping[str, Any]) -> dict[str, Any]:
    """Generate a tamper-evident receipt containing the action record and digest."""
    normalized = _validate_and_normalize_action(action_record)
    canonical_json = canonicalize_action(normalized)
    digest = compute_sha256_digest(canonical_json)
    return {
        "receipt_type": RECEIPT_TYPE,
        "action_record": normalized,
        "canonical_json": canonical_json,
        "sha256_digest": digest,
        "lesson_concept": (
            "Canonical JSON serialization + SHA-256 content integrity check "
            "(not an authenticated signature)."
        ),
        "security_warning": SECURITY_WARNING,
        "simulated": True,
        "simulation_note": SIMULATION_NOTE,
    }


def verify_action_receipt(
    receipt: Any,
    trusted_digest: str | None = None,
) -> dict[str, Any]:
    """Recalculate the canonical SHA-256 digest and verify receipt integrity.

    Args:
        receipt: Receipt mapping containing ``"action_record"`` and ``"sha256_digest"``.
        trusted_digest: Optional expected digest saved independently of the
            receipt, catching attackers who edit the action AND recompute
            ``receipt["sha256_digest"]``.

    Returns:
        Structured verification dictionary with ``"valid": True`` when intact,
        or ``"valid": False`` when tampering is detected.

    Raises:
        ReceiptError: If ``receipt`` is malformed, missing fields, or has an
            invalid digest format.
    """
    if not isinstance(receipt, Mapping):
        raise ReceiptError(
            "invalid_receipt_type",
            "Receipt must be a JSON object/mapping.",
            {"received_type": type(receipt).__name__},
        )

    if "action_record" not in receipt:
        raise ReceiptError(
            "missing_action_record",
            "Receipt is missing required 'action_record' field.",
            {"keys_present": sorted(str(k) for k in receipt.keys())},
        )

    if "sha256_digest" not in receipt or receipt["sha256_digest"] is None:
        raise ReceiptError(
            "missing_digest",
            "Receipt is missing required 'sha256_digest' field.",
            {"keys_present": sorted(str(k) for k in receipt.keys())},
        )

    receipt_digest = receipt["sha256_digest"]
    if not isinstance(receipt_digest, str) or not _DIGEST_REGEX.match(receipt_digest):
        raise ReceiptError(
            "invalid_digest_format",
            "Receipt 'sha256_digest' must match 'sha256:<64 lowercase hex characters>'.",
            {"received_digest": receipt_digest},
        )

    if trusted_digest is not None:
        if not isinstance(trusted_digest, str) or not _DIGEST_REGEX.match(
            trusted_digest
        ):
            raise ReceiptError(
                "invalid_trusted_digest",
                "trusted_digest must match 'sha256:<64 lowercase hex characters>'.",
                {"trusted_digest": trusted_digest},
            )

    canonical_json = canonicalize_action(receipt["action_record"])
    recalculated_digest = compute_sha256_digest(canonical_json)

    matches_receipt_digest = hmac.compare_digest(recalculated_digest, receipt_digest)
    matches_trusted_digest = (
        True
        if trusted_digest is None
        else hmac.compare_digest(recalculated_digest, trusted_digest)
    )
    is_valid = matches_receipt_digest and matches_trusted_digest

    if is_valid:
        reason = "Recalculated SHA-256 digest matches canonical action integrity."
    elif not matches_receipt_digest:
        reason = (
            "Tampering detected: recalculated SHA-256 digest does not match "
            "receipt['sha256_digest']."
        )
    else:
        reason = (
            "Tampering detected: action digest matches receipt['sha256_digest'] "
            "but does not match trusted_digest."
        )

    return {
        "valid": is_valid,
        "canonical_json": canonical_json,
        "recalculated_digest": recalculated_digest,
        "receipt_digest": receipt_digest,
        "trusted_digest": trusted_digest,
        "matches_receipt_digest": matches_receipt_digest,
        "matches_trusted_digest": matches_trusted_digest,
        "reason": reason,
        "security_warning": SECURITY_WARNING,
        "simulated": True,
    }


def demonstrate_recovery(
    invalid_action: Any,
    corrected_action: Mapping[str, Any],
) -> dict[str, Any]:
    """Reject an invalid action cleanly, then generate and verify a corrected one."""
    rejected_error: dict[str, Any] | None = None
    try:
        create_action_receipt(invalid_action)
    except ReceiptError as exc:
        rejected_error = exc.to_dict()

    if rejected_error is None:
        raise AssertionError("Expected invalid_action to be rejected with ReceiptError.")

    recovered_receipt = create_action_receipt(corrected_action)
    recovered_verification = verify_action_receipt(
        recovered_receipt,
        trusted_digest=recovered_receipt["sha256_digest"],
    )

    return {
        "initial_rejected_error": rejected_error,
        "recovered_receipt": recovered_receipt,
        "recovered_verification": recovered_verification,
        "recovered_successfully": bool(recovered_verification["valid"]),
        "simulated": True,
    }


def run_concept_demo() -> dict[str, Any]:
    """Run all Lesson 18 concept steps end to end on local sample data."""
    original_receipt = create_action_receipt(SAMPLE_ACTION)
    original_verification = verify_action_receipt(
        original_receipt, trusted_digest=original_receipt["sha256_digest"]
    )

    reordered_receipt = create_action_receipt(REORDERED_SAMPLE_ACTION)
    reordered_verification = verify_action_receipt(
        reordered_receipt, trusted_digest=original_receipt["sha256_digest"]
    )

    tampered_receipt = copy.deepcopy(original_receipt)
    tampered_receipt["action_record"]["arguments"]["seats"] = 3
    tampered_verification = verify_action_receipt(
        tampered_receipt, trusted_digest=original_receipt["sha256_digest"]
    )

    recovery_demo = demonstrate_recovery(
        invalid_action={"action_name": "book_flight"},  # missing 'arguments'
        corrected_action=SAMPLE_ACTION,
    )

    return {
        "original_receipt": original_receipt,
        "original_verification": original_verification,
        "reordered_receipt": reordered_receipt,
        "reordered_verification": reordered_verification,
        "reordered_digest_preserved": (
            original_receipt["sha256_digest"] == reordered_receipt["sha256_digest"]
        ),
        "tampered_verification": tampered_verification,
        "recovery_demonstration": recovery_demo,
        "security_warning": SECURITY_WARNING,
        "simulated": True,
        "simulation_note": SIMULATION_NOTE,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Minimal local tamper-evident action receipt concept example."
    )
    parser.add_argument(
        "--action-json",
        help="JSON object for an action record (action_name, arguments, optional action_id).",
    )
    parser.add_argument(
        "--verify-json",
        help="JSON object for a receipt to verify.",
    )
    parser.add_argument(
        "--trusted-digest",
        help="Optional trusted 'sha256:...' digest to verify against.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for creating, verifying, or demonstrating receipts."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.action_json is not None and args.verify_json is not None:
        parser.error("Provide either --action-json or --verify-json, not both.")

    if args.action_json is None and args.verify_json is None:
        print(json.dumps(run_concept_demo(), indent=2))
        return 0

    if args.action_json is not None:
        try:
            action_obj = json.loads(args.action_json)
            receipt = create_action_receipt(action_obj)
        except json.JSONDecodeError as exc:
            err = ReceiptError(
                "invalid_json",
                f"Invalid JSON passed to --action-json: {exc}",
                {"position": exc.pos},
            )
            print(json.dumps(err.to_dict(), indent=2), file=sys.stderr)
            return 1
        except ReceiptError as exc:
            print(json.dumps(exc.to_dict(), indent=2), file=sys.stderr)
            return 1

        print(json.dumps(receipt, indent=2))
        return 0

    try:
        receipt_obj = json.loads(args.verify_json)
        verification = verify_action_receipt(
            receipt_obj, trusted_digest=args.trusted_digest
        )
    except json.JSONDecodeError as exc:
        err = ReceiptError(
            "invalid_json",
            f"Invalid JSON passed to --verify-json: {exc}",
            {"position": exc.pos},
        )
        print(json.dumps(err.to_dict(), indent=2), file=sys.stderr)
        return 1
    except ReceiptError as exc:
        print(json.dumps(exc.to_dict(), indent=2), file=sys.stderr)
        return 1

    stream = sys.stdout if verification["valid"] else sys.stderr
    print(json.dumps(verification, indent=2), file=stream)
    return 0 if verification["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
