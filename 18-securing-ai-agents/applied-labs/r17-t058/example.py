"""Bounded local example of tamper-evident action receipts (failure & recovery).

This module extends Lesson 18 (Securing AI Agents with Cryptographic Receipts)
using only the Python 3 standard library (``json`` and ``hashlib``). It
demonstrates:
1. Canonical JSON serialization so reordered keys yield identical bytes.
2. SHA-256 digest computation over canonical action bytes.
3. Receipt verification that detects argument tampering (e.g. amount 500 -> 501).
4. Clear rejection of missing or malformed data followed by clean recovery on
   the next valid input.

Security boundary (Lesson 18):
    A bare SHA-256 digest detects accidental corruption or naive tampering ONLY
    when checked against an independently trusted expected digest. SHA-256
    alone does NOT authenticate who created a receipt and is NOT a digital
    signature (anyone can modify an action and recompute a matching SHA-256).

Simulation disclaimer:
    This is a local educational example, NOT a real payment system. No LLM,
    external API, key vault, or network call is used.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import hmac
import json
import re
import sys
from collections.abc import Mapping, Sequence
from typing import Any

RECEIPT_VERSION = "r17-t058.sha256.v1"
AUTHENTICATION_WARNING = (
    "SHA-256 detects content modification against a trusted expected digest "
    "only; it is NOT a digital signature and does NOT authenticate who "
    "created this receipt."
)
SIMULATION_NOTE = (
    "Local educational demonstration only, not a real payment system; "
    "no LLM, API key, or external service was invoked."
)

_DIGEST_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")

DEFAULT_TRANSFER_ACTION: dict[str, Any] = {
    "action": "transfer",
    "amount": 500,
    "to": "A",
}

REORDERED_TRANSFER_ACTION: dict[str, Any] = {
    "to": "A",
    "amount": 500,
    "action": "transfer",
}


class ReceiptValidationError(ValueError):
    """Raised when an action record or receipt is missing, malformed, or invalid."""

    def __init__(
        self,
        error_type: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.error_type = error_type
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Serialize the validation error into a clear structured payload."""
        return {
            "valid": False,
            "error_type": self.error_type,
            "message": self.message,
            "details": self.details,
            "authentication_warning": AUTHENTICATION_WARNING,
            "simulated": True,
        }


