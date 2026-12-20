# Telegraph Season II Part 2 — Mission 18 Evaluation Pool Material

Evaluation Pool Material and verification tooling for [Telegraph Hackathon — Season II Part 2](https://anjoman.ai/dashboard/hackathon/season-2/part-2) (**Track 03: Evaluation Pool Material**, **Mission 18 — Science & Engineering**, [`telegraphprotocol/bounties#268`](https://github.com/telegraphprotocol/bounties/issues/268)).

## Summary of live verified state

- **Network:** Ethereum Sepolia (`chain_id: 11155111`), node `https://devnode.telegraphprotocol.com`
- **Contributor address:** `0xA93A265cCdc06E3EcD8D95E1bB3609c58022FBb1`
- **Verified live count (`2026-12-20T04:11:33Z`, Epoch 231):** **120 admitted rows** (120 unique `row_hash` values across 10 Mission 18 canonical intents, 12 rows per intent)
- **Acceptance rate:** **120 / 120 (100.0%)** — 0 rejected, 0 duplicate, 0 quarantined
- **Provenance class:** `attested` (120 / 120, backed by authoritative public reference URLs from NIST, IEEE, EIA, ENTSO-E, MatWeb, SciPy, scikit-learn, OpenAlex, and Python/C standards)
- **Stuck pool unlocked:** `GRID_POWER_PRICE` moved from **2/3** to **3/3** distinct submitters (12 admitted rows queued for Epoch 232 freeze)
- **Leakage policy:** Zero raw evaluation prompts, reference truths, or chosen/rejected answers are published in this repository. Only the leak-free devnode manifest (`inventory/admitted_manifest.json`), upload receipts, validators, and a 3-row illustrative test fixture (`fixtures/sample_schema_check.jsonl`, not uploaded to the live pool) are public.

Live devnode verification endpoint:
[`GET /api/evalpool/submissions/mine?submitter=0xA93A265cCdc06E3EcD8D95E1bB3609c58022FBb1`](https://devnode.telegraphprotocol.com/api/evalpool/submissions/mine?submitter=0xA93A265cCdc06E3EcD8D95E1bB3609c58022FBb1)

## Design focus

Every row targets a concrete failure mode common in scientific and engineering tasks:

- **Judge-window discipline:** Every prompt stays within 400 characters and every `truth` within 700 characters so the scoring judge sees the full specification, units, formula, and reference answer without truncation.
- **Reproducible numerical checks:** Engineering calculations (three-phase active power, transformer core/copper losses, BESS round-trip arbitrage, PT100 2-wire lead bias, Type-K cold-junction offset, cantilever deflection, Reynolds number, MOSFET thermal resistance, ideal gas Kelvin scaling) are computed directly in Python before serialization.
- **Realistic wrong answers:** Each `rejected` answer embeds a plausible domain mistake (omitting `sqrt(3)`, using Celsius instead of Kelvin in Stefan-Boltzmann or Carnot formulas, random shuffling time-series splits, integer division truncation in C ADC math, wrong Modbus word order, or confusing 6061-O with 6061-T6 temper) rather than trivial gibberish.

## Repository layout

- `INVENTORY.md` — per-intent breakdown, pool submitter counts, primary reference sources, and honest limitations.
- `inventory/admitted_manifest.json` — machine-readable manifest of all 120 admitted `row_hash` and `case_id` records (zero raw prompts).
- `inventory/upload_receipts.json` — raw HTTP 200 responses from `POST /api/evalpool/submissions` for all 10 batches.
- `scripts/validate_pool.py` — local validator checking UTF-8, control characters, byte/character bounds, `preference_pair` fields, judge window lengths, exact/near-duplicate prompts (5-shingle Jaccard >= 0.85), Go-JSON canonicalization, and EIP-191 provenance signatures.
- `scripts/upload_pool.py` — EIP-191 signed uploader (`Telegraph eval-pool submission v1`, `chain_id: 11155111`).
- `scripts/verify_live_devnode.py` — live verifier querying `/api/evalpool/submissions/mine` and `/api/evalpool/status`.
- `tests/test_validators.py` — unit and regression test suite (7 test cases).
- `fixtures/sample_schema_check.jsonl` — 3 clearly labeled illustrative fixture rows for local CI testing (not uploaded).
- `docs/DEMO_WALKTHROUGH.md` — end-to-end verification walkthrough and commands.
- `docs/MCP_EVIDENCE.md` — Telegraph MCP request evidence on Ethereum Sepolia.

## Reproduce and verify locally

Requires Python 3.10+ (`eth-account` needed only for EIP-191 signature tests and uploads; `verify_live_devnode.py` uses only the Python standard library):

```bash
# 1. Run validator unit tests (7/7)
python -m unittest discover -s tests -v

# 2. Validate the illustrative fixture
python scripts/validate_pool.py fixtures/sample_schema_check.jsonl

# 3. Verify all 120 live admitted rows on Telegraph Sepolia devnode
python scripts/verify_live_devnode.py --submitter 0xA93A265cCdc06E3EcD8D95E1bB3609c58022FBb1
```

## Limitations and disclosures

- **Testnet only:** All uploads and MCP checks run on Ethereum Sepolia (`chain_id: 11155111`) at $0 real cost; no mainnet claims are made.
- **Epoch freeze timing:** Rows uploaded during Epoch 231 enter `admitted` state and promote to `eligible` at the Epoch 232 snapshot freeze.
- **Provenance class:** Rows carry EIP-191 `source_signer`/`source_signature` fields and public reference URLs; devnode currently records them as `attested` (120/120).

## License

Apache-2.0 — see [LICENSE](LICENSE).
