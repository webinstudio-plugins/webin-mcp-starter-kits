#!/usr/bin/env python3
"""Unit tests for macro_tracker.py (Python stdlib unittest, zero external deps)."""
from __future__ import annotations

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import macro_tracker as mt  # noqa: E402


class TestClientRoutingAndFormatting(unittest.TestCase):
    def test_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = mt.MacroLiquidityClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("fed-liquidity", {"days": 30})
            self.assertEqual(
                url,
                f"{mt.DIRECT_BASE_URL}/v1/preview/macro/fed-liquidity?days=30",
            )
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)
            self.assertIn("webinstudio-fed-liquidity-macro-tracker", headers["User-Agent"])

    def test_webin_api_key_routes_to_paid_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_TEST_KEY"}, clear=True):
            client = mt.MacroLiquidityClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request(
                "fx-rates", {"base": "USD", "symbols": "EUR,KRW,JPY,GBP,CNY", "days": 14}
            )
            self.assertTrue(url.startswith(f"{mt.DIRECT_BASE_URL}/v1/macro/fx-rates?"))
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_TEST_KEY")

    def test_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_TEST_KEY"}, clear=True):
            client = mt.MacroLiquidityClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("policy-rates", {"days": 10})
            self.assertIn("/v1/preview/macro/policy-rates?", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_macro_key_123"}, clear=True):
            client = mt.MacroLiquidityClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("treasury-debt", {"days": 30})
            self.assertEqual(
                url,
                f"https://{mt.DEFAULT_RAPIDAPI_HOST}/v1/macro/treasury-debt?days=30",
            )
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_macro_key_123")
            self.assertEqual(headers["X-RapidAPI-Host"], mt.DEFAULT_RAPIDAPI_HOST)

    def test_number_billions_trillions_bps_and_fx_formatting(self) -> None:
        self.assertEqual(mt.fmt_billions(5559.12), "$5,559.12B")
        self.assertEqual(mt.fmt_billions(234.867, signed=True), "+$234.87B")
        self.assertEqual(mt.fmt_billions(-16.11, signed=True), "-$16.11B")
        self.assertEqual(mt.fmt_billions(None), "-")
        self.assertEqual(mt.fmt_trillions(40.8068, 4), "$40.8068T")
        self.assertEqual(mt.fmt_pct(4.15), "4.15%")
        self.assertEqual(mt.fmt_pct(-1.414, 3, signed=True), "-1.414%")
        self.assertEqual(mt.fmt_bps(1), "+1 bps")
        self.assertEqual(mt.fmt_bps(-10), "-10 bps")
        self.assertEqual(mt.fmt_bps(8.7), "+8.7 bps")
        self.assertEqual(mt.fmt_fx_rate(0.924214), "0.9242")
        self.assertEqual(mt.fmt_fx_rate(1325.5), "1,325.50")
        self.assertEqual(mt.fmt_indicator({"value": None, "year": None}), "-")
        self.assertEqual(mt.fmt_indicator({"value": 2.16, "year": 2025}), "2.16% (2025)")


class TestFormatters(unittest.TestCase):
    def test_format_liquidity(self) -> None:
        out = mt.format_liquidity(
            {
                "asOfDate": "2026-12-11",
                "liquidityRegime": "EXPANSIONARY",
                "deltaBillions": 234.867,
                "deltaPct": 4.411,
                "delta5dBillions": 71.566,
                "latest": {
                    "somaTotalBillions": 6365.037,
                    "tgaClosingBillions": 805.541,
                    "onRrpBillions": 0.376,
                    "onRrpAwardRatePct": 4,
                    "onRrpCounterparties": 2,
                    "netLiquidityBillions": 5559.12,
                    "netLiquidityTrillions": 5.5591,
                },
                "componentChanges": {
                    "somaDeltaBillions": 8.779,
                    "tgaLiquidityImpactBillions": 226.222,
                    "onRrpLiquidityImpactBillions": -0.134,
                },
                "somaBreakdown": {
                    "notesBondsBillions": 3595.906,
                    "mbsBillions": 1862.286,
                    "billsBillions": 594.706,
                    "tipsBillions": 279.614,
                },
                "series": [
                    {
                        "date": "2026-12-11",
                        "somaBillions": 6365.037,
                        "tgaClosingBillions": 805.541,
                        "onRrpBillions": 0.376,
                        "netLiquidityBillions": 5559.12,
                    }
                ],
            }
        )
        self.assertIn("$5,559.12B", out)
        self.assertIn("EXPANSIONARY", out)
        self.assertIn("+$234.87B", out)
        self.assertIn("2026-12-11", out)

    def test_format_rates(self) -> None:
        out = mt.format_rates(
            {
                "asOfDate": "2026-12-10",
                "fomcTargetRange": {"fromPct": 4, "toPct": 4.25, "midpointPct": 4.125},
                "sofrMinusEffrBps": 1,
                "fundingStressLevel": "NORMAL",
                "spreads": {
                    "avgPeriodSofrMinusEffrBps": 1.8,
                    "sofrToUpperTargetBps": -10,
                    "sofrMinusObfrBps": 2,
                    "sofrMinusTgcrBps": 2,
                },
                "sofr": {
                    "effectiveDate": "2026-12-10",
                    "ratePct": 4.15,
                    "volumeBillions": 3303,
                    "percentile1": 3.95,
                    "percentile99": 4.23,
                    "dispersionBps": 28,
                },
                "effr": {
                    "effectiveDate": "2026-12-10",
                    "ratePct": 4.14,
                    "volumeBillions": 103,
                    "percentile1": 4.11,
                    "percentile99": 4.2,
                    "dispersionBps": 9,
                },
                "history": [
                    {
                        "effectiveDate": "2026-12-10",
                        "sofrPct": 4.15,
                        "sofrVolumeBillions": 3303,
                        "effrPct": 4.14,
                        "obfrPct": 4.13,
                        "sofrMinusEffrBps": 1,
                    }
                ],
            }
        )
        self.assertIn("4.15%", out)
        self.assertIn("$3,303B", out)
        self.assertIn("+1 bps", out)
        self.assertIn("NORMAL", out)

    def test_format_debt(self) -> None:
        out = mt.format_debt(
            {
                "asOfDate": "2026-12-10",
                "debt": {
                    "totalPublicDebtTrillions": 40.8068,
                    "totalPublicDebtBillions": 40806.77,
                    "debtHeldByPublicTrillions": 33.041,
                    "intragovernmentalTrillions": 7.7658,
                    "publicSharePct": 80.97,
                    "periodChangeBillions": -16.11,
                    "periodChangePct": -0.039,
                    "dailyRunRateBillions": -1.239,
                    "estimatedAnnualizedInterestBillions": 1480.06,
                },
                "averageInterestRates": {
                    "asOfDate": "2026-11-30",
                    "treasuryBillsPct": 4.101,
                    "treasuryNotesPct": 3.451,
                    "treasuryBondsPct": 3.495,
                    "tipsPct": 1.243,
                    "totalInterestBearingPct": 3.627,
                    "billsMinusNotesBps": 65,
                    "bySecurity": [
                        {
                            "securityType": "Marketable",
                            "securityDesc": "Treasury Bills",
                            "avgInterestRatePct": 4.101,
                            "priorMonthPct": 4.014,
                            "momChangeBps": 8.7,
                        }
                    ],
                },
            }
        )
        self.assertIn("$40.8068T", out)
        self.assertIn("Treasury Bills", out)
        self.assertIn("4.101%", out)
        self.assertIn("$1,480.06B", out)

    def test_format_fx(self) -> None:
        out = mt.format_fx(
            {
                "base": "USD",
                "symbols": ["EUR", "KRW", "JPY"],
                "asOfDate": "2026-12-11",
                "observationsAvailable": 7,
                "summaryTable": [
                    {
                        "symbol": "KRW",
                        "pair": "USD/KRW",
                        "currentRate": 1325.5,
                        "periodChangePct": 0.302,
                        "periodLow": 1312.32,
                        "periodHigh": 1325.5,
                        "annualizedVolatilityPct": 5.89,
                    }
                ],
            }
        )
        self.assertIn("USD/KRW", out)
        self.assertIn("1,325.50", out)
        self.assertIn("+0.302%", out)
        self.assertIn("5.89%", out)

    def test_format_country_handles_null_indicators(self) -> None:
        out = mt.format_country(
            {
                "countriesRequested": ["USA", "FRA"],
                "countriesCount": 2,
                "profiles": [
                    {
                        "iso3": "USA",
                        "countryName": "United States",
                        "gdpBillionsUsd": {"value": 30769.7, "year": 2025},
                        "gdpGrowthPct": {"value": 2.16, "year": 2025},
                        "cpiInflationPct": {"value": 2.95, "year": 2024},
                        "unemploymentPct": {"value": 4.2, "year": 2025},
                        "centralGovDebtPctGdp": {"value": 115.79, "year": 2024},
                        "currentAccountPctGdp": {"value": -3.83, "year": 2025},
                    },
                    {
                        "iso3": "FRA",
                        "countryName": "France",
                        "gdpBillionsUsd": {"value": 3366.32, "year": 2025},
                        "gdpGrowthPct": {"value": 0.84, "year": 2025},
                        "cpiInflationPct": {"value": 0.94, "year": 2025},
                        "unemploymentPct": {"value": 7.54, "year": 2025},
                        "centralGovDebtPctGdp": {"value": None, "year": None},
                        "currentAccountPctGdp": {"value": -0.33, "year": 2025},
                    },
                ],
            }
        )
        self.assertIn("USA (United States)", out)
        self.assertIn("$30,769.7B (2025)", out)
        self.assertIn("FRA (France)", out)
        self.assertNotIn("None", out)

    def test_format_dashboard(self) -> None:
        out = mt.format_dashboard(
            {
                "asOfDate": "2026-12-11",
                "baseCurrency": "USD",
                "focusCountry": "USA",
                "macroRegime": "LIQUIDITY_TAILWIND",
                "riskBias": "RISK_ON",
                "regimeScore": 5,
                "regimeSignals": ["US Net Liquidity is EXPANSIONARY (+2)"],
                "liquidity": {
                    "netLiquidityBillions": 5559.12,
                    "somaTotalBillions": 6365.037,
                    "tgaClosingBillions": 805.541,
                    "onRrpBillions": 0.376,
                    "delta30dBillions": 243.869,
                    "delta5dBillions": 71.566,
                    "liquidityRegime": "EXPANSIONARY",
                },
                "policyRates": {
                    "fomcTargetRangePct": "4-4.25",
                    "sofrPct": 4.15,
                    "sofrVolumeBillions": 3303,
                    "effrPct": 4.14,
                    "sofrMinusEffrBps": 1,
                    "fundingStressLevel": "NORMAL",
                },
                "treasuryDebt": {
                    "totalPublicDebtTrillions": 40.8068,
                    "period30dChangeBillions": 255.72,
                    "treasuryBillsAvgRatePct": 4.101,
                    "treasuryNotesAvgRatePct": 3.451,
                    "estimatedAnnualizedInterestBillions": 1480.06,
                },
                "fxRates": {
                    "asOfDate": "2026-12-11",
                    "pairs": {
                        "USD/KRW": {"rate": 1325.5, "change14dPct": -1.414, "annualizedVolPct": 5.5}
                    },
                },
                "countryMacro": {
                    "iso3": "USA",
                    "countryName": "United States",
                    "gdpBillionsUsd": {"value": 30769.7, "year": 2025},
                    "gdpGrowthPct": {"value": 2.16, "year": 2025},
                    "cpiInflationPct": {"value": 2.95, "year": 2024},
                    "unemploymentPct": {"value": 4.2, "year": 2025},
                    "centralGovDebtPctGdp": {"value": 115.79, "year": 2024},
                },
            }
        )
        self.assertIn("LIQUIDITY_TAILWIND", out)
        self.assertIn("$5,559.12B", out)
        self.assertIn("4.15%", out)
        self.assertIn("$40.8068T", out)
        self.assertIn("1,325.50", out)


class TestAlertsWebhooksAndCli(unittest.TestCase):
    def test_extract_alert_triggers_draining_elevated_stressed_and_quiet(self) -> None:
        self.assertEqual(
            mt.extract_alert_triggers("liquidity", {"liquidityRegime": "DRAINING"}),
            ["DRAINING"],
        )
        self.assertEqual(
            mt.extract_alert_triggers("rates", {"fundingStressLevel": "ELEVATED"}),
            ["ELEVATED"],
        )
        self.assertEqual(
            mt.extract_alert_triggers("rates", {"fundingStressLevel": "STRESSED"}),
            ["STRESSED"],
        )
        self.assertEqual(
            mt.extract_alert_triggers(
                "dashboard",
                {
                    "macroRegime": "TIGHTENING_HEADWIND",
                    "liquidity": {"liquidityRegime": "DRAINING"},
                    "policyRates": {"fundingStressLevel": "STRESSED"},
                },
            ),
            ["DRAINING", "STRESSED", "TIGHTENING_HEADWIND"],
        )
        self.assertEqual(
            mt.extract_alert_triggers(
                "dashboard",
                {
                    "macroRegime": "LIQUIDITY_TAILWIND",
                    "liquidity": {"liquidityRegime": "EXPANSIONARY"},
                    "policyRates": {"fundingStressLevel": "NORMAL"},
                },
            ),
            [],
        )

    def test_webhook_payload_adapts_discord_vs_slack(self) -> None:
        discord_body = mt.build_webhook_payload(
            "https://discord.com/api/webhooks/123/abc",
            "liquidity",
            ["DRAINING"],
            "Net Liquidity dropping",
            {"asOfDate": "2026-12-11"},
        )
        self.assertIn("content", discord_body)
        self.assertNotIn("text", discord_body)
        self.assertIn("[Webin Fed Macro Alert: DRAINING]", discord_body["content"])

        slack_body = mt.build_webhook_payload(
            "https://hooks.slack.com/services/T/B/X",
            "rates",
            ["ELEVATED"],
            "SOFR-EFFR widened",
            {"asOfDate": "2026-12-10"},
        )
        self.assertIn("text", slack_body)
        self.assertIn("[Webin Fed Macro Alert: ELEVATED]", slack_body["text"])

    def test_webhook_fires_on_draining_and_skips_expansionary(self) -> None:
        draining_resp = {
            "preview": True,
            "data": {
                "ok": True,
                "asOfDate": "2026-12-11",
                "liquidityRegime": "DRAINING",
                "latest": {"netLiquidityBillions": 5200.0},
            },
        }
        calm_resp = {
            "preview": True,
            "data": {
                "ok": True,
                "asOfDate": "2026-12-10",
                "fundingStressLevel": "NORMAL",
                "sofrMinusEffrBps": 1,
            },
        }

        with patch.object(mt.MacroLiquidityClient, "get", return_value=(draining_resp["data"], draining_resp)):
            with patch.object(mt, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = mt.main(["liquidity", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn("DRAINING", err_buf.getvalue())

        with patch.object(mt.MacroLiquidityClient, "get", return_value=(calm_resp["data"], calm_resp)):
            with patch.object(mt, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    rc = mt.main(["rates", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_not_called()

    def test_webhook_fires_on_stressed_funding_spread(self) -> None:
        stressed_resp = {
            "preview": True,
            "data": {
                "ok": True,
                "asOfDate": "2026-12-10",
                "fundingStressLevel": "STRESSED",
                "sofrMinusEffrBps": 18,
            },
        }
        with patch.object(mt.MacroLiquidityClient, "get", return_value=(stressed_resp["data"], stressed_resp)):
            with patch.object(mt, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = mt.main(["rates", "--webhook", "https://discord.com/api/webhooks/1/2"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn("STRESSED", err_buf.getvalue())

    def test_cli_dispatch_fx_country_and_json_mode(self) -> None:
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"ok": True, "summaryTable": [], "profiles": []}, {"preview": True, "ok": True}

        with patch.object(mt.MacroLiquidityClient, "get", fake_get):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = mt.main(["fx", "--base", "eur", "--symbols", "usd,krw,jpy", "--json"])
            self.assertEqual(rc, 0)
            self.assertEqual(captured["endpoint"], "fx-rates")
            self.assertEqual(captured["params"]["base"], "EUR")
            self.assertEqual(captured["params"]["symbols"], "USD,KRW,JPY")
            parsed = json.loads(buf.getvalue())
            self.assertTrue(parsed["ok"])

        with patch.object(mt.MacroLiquidityClient, "get", fake_get):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = mt.main(["country", "--countries", "usa,kor,jpn,deu"])
            self.assertEqual(rc, 0)
            self.assertEqual(captured["endpoint"], "country-macro")
            self.assertEqual(captured["params"]["countries"], "USA,KOR,JPN,DEU")

    def test_cli_dispatch_debt_and_dashboard_flags(self) -> None:
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            captured["preview"] = self_client.force_preview
            return {"ok": True}, {"preview": True}

        with patch.object(mt.MacroLiquidityClient, "get", fake_get):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = mt.main(["--preview", "debt", "--days", "60"])
            self.assertEqual(rc, 0)
            self.assertEqual(captured["endpoint"], "treasury-debt")
            self.assertEqual(captured["params"]["days"], 60)
            self.assertTrue(captured["preview"])

        with patch.object(mt.MacroLiquidityClient, "get", fake_get):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = mt.main(["dashboard", "--base", "jpy", "--country", "kor"])
            self.assertEqual(rc, 0)
            self.assertEqual(captured["endpoint"], "macro-dashboard")
            self.assertEqual(captured["params"], {"base": "JPY", "country": "KOR"})

    def test_cli_returns_nonzero_on_runtime_error(self) -> None:
        with patch.object(mt.MacroLiquidityClient, "get", side_effect=RuntimeError("HTTP 502 upstream")):
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc = mt.main(["liquidity"])
        self.assertEqual(rc, 1)
        self.assertIn("HTTP 502 upstream", err_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