def canonicalize_action(action: Any) -> str:
    """Serialize an action record into deterministic canonical JSON text.

    Keys are sorted recursively and separators are fixed to ``(",", ":")``
    without extra whitespace, while non-finite floats (``NaN``/``Infinity``)
    are rejected.

    Raises:
        ReceiptValidationError: If ``action`` is not a non-empty mapping with
            a non-empty string ``"action"`` field or cannot be serialized as
            strict JSON.
    """
    if not isinstance(action, Mapping):
        raise ReceiptValidationError(
            "invalid_action_type",
            "Action record must be a JSON object/mapping.",
            {"received_type": type(action).__name__},
        )

    if len(action) == 0:
        raise ReceiptValidationError(
            "empty_action",
            "Action record must not be empty; required field 'action' is missing.",
            {"required_fields": ["action"]},
        )

    action_name = action.get("action")
    if not isinstance(action_name, str) or not action_name.strip():
        raise ReceiptValidationError(
            "missing_action_field",
            "Action record must include a non-empty string 'action' field.",
            {"keys_present": sorted(str(k) for k in action.keys())},
        )

    try:
        return json.dumps(
            dict(action),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ReceiptValidationError(
            "non_serializable_action",
            f"Action record could not be canonicalized to strict JSON: {exc}",
            {"reason": str(exc)},
        ) from exc


def compute_digest(action: Mapping[str, Any]) -> tuple[str, str]:
    """Return ``(canonical_json, sha256_digest)`` for a validated action."""
    canonical_json = canonicalize_action(action)
    hex_digest = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()
    return canonical_json, f"sha256:{hex_digest}"


def create_receipt(action: Mapping[str, Any]) -> dict[str, Any]:
    """Create a tamper-evident SHA-256 receipt for an action record."""
    canonical_json, digest = compute_digest(action)
    return {
        "receipt_version": RECEIPT_VERSION,
        "action": copy.deepcopy(dict(action)),
        "canonical_json": canonical_json,
        "digest": digest,
        "digest_algorithm": "SHA-256",
        "integrity_only": True,
        "authentication_warning": AUTHENTICATION_WARNING,
        "simulated": True,
        "simulation_note": SIMULATION_NOTE,
    }


def verify_receipt(
    receipt: Any,
    expected_digest: str | None = None,
) -> dict[str, Any]:
    """Verify a receipt's SHA-256 digest against its canonicalized action data.

    Args:
        receipt: Receipt mapping containing ``"action"`` and ``"digest"``.
        expected_digest: Optional trusted digest pinned out-of-band. Supplying
            this catches an attacker who edits ``action`` and also recomputes
            ``receipt["digest"]``.

    Returns:
        Structured verification result with ``valid: True`` when intact, or
        ``valid: False`` when tampering is detected.

    Raises:
        ReceiptValidationError: If ``receipt`` is malformed, missing required
            fields, or has an invalid digest format.
    """
    if not isinstance(receipt, Mapping):
        raise ReceiptValidationError(
            "invalid_receipt_type",
            "Receipt must be a JSON object/mapping.",
            {"received_type": type(receipt).__name__},
        )

    if "action" not in receipt:
        raise ReceiptValidationError(
            "missing_action_data",
            "Receipt is missing required 'action' data.",
            {"keys_present": sorted(str(k) for k in receipt.keys())},
        )

    if "digest" not in receipt or receipt["digest"] is None:
        raise ReceiptValidationError(
            "missing_digest",
            "Receipt is missing required 'digest' field.",
            {"keys_present": sorted(str(k) for k in receipt.keys())},
        )

    receipt_digest = receipt["digest"]
    if not isinstance(receipt_digest, str) or not _DIGEST_PATTERN.match(receipt_digest):
        raise ReceiptValidationError(
            "invalid_digest_format",
            "Receipt 'digest' must match 'sha256:<64 lowercase hex characters>'.",
            {"received_digest": receipt_digest},
        )

    if expected_digest is not None:
        if not isinstance(expected_digest, str) or not _DIGEST_PATTERN.match(
            expected_digest
        ):
            raise ReceiptValidationError(
                "invalid_expected_digest",
                "expected_digest must match 'sha256:<64 lowercase hex characters>'.",
                {"expected_digest": expected_digest},
            )

    canonical_json, actual_digest = compute_digest(receipt["action"])
    matches_receipt_digest = hmac.compare_digest(actual_digest, receipt_digest)
    matches_expected_digest = (
        True
        if expected_digest is None
        else hmac.compare_digest(actual_digest, expected_digest)
    )
    is_valid = matches_receipt_digest and matches_expected_digest

    if is_valid:
        reason = "Canonical action SHA-256 digest matches expected receipt integrity."
    elif not matches_receipt_digest:
        reason = (
            "Tampering detected: recomputed SHA-256 digest of action does not "
            "match receipt['digest']."
        )
    else:
        reason = (
            "Tampering detected: action digest matches receipt['digest'] but "
            "does not match trusted expected_digest."
        )

    return {
        "valid": is_valid,
        "canonical_json": canonical_json,
        "actual_digest": actual_digest,
        "receipt_digest": receipt_digest,
        "expected_digest": expected_digest,
        "digest_matches_receipt": matches_receipt_digest,
        "matches_expected_digest": matches_expected_digest,
        "reason": reason,
        "authentication_warning": AUTHENTICATION_WARNING,
        "simulated": True,
    }


def process_action_sequence(entries: Sequence[Any]) -> dict[str, Any]:
    """Process a sequence of action/verification inputs with isolated recovery.

    Invalid or tampered items are rejected cleanly with explicit error details
    while subsequent valid inputs continue to succeed normally.
    """
    if isinstance(entries, (str, bytes, Mapping)) or not isinstance(entries, Sequence):
        raise ReceiptValidationError(
            "invalid_sequence",
            "entries must be a sequence of step items.",
            {"received_type": type(entries).__name__},
        )

    events: list[dict[str, Any]] = []
    accepted_count = 0
    rejected_count = 0

    for idx, item in enumerate(entries, start=1):
        try:
            if not isinstance(item, Mapping):
                raise ReceiptValidationError(
                    "invalid_step_item",
                    f"Sequence item {idx} must be a mapping.",
                    {"step": idx, "received_type": type(item).__name__},
                )

            if "receipt" in item:
                verification = verify_receipt(
                    item["receipt"],
                    expected_digest=item.get("expected_digest"),
                )
                if verification["valid"]:
                    accepted_count += 1
                    events.append(
                        {
                            "step": idx,
                            "operation": "verify_receipt",
                            "status": "accepted",
                            "verification": verification,
                        }
                    )
                else:
                    rejected_count += 1
                    events.append(
                        {
                            "step": idx,
                            "operation": "verify_receipt",
                            "status": "rejected",
                            "verification": verification,
                        }
                    )
            else:
                receipt = create_receipt(item.get("action"))
                verification = verify_receipt(receipt)
                accepted_count += 1
                events.append(
                    {
                        "step": idx,
                        "operation": "create_and_verify",
                        "status": "accepted",
                        "receipt": receipt,
                        "verification": verification,
                    }
                )
        except ReceiptValidationError as exc:
            rejected_count += 1
            events.append(
                {
                    "step": idx,
                    "operation": "rejected_input",
                    "status": "rejected",
                    "error": exc.to_dict(),
                }
            )

    return {
        "total_steps": len(entries),
        "accepted_count": accepted_count,
        "rejected_count": rejected_count,
        "recovered_after_failure": (
            rejected_count > 0
            and len(events) > 0
            and events[-1]["status"] == "accepted"
        ),
        "events": events,
        "authentication_warning": AUTHENTICATION_WARNING,
        "simulated": True,
    }


def run_core_demo() -> dict[str, Any]:
    """Run canonicalization, tamper detection, failure, and recovery checks."""
    valid_receipt = create_receipt(DEFAULT_TRANSFER_ACTION)
    valid_check = verify_receipt(valid_receipt, expected_digest=valid_receipt["digest"])

    reordered_receipt = create_receipt(REORDERED_TRANSFER_ACTION)
    reordered_check = verify_receipt(
        reordered_receipt, expected_digest=valid_receipt["digest"]
    )

    tampered_receipt = copy.deepcopy(valid_receipt)
    tampered_receipt["action"]["amount"] = 501
    tampered_check = verify_receipt(
        tampered_receipt, expected_digest=valid_receipt["digest"]
    )

    # Failure followed by recovery in sequence:
    # Step 1: invalid missing 'action' field -> rejected with clear error
    # Step 2: malformed receipt missing 'digest' -> rejected with clear error
    # Step 3: valid recovery action -> accepted and verified normally
    recovery_flow = process_action_sequence(
        [
            {"action": {"amount": 500, "to": "A"}},
            {"receipt": {"action": {"action": "transfer", "amount": 500, "to": "A"}}},
            {"action": {"action": "transfer", "amount": 250, "to": "B"}},
        ]
    )

    return {
        "valid_receipt": valid_receipt,
        "valid_verification": valid_check,
        "reordered_receipt": reordered_receipt,
        "reordered_verification": reordered_check,
        "digests_equal_on_reordered_keys": (
            valid_receipt["digest"] == reordered_receipt["digest"]
        ),
        "tampered_verification": tampered_check,
        "failure_and_recovery": recovery_flow,
        "authentication_warning": AUTHENTICATION_WARNING,
        "simulated": True,
        "simulation_note": SIMULATION_NOTE,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Tamper-evident SHA-256 action receipt demonstration."
    )
    parser.add_argument(
        "--action-json",
        help="JSON object representing an action record to turn into a receipt.",
    )
    parser.add_argument(
        "--verify-json",
        help="JSON object representing a receipt to verify.",
    )
    parser.add_argument(
        "--expected-digest",
        help="Optional trusted 'sha256:...' digest to compare during --verify-json.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for creating, verifying, and demonstrating receipts."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.action_json is not None and args.verify_json is not None:
        parser.error("Provide either --action-json or --verify-json, not both.")

    if args.action_json is None and args.verify_json is None:
        print(json.dumps(run_core_demo(), indent=2))
        return 0

    if args.action_json is not None:
        try:
            action_obj = json.loads(args.action_json)
            receipt = create_receipt(action_obj)
        except json.JSONDecodeError as exc:
            err = ReceiptValidationError(
                "invalid_json",
                f"Invalid JSON passed to --action-json: {exc}",
                {"position": exc.pos},
            )
            print(json.dumps(err.to_dict(), indent=2), file=sys.stderr)
            return 1
        except ReceiptValidationError as exc:
            print(json.dumps(exc.to_dict(), indent=2), file=sys.stderr)
            return 1

        print(json.dumps(receipt, indent=2))
        return 0

    try:
        receipt_obj = json.loads(args.verify_json)
        verification = verify_receipt(
            receipt_obj, expected_digest=args.expected_digest
        )
    except json.JSONDecodeError as exc:
        err = ReceiptValidationError(
            "invalid_json",
            f"Invalid JSON passed to --verify-json: {exc}",
            {"position": exc.pos},
        )
        print(json.dumps(err.to_dict(), indent=2), file=sys.stderr)
        return 1
    except ReceiptValidationError as exc:
        print(json.dumps(exc.to_dict(), indent=2), file=sys.stderr)
        return 1

    stream = sys.stdout if verification["valid"] else sys.stderr
    print(json.dumps(verification, indent=2), file=stream)
    return 0 if verification["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
