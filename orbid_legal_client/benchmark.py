from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from typing import Any

BENCHMARK_URL = "https://orbidlegal.com/benchmark/data.json"
DEFAULT_TIMEOUT_SECONDS = 15
MAX_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MiB defensive ceiling

NOT_LEGAL_ADVICE_NOTE = (
    "Informational reference data only; not legal advice. "
    "Orbid Legal (Galaxias Inc.) is not a law firm. "
    "Verify current statutory thresholds and requirements with qualified local counsel."
)

SUPPORTED_COUNTRIES: tuple[str, ...] = (
    "germany",
    "singapore",
    "thailand",
    "vietnam",
    "indonesia",
    "malaysia",
    "philippines",
    "united-states",
)

COUNTRY_TO_BREACH_JURISDICTION: dict[str, str] = {
    "germany": "eu_gdpr",
    "thailand": "th_pdpa",
    "indonesia": "id_uupdp",
    "malaysia": "my_pdpa",
    "singapore": "sg_pdpa",
}

SUPPORTED_INSTITUTIONS: tuple[str, ...] = ("icc", "siac", "hkiac", "dis")


class BenchmarkError(RuntimeError):
    """Raised when the public benchmark dataset cannot be retrieved or parsed."""


def _build_ssl_context() -> ssl.SSLContext:
    """Use certifi CA bundle when installed (handles python.org macOS builds cleanly)."""
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def fetch_benchmark_data(timeout: float = DEFAULT_TIMEOUT_SECONDS) -> dict[str, Any]:
    """Perform a fixed read-only HTTPS GET to the public Orbid Legal benchmark JSON."""
    request = urllib.request.Request(
        BENCHMARK_URL,
        headers={
            "Accept": "application/json",
            "User-Agent": "orbidlegal-dify-plugin/0.1.0 (+https://orbidlegal.com/benchmark)",
        },
        method="GET",
    )
    ssl_context = _build_ssl_context()
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=ssl_context) as response:
            status = getattr(response, "status", 200)
            if status != 200:
                raise BenchmarkError(f"Benchmark API returned HTTP {status}.")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as err:
        raise BenchmarkError(f"Benchmark API returned HTTP {err.code}.") from None
    except urllib.error.URLError as err:
        reason = getattr(err, "reason", "network error")
        raise BenchmarkError(f"Unable to reach benchmark API ({reason}).") from None
    except TimeoutError:
        raise BenchmarkError(f"Benchmark API request timed out after {timeout}s.") from None
    except OSError as err:
        raise BenchmarkError(f"Network error contacting benchmark API ({err}).") from None

    if len(raw) > MAX_RESPONSE_BYTES:
        raise BenchmarkError("Benchmark API response exceeded maximum expected size.")

    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise BenchmarkError("Benchmark API returned invalid JSON.") from None

    if not isinstance(payload, dict) or "countries" not in payload or "arbitrationRows" not in payload:
        raise BenchmarkError("Benchmark API response did not match expected schema.")

    return payload


def _normalize_country(value: Any) -> str:
    country = str(value or "").strip().lower().replace("_", "-").replace(" ", "-")
    aliases = {
        "us": "united-states",
        "usa": "united-states",
        "de": "germany",
        "sg": "singapore",
        "th": "thailand",
        "vn": "vietnam",
        "id": "indonesia",
        "my": "malaysia",
        "ph": "philippines",
    }
    normalized = aliases.get(country, country)
    if normalized not in SUPPORTED_COUNTRIES:
        supported = ", ".join(SUPPORTED_COUNTRIES)
        raise ValueError(f"Unsupported country '{country}'. Choose one of: {supported}.")
    return normalized


def _parse_institutions(value: Any) -> list[str]:
    if value is None or str(value).strip() == "":
        return list(SUPPORTED_INSTITUTIONS)

    items = [part.strip().lower() for part in str(value).split(",") if part.strip()]
    if not items or items == ["all"]:
        return list(SUPPORTED_INSTITUTIONS)

    selected: list[str] = []
    for item in items:
        if item not in SUPPORTED_INSTITUTIONS:
            supported = ", ".join(SUPPORTED_INSTITUTIONS)
            raise ValueError(f"Unsupported institution '{item}'. Choose from: {supported} (or 'all').")
        if item not in selected:
            selected.append(item)
    return selected


