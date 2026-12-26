"""Unit and live-API smoke tests for orbidlegal/cross-border-legal-benchmark."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from orbid_legal_client import (  # noqa: E402
    SUPPORTED_COUNTRIES,
    SUPPORTED_INSTITUTIONS,
    compare_arbitration_fees,
    fetch_benchmark_data,
    get_country_legal_benchmark,
    render_arbitration_summary,
    render_country_summary,
)


class TestOrbidLegalBenchmarkPlugin(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dataset = fetch_benchmark_data(timeout=15)

    def test_live_schema_has_expected_entities(self) -> None:
        self.assertIn("countries", self.dataset)
        self.assertIn("arbitrationRows", self.dataset)
        self.assertIn("breachDeadlines", self.dataset)
        countries = {row["country"] for row in self.dataset["countries"]}
        for expected in SUPPORTED_COUNTRIES:
            self.assertIn(expected, countries)
        institutions = {row["institution"] for row in self.dataset["arbitrationRows"]}
        for expected in SUPPORTED_INSTITUTIONS:
            self.assertIn(expected, institutions)

    def test_country_lookup_all_eight_jurisdictions(self) -> None:
        for slug in SUPPORTED_COUNTRIES:
            result = get_country_legal_benchmark(slug, dataset=self.dataset)
            self.assertEqual(result["country"], slug)
            self.assertTrue(result["country_label"])
            self.assertTrue(result["min_entity_capital_label"])
            summary = render_country_summary(result)
            self.assertIn("Disclaimer:", summary)
            self.assertIn("not legal advice", summary.lower())

    def test_germany_has_eu_gdpr_breach_clock(self) -> None:
        result = get_country_legal_benchmark("germany", dataset=self.dataset)
        self.assertEqual(result["max_eor_months"], 18)
        self.assertIsNotNone(result["breach_deadline"])
        self.assertEqual(result["breach_deadline"]["jurisdiction"], "eu_gdpr")
        self.assertEqual(result["breach_deadline"]["hoursFromAwareness"], 72)

    def test_alias_and_missing_breach_clock_note(self) -> None:
        result = get_country_legal_benchmark("us", dataset=self.dataset)
        self.assertEqual(result["country"], "united-states")
        self.assertIsNone(result["breach_deadline"])
        self.assertTrue(result["breach_deadline_note"])

    def test_invalid_country_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            get_country_legal_benchmark("atlantis", dataset=self.dataset)

    def test_compare_all_arbitration_fees(self) -> None:
        result = compare_arbitration_fees(dataset=self.dataset)
        returned = [row["institution"] for row in result["schedules"]]
        self.assertEqual(returned, list(SUPPORTED_INSTITUTIONS))
        summary = render_arbitration_summary(result)
        for inst in ("ICC", "SIAC", "HKIAC", "DIS"):
            self.assertIn(inst, summary)
        self.assertIn("not legal advice", summary.lower())

    def test_compare_subset_arbitration_fees(self) -> None:
        result = compare_arbitration_fees("icc, siac", dataset=self.dataset)
        self.assertEqual([row["institution"] for row in result["schedules"]], ["icc", "siac"])

    def test_invalid_institution_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            compare_arbitration_fees("icc,unknown", dataset=self.dataset)

    def test_live_end_to_end_fetch_without_fixture(self) -> None:
        country_res = get_country_legal_benchmark("singapore")
        self.assertEqual(country_res["country"], "singapore")
        self.assertEqual(country_res["breach_deadline"]["jurisdiction"], "sg_pdpa")
        arb_res = compare_arbitration_fees("siac")
        self.assertEqual(len(arb_res["schedules"]), 1)
        self.assertEqual(arb_res["schedules"][0]["institution"], "siac")

    def test_dify_plugin_manifests_and_modules_load(self) -> None:
        """Verify provider and tool modules import cleanly when dify_plugin is installed."""
        import importlib

        try:
            import dify_plugin  # noqa: F401
        except ImportError:
            self.skipTest("dify_plugin not installed in this Python interpreter")

        provider_mod = importlib.import_module("provider.orbid_legal")
        country_tool_mod = importlib.import_module("tools.get_country_legal_benchmark")
        arb_tool_mod = importlib.import_module("tools.compare_arbitration_fees")

        self.assertTrue(hasattr(provider_mod, "OrbidLegalProvider"))
        self.assertTrue(hasattr(country_tool_mod, "GetCountryLegalBenchmarkTool"))
        self.assertTrue(hasattr(arb_tool_mod, "CompareArbitrationFeesTool"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
