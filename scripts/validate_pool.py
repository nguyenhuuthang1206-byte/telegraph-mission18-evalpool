#!/usr/bin/env python3
"""Zero-dependency validator for Telegraph Evaluation Pool Material JSONL files.

Checks every row against Telegraph's published protocol rules:
- Valid UTF-8 JSON object per line, <= 64 KiB per row, no NUL or control chars
- Required fields by label_kind (preference_pair requires truth, chosen, rejected)
- Length bounds (prompt: 16..16000, truth/chosen/rejected: 8..32000 after NFC + whitespace collapse)
- Distinctness: chosen != rejected, truth != rejected
- Judge visibility check: warns if prompt > 400 chars or truth > 700 chars
- Intra-file exact duplicate and near-duplicate (>= 85% token/shingle Jaccard) detection
- Canonical Go-JSON Keccak-256 row_hash calculation and optional EIP-191 provenance verification
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

MAX_ROW_BYTES = 64 * 1024
MIN_PROMPT_CHARS = 16
MAX_PROMPT_CHARS = 16000
MIN_ANSWER_CHARS = 8
MAX_ANSWER_CHARS = 32000
JUDGE_PROMPT_WINDOW = 400
JUDGE_TRUTH_WINDOW = 700
NEAR_DUP_THRESHOLD = 0.85
VALID_LABEL_KINDS = {"preference_pair", "ground_truth", "graded_exemplar"}
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def normalize_text(text: str) -> str:
    nfc = unicodedata.normalize("NFC", text)
    return re.sub(r"\s+", " ", nfc).strip()


def go_json_escape(value: str) -> str:
    """Escape a string identically to Go's encoding/json (including <, >, &)."""
    encoded = json.dumps(value, ensure_ascii=False)
    return (
        encoded.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def canonical_row_bytes(row: dict[str, Any]) -> bytes:
    """Build Telegraph's canonical compact JSON representation for row_hash.

    Key order: prompt, chosen, rejected, and truth (if present).
    """
    parts = [
        f'"prompt":{go_json_escape(normalize_text(row["prompt"]))}',
        f'"chosen":{go_json_escape(normalize_text(row.get("chosen", "")))}',
        f'"rejected":{go_json_escape(normalize_text(row.get("rejected", "")))}',
    ]
    truth = row.get("truth")
    if truth:
        parts.append(f'"truth":{go_json_escape(normalize_text(truth))}')
    return ("{" + ",".join(parts) + "}").encode("utf-8")


def compute_row_hash(row: dict[str, Any]) -> str | None:
    """Compute Keccak-256 hex digest (without 0x prefix) if eth_utils/eth_hash is available."""
    try:
        from eth_utils import keccak  # type: ignore
    except ImportError:
        return None
    return keccak(canonical_row_bytes(row)).hex()


def verify_provenance_signature(row: dict[str, Any]) -> tuple[bool, str]:
    prov = row.get("provenance") or {}
    signer = prov.get("source_signer")
    sig = prov.get("source_signature")
    if not signer and not sig:
        return True, "no_signature"
    if not signer or not sig:
        return False, "incomplete provenance signature fields"
    try:
        from eth_account import Account  # type: ignore
        from eth_account.messages import encode_defunct  # type: ignore
    except ImportError:
        return True, "skipped_eth_account_unavailable"
    rhash = compute_row_hash(row)
    if rhash is None:
        return True, "skipped_keccak_unavailable"
    recovered = Account.recover_message(encode_defunct(text="0x" + rhash), signature=sig)
    if recovered.lower() != signer.lower():
        return False, f"provenance signer mismatch: recovered {recovered}, expected {signer}"
    return True, "verified"


def shingles(text: str, k: int = 5) -> set[str]:
    norm = normalize_text(text).lower()
    if len(norm) <= k:
        return {norm}
    return {norm[i : i + k] for i in range(len(norm) - k + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def validate_row(row: dict[str, Any], line_no: int, expected_intent: str | None = None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    raw_bytes = json.dumps(row, ensure_ascii=False).encode("utf-8")
    if len(raw_bytes) > MAX_ROW_BYTES:
        errors.append(f"line {line_no}: row exceeds {MAX_ROW_BYTES} bytes")

    label_kind = row.get("label_kind", "preference_pair")
    if label_kind not in VALID_LABEL_KINDS:
        errors.append(f"line {line_no}: unsupported label_kind={label_kind!r}")
        return errors, warnings

    if expected_intent and row.get("intent_id") and row["intent_id"] != expected_intent:
        errors.append(f"line {line_no}: intent_id {row['intent_id']!r} != {expected_intent!r}")

    if "source" in row:
        errors.append(f"line {line_no}: 'source' field is only valid for truth_source rows")

    for field in ("prompt", "truth", "chosen", "rejected"):
        val = row.get(field)
        if val is not None:
            if not isinstance(val, str):
                errors.append(f"line {line_no}: {field} must be a string")
                continue
            if CONTROL_RE.search(val):
                errors.append(f"line {line_no}: {field} contains disallowed control characters")

    prompt_raw = row.get("prompt", "")
    truth_raw = row.get("truth", "")
    chosen_raw = row.get("chosen", "")
    rejected_raw = row.get("rejected", "")

    prompt = normalize_text(prompt_raw) if isinstance(prompt_raw, str) else ""
    truth = normalize_text(truth_raw) if isinstance(truth_raw, str) else ""
    chosen = normalize_text(chosen_raw) if isinstance(chosen_raw, str) else ""
    rejected = normalize_text(rejected_raw) if isinstance(rejected_raw, str) else ""

    if not (MIN_PROMPT_CHARS <= len(prompt) <= MAX_PROMPT_CHARS):
        errors.append(f"line {line_no}: normalized prompt length {len(prompt)} outside [{MIN_PROMPT_CHARS}, {MAX_PROMPT_CHARS}]")

    if label_kind == "preference_pair":
        for name, val in (("truth", truth), ("chosen", chosen), ("rejected", rejected)):
            if not val:
                errors.append(f"line {line_no}: preference_pair requires non-empty {name}")
            elif not (MIN_ANSWER_CHARS <= len(val) <= MAX_ANSWER_CHARS):
                errors.append(f"line {line_no}: {name} length {len(val)} outside [{MIN_ANSWER_CHARS}, {MAX_ANSWER_CHARS}]")
        if chosen and rejected and chosen == rejected:
            errors.append(f"line {line_no}: chosen and rejected must differ")
        if truth and rejected and truth == rejected:
            errors.append(f"line {line_no}: truth and rejected must differ")
    else:
        if not chosen or not (MIN_ANSWER_CHARS <= len(chosen) <= MAX_ANSWER_CHARS):
            errors.append(f"line {line_no}: {label_kind} requires valid chosen")
        if rejected and chosen == rejected:
            errors.append(f"line {line_no}: chosen and rejected must differ")

    if len(prompt) > JUDGE_PROMPT_WINDOW:
        warnings.append(f"line {line_no}: prompt is {len(prompt)} chars (> {JUDGE_PROMPT_WINDOW} judge window; ensure key facts come first)")
    if len(truth) > JUDGE_TRUTH_WINDOW:
        warnings.append(f"line {line_no}: truth is {len(truth)} chars (> {JUDGE_TRUTH_WINDOW} judge window; ensure core answer comes first)")

    sig_ok, sig_msg = verify_provenance_signature(row)
    if not sig_ok:
        errors.append(f"line {line_no}: {sig_msg}")

    return errors, warnings


def validate_file(path: Path, expected_intent: str | None = None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    seen_prompts: dict[str, int] = {}
    prompt_shingles: list[tuple[int, set[str]]] = []
    row_count = 0
    verified_sigs = 0

    raw_lines = path.read_text(encoding="utf-8").splitlines()
    for idx, line in enumerate(raw_lines, start=1):
        if not line.strip():
            continue
        row_count += 1
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {idx}: invalid JSON: {exc}")
            continue
        if not isinstance(row, dict):
            errors.append(f"line {idx}: JSON line must be an object")
            continue

        row_errs, row_warns = validate_row(row, idx, expected_intent=expected_intent)
        errors.extend(row_errs)
        warnings.extend(row_warns)

        sig_ok, sig_msg = verify_provenance_signature(row)
        if sig_ok and sig_msg == "verified":
            verified_sigs += 1

        prompt = normalize_text(str(row.get("prompt", "")))
        if prompt in seen_prompts:
            errors.append(f"line {idx}: duplicate normalized prompt (first seen at line {seen_prompts[prompt]})")
        else:
            seen_prompts[prompt] = idx
            sh = shingles(prompt)
            for prev_line, prev_sh in prompt_shingles:
                sim = jaccard(sh, prev_sh)
                if sim >= NEAR_DUP_THRESHOLD:
                    errors.append(
                        f"line {idx}: near-duplicate prompt of line {prev_line} (5-shingle Jaccard={sim:.3f} >= {NEAR_DUP_THRESHOLD})"
                    )
                    break
            prompt_shingles.append((idx, sh))

    return {
        "file": str(path),
        "rows": row_count,
        "verified_signatures": verified_sigs,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "ok": len(errors) == 0 and row_count > 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="JSONL files to validate")
    parser.add_argument("--intent", help="Optional expected intent_id")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    results = [validate_file(f, expected_intent=args.intent) for f in args.files]
    overall_ok = all(r["ok"] for r in results)

    if args.json:
        print(json.dumps({"ok": overall_ok, "files": results}, indent=2, ensure_ascii=False))
    else:
        for r in results:
            status = "PASS" if r["ok"] else "FAIL"
            print(
                f"[{status}] {r['file']}: rows={r['rows']} verified_sigs={r['verified_signatures']} "
                f"errors={r['error_count']} warnings={r['warning_count']}"
            )
            for err in r["errors"][:20]:
                print(f"  ERROR: {err}")
            for warn in r["warnings"][:5]:
                print(f"  WARN:  {warn}")

    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
