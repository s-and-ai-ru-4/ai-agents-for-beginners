# Applied Lab (R17-T060): Tamper-Evident Action Receipt Concept Example

## Overview and Purpose

This runnable concept example extends Lesson 18 (**Securing AI Agents with Cryptographic Receipts**) using only the Python 3 standard library. Drawing on the lesson's **Contoso Travel** agent scenario (`book_flight` / `lookup_flights`), it connects every public input and output directly to Lesson 18's core concepts:

1. **Canonical serialization:** Normalizing JSON key order and formatting so equivalent records produce identical UTF-8 bytes.
2. **Integrity digest:** Hashing canonical bytes with SHA-256 to make any modification to an action name, argument, or ID detectable.
3. **Verification, error handling, and recovery:** Recomputing the digest to catch tampering, rejecting missing/malformed inputs clearly, and recovering cleanly once corrected input is provided.

> **Local Simulation Disclaimer:** This lab is a local concept simulation/mock (`simulated: true`), **not** a production security system, real travel booking service, LLM, or external agent runtime.

## Prerequisites

- Python 3.12+ (standard library only; tested on Python 3.14.7)
- A local checkout of this repository (no third-party packages, API keys, `.env` file, GPU, or external hardware required)

## How Canonicalization Works

In Python dictionaries and JSON objects, keys can appear in any order (for example, `{"action_name": ..., "arguments": ...}` vs. `{"arguments": ..., "action_name": ...}`). Hashing uncanonicalized JSON would produce different digests for identical logical data.

`canonicalize_action()` standardizes the record using:

- `sort_keys=True` (sorts keys recursively in both the outer record and nested `arguments`)
- `separators=(",", ":")` (removes spaces/newlines around punctuation)
- `ensure_ascii=False` and `allow_nan=False` (strict UTF-8 JSON without non-standard `NaN`/`Infinity`)
- UTF-8 encoding (`canonical_json.encode("utf-8")`)

For both `SAMPLE_ACTION` and `REORDERED_SAMPLE_ACTION`, the canonical output is identical:

```text
{"action_id":"act-001","action_name":"book_flight","arguments":{"destination":"LAX","flight":"QF11","origin":"SYD","seats":2}}
```

## What the SHA-256 Digest Represents

`compute_sha256_digest()` calculates `hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()` and formats it as `sha256:<64 hex characters>`.

- It acts as a fixed-size **content fingerprint** of the exact canonical action bytes.
- Changing any character or argument (such as `seats: 2` → `3`) produces a completely different SHA-256 digest.

## Receipt Structure

`create_action_receipt(action_record)` returns:

```json
{
  "receipt_type": "concept.action_receipt.sha256.v1",
  "action_record": {
    "action_name": "book_flight",
    "arguments": {
      "origin": "SYD",
      "destination": "LAX",
      "flight": "QF11",
      "seats": 2
    },
    "action_id": "act-001"
  },
  "canonical_json": "{\"action_id\":\"act-001\",\"action_name\":\"book_flight\",\"arguments\":{\"destination\":\"LAX\",\"flight\":\"QF11\",\"origin\":\"SYD\",\"seats\":2}}",
  "sha256_digest": "sha256:05ba3fdd211e1fcc80c330264b928466e4445aa3efe1c3a160e7f062a6eceb4f",
  "lesson_concept": "Canonical JSON serialization + SHA-256 content integrity check (not an authenticated signature).",
  "security_warning": "SHA-256 detects content changes when compared against a trusted digest only; a hash alone is NOT a digital signature, does NOT authenticate who created the receipt, and can be recomputed by an attacker who modifies both the action and the stored digest.",
  "simulated": true,
  "simulation_note": "Local runnable concept simulation only; no real external action, API, LLM, or production security boundary is executed."
}
```

## Verification Process

`verify_action_receipt(receipt, trusted_digest=None)`:

1. Validates that `receipt` is a mapping containing `action_record` and a valid `sha256_digest`.
2. Re-canonicalizes `receipt["action_record"]` and recalculates its SHA-256 digest.
3. Compares the recalculated digest against `receipt["sha256_digest"]` (and against `trusted_digest` if supplied out-of-band) using `hmac.compare_digest`.
4. Returns `"valid": true` when intact or `"valid": false` with a clear tampering reason when mismatched.

## Example Input and Expected Output

### Normal Invocation

```bash
python3 18-securing-ai-agents/applied-labs/r17-t060/example.py --action-json '{"action_id": "act-001", "action_name": "book_flight", "arguments": {"origin": "SYD", "destination": "LAX", "flight": "QF11", "seats": 2}}'
```

Expected digest (`stdout`, exit code `0`):
- `canonical_json`: `{"action_id":"act-001","action_name":"book_flight","arguments":{"destination":"LAX","flight":"QF11","origin":"SYD","seats":2}}`
- `sha256_digest`: `sha256:05ba3fdd211e1fcc80c330264b928466e4445aa3efe1c3a160e7f062a6eceb4f`

Reordered JSON keys (`{"arguments": {"seats": 2, "flight": "QF11", "destination": "LAX", "origin": "SYD"}, "action_name": "book_flight", "action_id": "act-001"}`) produce the exact same `canonical_json` and `sha256_digest`.

### Tampering Example (`seats: 2` → `3`)

```bash
python3 18-securing-ai-agents/applied-labs/r17-t060/example.py --verify-json '{"action_record": {"action_id": "act-001", "action_name": "book_flight", "arguments": {"origin": "SYD", "destination": "LAX", "flight": "QF11", "seats": 3}}, "sha256_digest": "sha256:05ba3fdd211e1fcc80c330264b928466e4445aa3efe1c3a160e7f062a6eceb4f"}'
```

Expected output (`stderr`, exit code `1`):
- `recalculated_digest`: `sha256:6cec7193e2a98f141ed9fcabe084af23836fd3301f76b6313ca9ae4061892084`
- `receipt_digest`: `sha256:05ba3fdd211e1fcc80c330264b928466e4445aa3efe1c3a160e7f062a6eceb4f`
- `valid`: `false`, `matches_receipt_digest`: `false`

### Recovery Scenario

`demonstrate_recovery()` rejects an invalid action missing `arguments` (`{"action_name": "book_flight"}` → `error_code: "invalid_arguments"`), then accepts the corrected `SAMPLE_ACTION`, creates a valid receipt, and verifies it cleanly (`"recovered_successfully": true`, `"valid": true`).

Run the full built-in demonstration (normal, reordered, tampered, recovery):

```bash
python3 18-securing-ai-agents/applied-labs/r17-t060/example.py
```

## Automated Test Command and Actual Results

```bash
python3 -m unittest discover -s 18-securing-ai-agents/applied-labs/r17-t060 -p "test_*.py"
```

Actual result (`EXIT_CODE=0`):

```text
.........
----------------------------------------------------------------------
Ran 9 tests in 0.001s

OK
```

All 9 tests in `test_example.py` cover valid receipt creation/verification, reordered keys, tampered arguments, missing digest, malformed receipts, empty/invalid input types, optional `action_id`/empty arguments/UTF-8 boundaries, recovery after invalid input, and CLI execution.

## Limitations and Security Warnings

- **SHA-256 detects changes only against a trusted digest:** Comparing against `receipt["sha256_digest"]` alone only catches un-updated edits.
- **A hash alone does NOT prove who created the receipt and is NOT a digital signature:** An attacker who modifies `action_record` and recomputes `sha256_digest` produces a self-consistent receipt unless you verify against a separately pinned `trusted_digest` or use an asymmetric signature (such as Ed25519 with a pinned public key, as taught in Lesson 18).
- **No external execution or production guarantee:** This local simulation performs no real booking, network call, or policy enforcement and is strictly an educational concept demonstration.
