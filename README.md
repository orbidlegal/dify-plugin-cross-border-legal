# Orbid Cross-Border Legal Benchmark (Dify Tool Plugin)

A free, read-only, zero-API-key Dify tool plugin that queries [Orbid Legal's](https://orbidlegal.com) public **2026 Cross-Border Legal Benchmark** JSON API (`https://orbidlegal.com/benchmark/data.json`).

- **Source repository:** https://github.com/orbidlegal/dify-plugin-cross-border-legal
- **Benchmark web page:** https://orbidlegal.com/benchmark
- **Related open-source playbooks & MCP:** https://github.com/orbidlegal/cross-border-legal-playbooks
- **License:** MIT

> **Not legal advice.** This plugin provides informational reference data only. Orbid Legal (Galaxias Inc.) is not a law firm. Always verify current statutory thresholds, licensing conditions, and filing deadlines with qualified local counsel.

## Tools

### 1. `get_country_legal_benchmark`
Query entity minimum capital baselines, Employer of Record (EOR) duration caps and core-role restrictions, 5-year redundancy severance benchmarks, key statutes, primary regulatory sources, and data breach notification clocks (when published in the live dataset).

- **Parameter:** `country` (required select): `germany`, `singapore`, `thailand`, `vietnam`, `indonesia`, `malaysia`, `philippines`, or `united-states`.
- **Output:** Structured JSON payload plus a concise Markdown summary.
- **Note on breach clocks:** The live dataset currently publishes standardized breach notification clocks for `germany` (EU GDPR), `thailand` (PDPA), `indonesia` (UU PDP), `malaysia` (PDPA), and `singapore` (PDPA). For `vietnam`, `philippines`, and `united-states`, `breach_deadline` is returned as `null` with an explicit verification note.

### 2. `compare_arbitration_fees`
Compare institutional arbitration fee schedules from the live 2026 benchmark dataset (normalized to the benchmark dispute amount, currently USD 1,000,000).

- **Parameter:** `institutions` (optional string): comma-separated subset of `icc`, `siac`, `hkiac`, `dis`, or omit / pass `all` to compare all four.
- **Output:** Structured JSON payload (filing fees, sole arbitrator totals, 3-member tribunal totals, native currency, expedited procedure notes, China interim measures eligibility) plus a Markdown comparison table.

## Setup

1. Install **Orbid Cross-Border Legal Benchmark** from the Dify Marketplace (or upload the `.difypkg` release file in your Dify workspace).
2. **No API key or credentials required.** The plugin is immediately ready after installation.
3. Add **Get country legal benchmark** or **Compare arbitration fees** as a node in any Dify Workflow, Chatflow, or Agent app.

## Usage Example

- Workflow node `get_country_legal_benchmark` with `country: "germany"` returns GmbH/UG minimum capital baselines, the 18-month EOR/AÜG cap, 2.5-month 5-year redundancy baseline, key statutes, and the 72-hour EU GDPR breach notification clock.
- Workflow node `compare_arbitration_fees` with `institutions: "icc,siac,dis"` returns a side-by-side USD fee comparison table for the benchmark dispute amount.

## Required APIs & Credentials

- **API keys / authentication:** None required. This plugin performs unauthenticated, read-only `GET` requests to a single public static JSON endpoint.

## Connection Requirements

- Outbound HTTPS (port 443) access to **one fixed domain only**:
  - `https://orbidlegal.com/benchmark/data.json`
- Request timeout: `15` seconds per request, with a `2 MiB` response size ceiling.
- No arbitrary URL fetching, no redirects to user-provided URLs, no local file writes, and no code or shell execution.

## Privacy & Security

See [`PRIVACY.md`](./PRIVACY.md). The plugin collects **no personal data**, stores **no data**, and sends **no user prompts or documents** externally. Only the fixed public benchmark JSON file is retrieved via HTTPS GET.

## Local Development & Testing

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 tests/test_plugin.py
```

## Contact

- Email: founders@orbidlegal.com
- Website: https://orbidlegal.com
