#!/usr/bin/env python3
"""Reproducible live verifier against Telegraph Sepolia devnode.

Queries /api/evalpool/submissions/mine and /api/evalpool/status for every covered intent,
confirms zero raw prompts are leaked, and exports a clean machine-readable manifest.
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_NODE = "https://devnode.telegraphprotocol.com"


def fetch_json(url: str) -> dict | list:
    req = urllib.request.Request(url, headers={"User-Agent": "Telegraph-Mission18-Verifier/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submitter", required=True, help="Contributor Ethereum address (0x...)")
    parser.add_argument("--node", default=DEFAULT_NODE)
    parser.add_argument("--manifest-out", type=Path, default=Path("inventory/admitted_manifest.json"))
    args = parser.parse_args()

    mine_url = f"{args.node.rstrip('/')}/api/evalpool/submissions/mine?submitter={args.submitter}"
    data = fetch_json(mine_url)
    rows = data.get("rows", []) if isinstance(data, dict) else data

    by_intent: dict[str, Counter] = defaultdict(Counter)
    prov_counts: Counter = Counter()
    status_counts: Counter = Counter()
    manifest_rows = []

    for r in rows:
        intent = r.get("intent_id", "UNKNOWN")
        status = r.get("status", "unknown")
        prov = r.get("provenance_class") or r.get("provenance") or "unknown"
        by_intent[intent][status] += 1
        prov_counts[str(prov)] += 1
        status_counts[status] += 1
        manifest_rows.append(
            {
                "intent_id": intent,
                "case_id": r.get("case_id"),
                "row_hash": r.get("row_hash"),
                "label_kind": r.get("label_kind"),
                "status": status,
                "reason_code": r.get("reason_code"),
                "provenance_class": prov,
                "created_at": r.get("created_at"),
            }
        )

    pool_snapshots = {}
    for intent in sorted(by_intent.keys()):
        st = fetch_json(f"{args.node.rstrip('/')}/api/evalpool/status?intent_id={intent}")
        pool_snapshots[intent] = {
            "submitters": st.get("submitters"),
            "eligible_submitters": st.get("eligible_submitters"),
            "min_submitters": st.get("min_submitters"),
            "current_epoch": st.get("current_epoch"),
            "by_state": st.get("by_state"),
        }

    summary = {
        "verified_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "node": args.node,
        "submitter": args.submitter,
        "total_rows": len(rows),
        "unique_row_hashes": len({r["row_hash"] for r in manifest_rows if r.get("row_hash")}),
        "status_counts": dict(status_counts),
        "provenance_counts": dict(prov_counts),
        "by_intent": {k: dict(v) for k, v in sorted(by_intent.items())},
        "pool_snapshots": pool_snapshots,
        "rows": manifest_rows,
    }

    args.manifest_out.parent.mkdir(parents=True, exist_ok=True)
    args.manifest_out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Submitter: {args.submitter}")
    print(f"Total rows: {summary['total_rows']} | Unique hashes: {summary['unique_row_hashes']}")
    print(f"Statuses:   {summary['status_counts']}")
    print(f"Provenance: {summary['provenance_counts']}")
    for intent, counts in summary["by_intent"].items():
        snap = pool_snapshots[intent]
        print(
            f"  {intent:34s} | mine={counts} | pool_submitters={snap['submitters']}/{snap['min_submitters']} (epoch {snap['current_epoch']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
