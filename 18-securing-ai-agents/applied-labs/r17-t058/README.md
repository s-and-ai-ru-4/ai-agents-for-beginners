# Applied Lab (R17-T058): Tamper-Evident Action Receipts (Failure and Recovery)

## Objective

This bounded local lab extends Lesson 18 (**Securing AI Agents with Cryptographic Receipts**) by demonstrating how to create and verify tamper-evident action receipts using canonical JSON and SHA-256 with only the Python 3 standard library (`json` and `hashlib`), and how a processor rejects invalid/missing data cleanly and recovers on the next valid input.

> **Disclaimer:** This is a local educational demonstration, **not** a real payment system, and involves **no** real external agent, service, LLM, API key, GPU, or physical device.

## Prerequisites

- Python 3.12+ (standard library only; tested on Python 3.14.7)
- A local checkout of this repository (no third-party packages like `PyNaCl` or `jcs`, no `.env` file, and no network access required)

## How It Demonstrates Lesson 18 Concepts

### 1. Canonical JSON Explanation

In JSON, two objects with identical data but different key order or whitespace serialize to different strings by default. Because cryptographic hashes operate on exact bytes, non-canonical serialization would cause equivalent payloads to produce different digests.

`canonicalize_action()` standardizes serialization using:

- `sort_keys=True` (sorts dictionary keys deterministically at every nesting depth)
- `separators=(",", ":")` (eliminates optional whitespace)
- `ensure_ascii=False` and `allow_nan=False` (strict JSON UTF-8 output, rejecting non-standard `NaN`/`Infinity`)

For `{"action": "transfer", "amount": 500, "to": "A"}` and `{"to": "A", "amount": 500, "action": "transfer"}`, both produce the exact same canonical JSON:

```text
{"action":"transfer","amount":500,"to":"A"}
```

### 2. SHA-256 Explanation

`compute_digest()` encodes the canonical JSON string as UTF-8 bytes and computes its `hashlib.sha256(...).hexdigest()` formatted as `sha256:<64 hex chars>`.

Any single-character change to the canonical action (for example changing `"amount": 500` to `"amount": 501`) changes the canonical JSON and produces a completely different SHA-256 digest.

### 3. Receipt Structure

`create_receipt(action)` emits a self-contained deterministic receipt dictionary:

```json
{
  "receipt_version": "r17-t058.sha256.v1",
  "action": {
    "action": "transfer",
    "amount": 500,
    "to": "A"
  },
  "canonical_json": "{\"action\":\"transfer\",\"amount\":500,\"to\":\"A\"}",
  "digest": "sha256:f5b0adb62704e439ac6afbe8b66971326c506222466837ad3a50be1abd9cb4d9",
  "digest_algorithm": "SHA-256",
  "integrity_only": true,
  "authentication_warning": "SHA-256 detects content modification against a trusted expected digest only; it is NOT a digital signature and does NOT authenticate who created this receipt.",
  "simulated": true,
  "simulation_note": "Local educational demonstration only, not a real payment system; no LLM, API key, or external service was invoked."
}
```

## Input and Expected Output Scenarios

### Normal Receipt Creation and Verification

Command:

```bash
python3 18-securing-ai-agents/applied-labs/r17-t058/example.py --action-json '{"action": "transfer", "amount": 500, "to": "A"}'
```

Expected digest (`stdout`, exit code `0`):

```text
sha256:f5b0adb62704e439ac6afbe8b66971326c506222466837ad3a50be1abd9cb4d9
```

### Reordered-Key Verification

Input with reversed key order:

```bash
python3 18-securing-ai-agents/applied-labs/r17-t058/example.py --action-json '{"to": "A", "amount": 500, "action": "transfer"}'
```

Because `canonicalize_action()` produces the identical canonical string `{"action":"transfer","amount":500,"to":"A"}`, the digest remains `sha256:f5b0adb62704e439ac6afbe8b66971326c506222466837ad3a50be1abd9cb4d9` and verification against that expected digest passes (`"valid": true`).

### Tampered-Argument Verification

Changing `amount` from `500` to `501` while keeping the original receipt digest:

