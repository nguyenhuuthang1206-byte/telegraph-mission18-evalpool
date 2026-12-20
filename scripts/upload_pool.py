#!/usr/bin/env python3
"""EIP-191 signed uploader for Telegraph Evaluation Pool Material (Ethereum Sepolia).

Reads CONTRIBUTOR_PRIVATE_KEY from environment or a local .env.local file (never committed),
validates each JSONL file locally, signs the upload request per Telegraph eval-pool v1 spec,
uploads to devnode.telegraphprotocol.com, and writes a leak-free manifest to inventory/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from eth_account import Account
from eth_account.messages import encode_defunct

from validate_pool import validate_file

DEFAULT_NODE = "https://devnode.telegraphprotocol.com"
SEPOLIA_CHAIN_ID = 11155111


def load_private_key(env_path: Path | None = None) -> str:
    key = os.environ.get("CONTRIBUTOR_PRIVATE_KEY", "").strip()
    if key:
        return key
    if env_path and env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("CONTRIBUTOR_PRIVATE_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("CONTRIBUTOR_PRIVATE_KEY not found in environment or .env.local")


def sign_upload(private_key: str, intent_id: str, body: bytes, chain_id: int = SEPOLIA_CHAIN_ID) -> tuple[str, str, str]:
    acct = Account.from_key(private_key)
    body_sha256 = hashlib.sha256(body).hexdigest()
    nonce = secrets.token_hex(16)
    msg = (
        "Telegraph eval-pool submission v1\n"
        f"intent_id: {intent_id}\n"
        f"body_sha256: {body_sha256}\n"
        f"nonce: {nonce}\n"
        f"chain_id: {chain_id}"
    )
    signed = acct.sign_message(encode_defunct(text=msg))
    sig_hex = signed.signature.hex()
    if not sig_hex.startswith("0x"):
        sig_hex = "0x" + sig_hex
    return acct.address, nonce, sig_hex


def upload_jsonl(node: str, intent_id: str, jsonl_path: Path, private_key: str, chain_id: int = SEPOLIA_CHAIN_ID) -> dict:
    body = jsonl_path.read_bytes()
    address, nonce, sig = sign_upload(private_key, intent_id, body, chain_id=chain_id)
    url = f"{node.rstrip('/')}/api/evalpool/submissions?intent_id={intent_id}&submitter={address}"
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/x-ndjson",
            "X-Evalpool-Signature": sig,
            "X-Evalpool-Nonce": nonce,
            "User-Agent": "Telegraph-Mission18-EvalPool/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} uploading {intent_id}: {err_body}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool-dir", type=Path, required=True, help="Directory containing <INTENT_ID>.jsonl files")
    parser.add_argument("--env-file", type=Path, default=Path(".env.local"), help="Local env file with CONTRIBUTOR_PRIVATE_KEY")
    parser.add_argument("--node", default=DEFAULT_NODE)
    parser.add_argument("--chain-id", type=int, default=SEPOLIA_CHAIN_ID)
    parser.add_argument("--only", nargs="*", help="Optional subset of intent IDs to upload")
    parser.add_argument("--receipt-out", type=Path, default=Path("inventory/upload_receipts.json"))
    args = parser.parse_args()

    key = load_private_key(args.env_file)
    acct = Account.from_key(key)

    files = sorted(args.pool_dir.glob("*.jsonl"))
    if args.only:
        allowed = set(args.only)
        files = [f for f in files if f.stem in allowed]
    if not files:
        print("No JSONL files found to upload.", file=sys.stderr)
        return 1

    receipts = []
    for path in files:
        intent_id = path.stem
        v = validate_file(path, expected_intent=intent_id)
        if not v["ok"]:
            print(f"LOCAL VALIDATION FAILED for {intent_id}: {v['errors'][:5]}", file=sys.stderr)
            return 1
        res = upload_jsonl(args.node, intent_id, path, key, chain_id=args.chain_id)
        receipts.append({
            "intent_id": intent_id,
            "uploaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "response": res,
        })
        print(
            f"[UPLOADED] {intent_id:34s} | recv={res.get('received')} acc={res.get('accepted')} "
            f"dup={res.get('duplicate')} rej={res.get('rejected')} states={res.get('state_counts')}"
        )

    args.receipt_out.parent.mkdir(parents=True, exist_ok=True)
    args.receipt_out.write_text(
        json.dumps(
            {
                "node": args.node,
                "chain_id": args.chain_id,
                "submitter": acct.address,
                "uploaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "batches": receipts,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"Saved upload receipts to {args.receipt_out} for submitter {acct.address}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
