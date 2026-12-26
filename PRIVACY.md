# Privacy Policy — Orbid Cross-Border Legal Benchmark (Dify Plugin)

**Effective Date:** December 26, 2026  
**Publisher:** Orbid Legal (Galaxias Inc.)  
**Contact:** founders@orbidlegal.com  
**Source Code:** https://github.com/orbidlegal/dify-plugin-cross-border-legal

## Summary

This plugin **does not collect, store, persist, log, or sell any personal data or user data**.

## What Data Is Sent Externally

- The plugin performs a single, fixed, read-only HTTPS `GET` request to:
  `https://orbidlegal.com/benchmark/data.json`
- Tool parameters (such as a selected country slug like `germany` or arbitration institution code like `siac`) are **processed locally inside the plugin runtime** to filter the retrieved JSON document and are **not transmitted** to `orbidlegal.com` or any third party as query parameters, headers, or request bodies.
- No API keys, user credentials, prompts, documents, or personally identifiable information (PII) are requested, read, or transmitted.

## Standard Web Server Logs

Like any standard HTTPS web request, the static hosting infrastructure serving `https://orbidlegal.com/benchmark/data.json` may temporarily observe standard HTTP connection metadata (such as the connecting server's IP address, timestamp, and User-Agent string `orbidlegal-dify-plugin/0.1.0 (+https://orbidlegal.com/benchmark)`) for operational reliability and abuse prevention.

## Data Retention & Third Parties

- The plugin itself retains no data between invocations and writes no local files.
- The plugin shares no user data with any third party.

## Not Legal Advice

All benchmark outputs are informational reference data only and do **not** constitute legal advice. Orbid Legal (Galaxias Inc.) is not a law firm. Always confirm current statutory rules with qualified local counsel.
