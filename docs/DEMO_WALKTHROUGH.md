# Reproducible Verification Walkthrough

This walkthrough lets reviewers verify every claim in this submission without access to hidden evaluation prompts.

## 1. Local schema, signature, and anti-duplication tests

```bash
python -m unittest discover -s tests -v
```

Expected output: `Ran 7 tests ... OK` (covers valid EIP-191 signed rows, missing `truth` rejection, identical `chosen`/`rejected` rejection, Go-JSON `<`/`>`/`&` canonical escaping, tampered signature detection, 5-shingle Jaccard >= 0.85 near-duplicate detection, and the 3-row illustrative fixture).

## 2. Illustrative fixture check

```bash
python scripts/validate_pool.py fixtures/sample_schema_check.jsonl
```

Expected output:
```text
[PASS] fixtures/sample_schema_check.jsonl: rows=3 verified_sigs=0 errors=0 warnings=0
```

## 3. Live Sepolia devnode verification

```bash
python scripts/verify_live_devnode.py --submitter 0xA93A265cCdc06E3EcD8D95E1bB3609c58022FBb1
```

Verified output (`2026-12-20T04:11:33Z`, Epoch 231):
- `Total rows: 120 | Unique hashes: 120`
- `Statuses: {'admitted': 120}`
- `Provenance: {'attested': 120}`
- `GRID_POWER_PRICE | mine={'admitted': 12} | pool_submitters=3/3 (epoch 231)`
- All 9 other Mission 18 intents: `mine={'admitted': 12}` each, 0 rejected, 0 quarantined.

## 4. Direct HTTP check (no scripts needed)

Open or curl:
```bash
curl -s "https://devnode.telegraphprotocol.com/api/evalpool/submissions/mine?submitter=0xA93A265cCdc06E3EcD8D95E1bB3609c58022FBb1"
curl -s "https://devnode.telegraphprotocol.com/api/evalpool/status?intent_id=GRID_POWER_PRICE"
```