```bash
python3 18-securing-ai-agents/applied-labs/r17-t058/example.py --verify-json '{"action": {"action": "transfer", "amount": 501, "to": "A"}, "digest": "sha256:f5b0adb62704e439ac6afbe8b66971326c506222466837ad3a50be1abd9cb4d9"}'
```

Expected output (`stderr`, exit code `1`):
- Recomputed `actual_digest`: `sha256:ef2a9330d910a47a37453ff3ef7dd19105793f365d418c0d8a23f6f6eda66da6`
- Stored `receipt_digest`: `sha256:f5b0adb62704e439ac6afbe8b66971326c506222466837ad3a50be1abd9cb4d9`
- `"valid": false`, `"digest_matches_receipt": false`, `"reason": "Tampering detected: recomputed SHA-256 digest of action does not match receipt['digest']."`

### Invalid Input and Recovery Demonstration

`process_action_sequence()` and the CLI demonstrate isolated failure handling and clean recovery:

1. **Invalid missing-action input** (`{"amount": 500, "to": "A"}`): rejected with `error_type: "missing_action_field"` (`Action record must include a non-empty string 'action' field.`).
2. **Malformed receipt missing digest** (`{"action": {"action": "transfer", "amount": 500, "to": "A"}}`): rejected with `error_type: "missing_digest"` (`Receipt is missing required 'digest' field.`).
3. **Recovery on subsequent valid input** (`{"action": "transfer", "amount": 250, "to": "B"}`): processed cleanly with `"status": "accepted"`, `"valid": true`, digest `sha256:3281268a1bec7abe7cb8efd4328cb2a79d6ea9b4fc72598b1661567d38a6545f`, and `"recovered_after_failure": true`.

Run the full combined demo (covering valid, reordered, tampered, invalid/missing, and recovery):

```bash
python3 18-securing-ai-agents/applied-labs/r17-t058/example.py
```

## Exact Execution and Test Commands

Run from the repository root:

1. **Run the combined demonstration (normal, reordered, tampered, failure, recovery):**

   ```bash
   python3 18-securing-ai-agents/applied-labs/r17-t058/example.py
   ```

2. **Create a receipt from an action JSON object:**

   ```bash
   python3 18-securing-ai-agents/applied-labs/r17-t058/example.py --action-json '{"action": "transfer", "amount": 500, "to": "A"}'
   ```

3. **Verify a receipt against an expected trusted digest:**

   ```bash
   python3 18-securing-ai-agents/applied-labs/r17-t058/example.py --verify-json '{"action": {"action": "transfer", "amount": 500, "to": "A"}, "digest": "sha256:f5b0adb62704e439ac6afbe8b66971326c506222466837ad3a50be1abd9cb4d9"}' --expected-digest 'sha256:f5b0adb62704e439ac6afbe8b66971326c506222466837ad3a50be1abd9cb4d9'
   ```

4. **Run the automated test suite:**

   ```bash
   python3 -m unittest discover -s 18-securing-ai-agents/applied-labs/r17-t058 -p "test_*.py"
   ```

## Limitations

Where this local example's simplifications stop:

- **A hash is NOT a digital signature:** SHA-256 does **not** authenticate who created a receipt. An attacker who alters `"amount": 500` to `"amount": 501` and also recomputes `receipt["digest"]` creates an internally consistent hash. Detecting that requires comparing against an independently trusted `expected_digest` or using an asymmetric signature (such as Ed25519 with a pinned public key, as shown in Lesson 18's main notebook).
- **Not a complete RFC 8785 JCS implementation across arbitrary floats:** Python's `json.dumps(..., sort_keys=True, separators=(",", ":"))` handles key ordering and whitespace deterministically for standard integers, strings, booleans, lists, and nested objects, without adding external dependencies like `jcs`.
- **Single-receipt scope (no hash chain):** Unlike Lesson 18's full multi-receipt `previous_receipt_hash` chain, each receipt here validates one standalone action record.
- **No real payment, executor, or external service:** All fixtures and outputs (`simulated: true`) are local Python demonstrations.