def get_country_legal_benchmark(
    country: str,
    dataset: dict[str, Any] | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Return entity capital, EOR caps, severance, and data breach clock for one jurisdiction."""
    normalized = _normalize_country(country)
    data = dataset if dataset is not None else fetch_benchmark_data(timeout=timeout)

    countries = data.get("countries") or []
    entry = next((row for row in countries if str(row.get("country", "")).lower() == normalized), None)
    if entry is None:
        raise BenchmarkError(f"Jurisdiction '{normalized}' was not found in the benchmark dataset.")

    breach_code = COUNTRY_TO_BREACH_JURISDICTION.get(normalized)
    breach_rows = data.get("breachDeadlines") or []
    breach_deadline = (
        next((row for row in breach_rows if row.get("jurisdiction") == breach_code), None)
        if breach_code
        else None
    )

    breach_note = None
    if breach_deadline is None:
        breach_note = (
            "No standardized breach notification clock is published for this jurisdiction in the current "
            "live dataset. Verify applicable national or state requirements with local counsel."
        )

    return {
        "source_url": data.get("canonicalUrl") or "https://orbidlegal.com/benchmark",
        "data_url": BENCHMARK_URL,
        "generated_at": data.get("generatedAt"),
        "disclaimer": NOT_LEGAL_ADVICE_NOTE,
        "country": entry.get("country"),
        "country_label": entry.get("countryLabel"),
        "corridor_status": entry.get("corridorStatus"),
        "min_entity_capital_label": entry.get("minEntityCapitalLabel"),
        "max_eor_months": entry.get("maxEorMonths"),
        "core_role_restricted_under_eor": entry.get("coreRoleRestrictedUnderEor"),
        "severance_five_year_redundancy_months": entry.get("severanceFiveYearRedundancyMonths"),
        "key_statutes": entry.get("keyStatutes") or [],
        "breach_deadline": breach_deadline,
        "breach_deadline_note": breach_note,
        "verified_checklist_count": entry.get("verifiedChecklistCount"),
        "verified_red_line_count": entry.get("verifiedRedLineCount"),
        "template_count": entry.get("templateCount"),
        "primary_sources": entry.get("primarySources") or [],
    }


def render_country_summary(result: dict[str, Any]) -> str:
    """Format a concise plain-text summary of a country benchmark lookup."""
    eor_months = result.get("max_eor_months")
    eor_months_text = f"{eor_months} months" if eor_months is not None else "No statutory cap stated"

    restricted = result.get("core_role_restricted_under_eor")
    if restricted is True:
        restricted_text = "Yes"
    elif restricted is False:
        restricted_text = "No"
    else:
        restricted_text = "Not specified"

    sev = result.get("severance_five_year_redundancy_months")
    sev_text = f"{sev} months" if sev is not None else "No statutory formula / check local rules"

    lines = [
        f"## {result.get('country_label')} — Cross-Border Legal Benchmark",
        f"Source: {result.get('source_url')} (generated {result.get('generated_at')})",
        f"- Minimum entity capital: {result.get('min_entity_capital_label')}",
        f"- Max EOR duration: {eor_months_text}",
        f"- Core role restricted under EOR: {restricted_text}",
        f"- 5-year redundancy severance: {sev_text}",
    ]

    breach = result.get("breach_deadline")
    if isinstance(breach, dict):
        lines.append(
            f"- Data breach notification clock: {breach.get('hoursFromAwareness')} hours from awareness "
            f"({breach.get('windowType')}) — {breach.get('authorityCode')} [{breach.get('statuteCitation')}]"
        )
    elif result.get("breach_deadline_note"):
        lines.append(f"- Data breach notification clock: {result['breach_deadline_note']}")

    statutes = result.get("key_statutes") or []
    if statutes:
        lines.append("- Key statutes:")
        for statute in statutes:
            lines.append(f"  - {statute}")

    lines.append("")
    lines.append(f"Disclaimer: {result.get('disclaimer')}")
    return "\n".join(lines)


def compare_arbitration_fees(
    institutions: str | None = None,
    dataset: dict[str, Any] | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare institutional arbitration fee schedules from the live 2026 benchmark."""
    selected = _parse_institutions(institutions)
    data = dataset if dataset is not None else fetch_benchmark_data(timeout=timeout)

    raw_rows = data.get("arbitrationRows") or []
    by_inst = {str(row.get("institution", "")).lower(): row for row in raw_rows}

    schedules: list[dict[str, Any]] = []
    for inst in selected:
        row = by_inst.get(inst)
        if row is None:
            continue
        schedules.append(
            {
                "institution": row.get("institution"),
                "schedule_label": row.get("scheduleLabel"),
                "native_currency": row.get("nativeCurrency"),
                "filing_fee_usd": row.get("filingFeeUsd"),
                "sole_arbitrator_total_usd": row.get("soleTotalUsd"),
                "three_arbitrator_total_usd": row.get("threeTribunalTotalUsd"),
                "expedited_eligible": row.get("expeditedEligible"),
                "expedited_threshold_label": row.get("expeditedThresholdLabel") or None,
                "china_interim_measures_eligible": row.get("chinaInterimMeasuresEligible"),
            }
        )

    if not schedules:
        raise BenchmarkError("No matching arbitration fee schedules were found in the benchmark dataset.")

    return {
        "source_url": data.get("canonicalUrl") or "https://orbidlegal.com/benchmark",
        "data_url": BENCHMARK_URL,
        "generated_at": data.get("generatedAt"),
        "dispute_amount_usd": data.get("disputeAmountUsd"),
        "disclaimer": NOT_LEGAL_ADVICE_NOTE,
        "schedules": schedules,
    }


def _fmt_usd(value: Any) -> str:
    if value is None:
        return "See schedule (not published as fixed USD total)"
    return f"${value:,.0f}"


def render_arbitration_summary(result: dict[str, Any]) -> str:
    """Format a concise plain-text comparison of institutional arbitration fees."""
    dispute = result.get("dispute_amount_usd")
    dispute_text = f"${dispute:,.0f}" if isinstance(dispute, (int, float)) else str(dispute)

    lines = [
        f"## Arbitration Fee Schedule Comparison (Benchmark Dispute: {dispute_text})",
        f"Source: {result.get('source_url')} (generated {result.get('generated_at')})",
        "",
        "| Institution | Schedule | Currency | Filing Fee (USD) | Sole Tribunal (USD) | 3-Member Tribunal (USD) | China Interim Measures |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]

    for row in result.get("schedules") or []:
        inst = str(row.get("institution") or "").upper()
        china = "Yes" if row.get("china_interim_measures_eligible") else "No"
        lines.append(
            f"| {inst} | {row.get('schedule_label')} | {row.get('native_currency')} | "
            f"{_fmt_usd(row.get('filing_fee_usd'))} | {_fmt_usd(row.get('sole_arbitrator_total_usd'))} | "
            f"{_fmt_usd(row.get('three_arbitrator_total_usd'))} | {china} |"
        )

    lines.append("")
    lines.append(f"Disclaimer: {result.get('disclaimer')}")
    return "\n".join(lines)
