# Telegraph MCP Usage Evidence — Mission 18 (Science & Engineering)

Reproducible Telegraph MCP verification run on **Ethereum Sepolia (Anjoman Testnet Escrow)** at **$0 real cost**.

## Client, server, and accounting details

- **Executed at (UTC):** `2026-12-20T06:20:04.143Z`
- **MCP package / server:** `@telegraphprotocol/telegraph-protocol-mcp@latest` (`telegraph` / `Telegraph Protocol` v`2.4.3`)
- **Client runtime:** Node.js `v26.13.1`, stdio runner [`scripts/run_mcp_check.mjs`](../scripts/run_mcp_check.mjs)
- **Network & payment mode:** Ethereum Sepolia (`chain_id: 11155111`), Anjoman Testnet Escrow funded via Faucet (`5.00` test USDC, `$0` real money)
- **Tools discovered (8):** `telegraph_ask`, `telegraph_ask_miner`, `telegraph_find_intents`, `telegraph_intent`, `telegraph_find_miners`, `telegraph_ranking`, `telegraph_account`, `telegraph_docs`
- **Tool invoked:** `telegraph_ask`
- **Signal hash:** `0x5b7c0ef02b1e6d4659ab1ea8528dd3cc42c7233e7872884ace5613f4977ad6f2`
- **Charged cost (`cost_usd`):** `0` (testnet escrow)

## Mission 18 query sent

> Mission 18 engineering check: Compare 6061-T6 vs 5052-H32 aluminum alloy yield strength (MPa), density (g/cm3), and marine corrosion suitability for a prototype bracket requiring >= 240 MPa yield strength. Include units and assumptions.

## Observed result and Mission 18 finding

The full sanitized JSON response is stored in [`inventory/mcp_evidence_raw.json`](../inventory/mcp_evidence_raw.json).

1. **Engineering conclusion returned:** Recommends `6061-T6` (minimum 0.2% yield ~240 MPa, typical ~276 MPa, density 2.70 g/cm3) over `5052-H32` (minimum ~160 MPa, typical ~193 MPa, density 2.68 g/cm3), noting 6061-T6 requires anodizing/coating and galvanic isolation for marine service and loses HAZ strength if welded.
2. **Genuine network routing gap observed:** The Telegraph response explicitly noted:
   > *"The research capabilities I called were routed to unrelated providers (a clinical-lab service and a drug-label service). They returned no data."*
   This real request directly confirms the need for stronger Science & Engineering evaluation pool coverage and domain-specific scoring across Mission 18 intents.

## Reproduce

Set `TELEGRAPH_API_KEY` from [anjoman.ai/dashboard/api-keys](https://anjoman.ai/dashboard/api-keys) (funded via Sepolia Faucet + Escrow) and run:

```bash
node scripts/run_mcp_check.mjs
```
