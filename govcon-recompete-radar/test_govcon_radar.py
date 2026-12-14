#!/usr/bin/env python3
"""Unit tests for govcon_radar.py (Python stdlib unittest, zero external deps)."""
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
import govcon_radar as gr  # noqa: E402


class TestClientRouting(unittest.TestCase):
    def test_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = gr.GovConRadarClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request(
                "expiring-contracts", {"naics": "541511", "agency": "Department of Defense"}
            )
            self.assertIn("/v1/preview/govcon/expiring-contracts?", url)
            self.assertIn("naics=541511", url)
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)

    def test_webin_api_key_routes_to_paid_direct_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_TEST_KEY"}, clear=True):
            client = gr.GovConRadarClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request("contractor-profile", {"name": "Palantir"})
            self.assertEqual(
                url,
                f"{gr.DIRECT_BASE_URL}/v1/govcon/contractor-profile?name=Palantir",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_TEST_KEY")

    def test_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_TEST_KEY"}, clear=True):
            client = gr.GovConRadarClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("awards-search", {"recipient": "SpaceX"})
            self.assertIn("/v1/preview/govcon/awards-search?", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_test_999"}, clear=True):
            client = gr.GovConRadarClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("federal-regulations", {"query": "artificial intelligence"})
            self.assertTrue(
                url.startswith(f"https://{gr.DEFAULT_RAPIDAPI_HOST}/v1/govcon/federal-regulations?")
            )
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_test_999")
            self.assertEqual(headers["X-RapidAPI-Host"], gr.DEFAULT_RAPIDAPI_HOST)

    def test_usd_and_pct_formatting(self) -> None:
        self.assertEqual(gr.fmt_usd(14_142_952_299_307.62), "$14.14T")
        self.assertEqual(gr.fmt_usd(1_972_844_947.76), "$1.97B")
        self.assertEqual(gr.fmt_usd(145_033_091.20), "$145.03M")
        self.assertEqual(gr.fmt_usd(850_000), "$850.0K")
        self.assertEqual(gr.fmt_usd(-2_500_000), "-$2.50M")
        self.assertEqual(gr.fmt_usd(None), "-")
        self.assertEqual(gr.fmt_pct(67.72), "67.72%")
        self.assertEqual(gr.fmt_pct(None), "-")


class TestFormatters(unittest.TestCase):
    def test_format_awards(self) -> None:
        out = gr.format_awards(
            {
                "window": {"startDate": "2025-12-14", "endDate": "2026-12-14"},
                "filters": {"recipient": "Palantir", "agency": "Department of Defense", "naicsCodes": ["541511"]},
                "awardsCount": 1,
                "totalReturnedValueUsd": 742_957_252.86,
                "sizeTierBreakdown": {"mega100m": 1, "large10m": 0, "mid1m": 0, "small": 0},
                "awards": [
                    {
                        "awardId": "W9128Z26FA001",
                        "recipientName": "PALANTIR USG INC",
                        "awardingSubAgency": "Department of the Army",
                        "obligatedUsd": 742_957_252.86,
                        "sizeTier": "MEGA_100M",
                        "endDate": "2029-05-31",
                        "daysRemaining": 899,
                        "naicsCode": "541511",
                        "description": "CDAO MSS TASK ORDER",
                    }
                ],
            }
        )
        self.assertIn("W9128Z26FA001", out)
        self.assertIn("PALANTIR USG INC", out)
        self.assertIn("$742.96M", out)
        self.assertIn("MEGA_100M", out)

    def test_format_expiring(self) -> None:
        out = gr.format_expiring(
            {
                "window": {"startDate": "2026-12-14", "endDate": "2027-06-14", "monthsAhead": 6},
                "filters": {"agency": "Department of Defense", "naicsCodes": ["541511"]},
                "scannedActiveAwardsCount": 200,
                "totalMatchingExpiringFound": 30,
                "totalExpiringValueUsd": 214_237_426.27,
                "urgencySummary": {"imminent30d": 3, "nearTerm90d": 0, "pipeline180d": 0, "extendedPipeline": 0},
                "contracts": [
                    {
                        "awardId": "W519TC26F0012",
                        "recipientName": "PALANTIR USG INC",
                        "awardingSubAgency": "Department of the Army",
                        "obligatedUsd": 145_033_091.2,
                        "sizeTier": "MEGA_100M",
                        "endDate": "2026-12-15",
                        "daysUntilExpiration": 1,
                        "recompeteUrgency": "IMMINENT_30D",
                        "naicsCode": "541511",
                        "description": "ARMY VANTAGE DATA ANALYTICS PLATFORM.",
                    }
                ],
            }
        )
        self.assertIn("IMMINENT_30D", out)
        self.assertIn("W519TC26F0012", out)
        self.assertIn("$145.03M", out)
        self.assertIn("MEGA_100M", out)

    def test_format_contractor(self) -> None:
        out = gr.format_contractor(
            {
                "query": "Palantir",
                "window": {"startDate": "2025-12-14", "endDate": "2026-12-14"},
                "totalRecentObligationsUsd": 1_972_844_947.76,
                "contractAwardCount": 107,
                "matchedEntitiesCount": 5,
                "topAwardingAgencies": [
                    {"agencyName": "Department of Defense", "agencyCode": "DOD", "sharePct": 67.72}
                ],
                "primaryNaicsCodes": [
                    {"naicsCode": "541511", "sharePct": 59.21}
                ],
                "largestContracts": [
                    {
                        "awardId": "W9128Z26FA001",
                        "recipientName": "PALANTIR USG INC",
                        "awardingSubAgency": "Department of the Army",
                        "obligatedUsd": 742_957_252.86,
                        "sizeTier": "MEGA_100M",
                        "endDate": "2029-05-31",
                        "naicsCode": "541511",
                        "description": "CDAO MSS TASK ORDER",
                    }
                ],
            }
        )
        self.assertIn("$1.97B", out)
        self.assertIn("DOD (67.72%)", out)
        self.assertIn("541511 (59.21%)", out)
        self.assertIn("W9128Z26FA001", out)

    def test_format_top(self) -> None:
        out = gr.format_top(
            {
                "window": {"startDate": "2025-12-14", "endDate": "2026-12-14"},
                "filters": {"agency": "Department of Defense", "naicsCodes": ["541511"]},
                "totalCategoryObligatedUsd": 4_608_842_845.3,
                "topContractorsObligatedUsd": 1_794_719_398.39,
                "topContractorsSharePct": 38.94,
                "contractors": [
                    {
                        "rank": 1,
                        "recipientName": "PALANTIR USG INC",
                        "recipientUei": "HNN4F9JZWDY8",
                        "obligatedUsd": 1_163_898_646.85,
                        "marketSharePct": 25.25,
                        "sizeTier": "MEGA_100M",
                    }
                ],
            }
        )
        self.assertIn("#1", out)
        self.assertIn("PALANTIR USG INC", out)
        self.assertIn("$1.16B", out)
        self.assertIn("25.25%", out)

    def test_format_agencies(self) -> None:
        out = gr.format_agencies(
            {
                "activeFiscalYear": "2026",
                "activeFiscalQuarter": "4",
                "filters": {"query": "Defense"},
                "matchingAgenciesCount": 2,
                "totalAgenciesInRegistry": 111,
                "totalFederalBudgetAuthorityUsd": 14_142_952_299_307.62,
                "returnedSummary": {"budgetAuthorityUsd": 2_243_492_702_899.27},
                "agencies": [
                    {
                        "abbreviation": "DOD",
                        "agencyName": "Department of Defense",
                        "budgetAuthorityUsd": 2_243_442_090_821.89,
                        "obligatedUsd": 1_721_742_306_829.84,
                        "outlayUsd": 1_486_179_044_490.89,
                        "obligationRatePct": 76.75,
                        "outlayRatePct": 66.25,
                        "budgetSharePct": 15.86,
                    }
                ],
            }
        )
        self.assertIn("FY2026 Q4", out)
        self.assertIn("DOD", out)
        self.assertIn("$2.24T", out)
        self.assertIn("76.75%", out)

    def test_format_regulations(self) -> None:
        out = gr.format_regulations(
            {
                "filters": {"query": "artificial intelligence", "types": ["RULE", "PRORULE"], "agency": None},
                "totalMatches": 677,
                "documentsCount": 1,
                "openForCommentCount": 1,
                "documents": [
                    {
                        "documentNumber": "2026-25395",
                        "type": "Proposed Rule",
                        "publicationDate": "2026-12-14",
                        "commentStatus": "OPEN",
                        "commentDaysRemaining": 60,
                        "agencies": [{"name": "Securities and Exchange Commission"}],
                        "title": "Off-Channel Communications Safe Harbor",
                    }
                ],
            }
        )
        self.assertIn("2026-25395", out)
        self.assertIn("OPEN (60d)", out)
        self.assertIn("Securities and Exchange", out)


class TestCliAndWebhooks(unittest.TestCase):
    def test_extract_alert_triggers_imminent_and_mega(self) -> None:
        expiring_payload = {
            "urgencySummary": {"imminent30d": 1},
            "contracts": [
                {"recompeteUrgency": "IMMINENT_30D", "sizeTier": "MEGA_100M"}
            ],
        }
        self.assertEqual(
            gr.extract_alert_triggers("expiring", expiring_payload),
            ["IMMINENT_30D", "MEGA_100M"],
        )
        small_payload = {
            "urgencySummary": {"imminent30d": 0, "pipeline180d": 2},
            "contracts": [
                {"recompeteUrgency": "PIPELINE_180D", "sizeTier": "MID_1M"}
            ],
        }
        self.assertEqual(gr.extract_alert_triggers("expiring", small_payload), [])

    def test_json_mode_after_subcommand(self) -> None:
        sample = {"preview": True, "data": {"ok": True, "query": "Palantir", "totalRecentObligationsUsd": 1972844947.76}}
        buf = io.StringIO()
        with patch.object(gr.GovConRadarClient, "get", return_value=(sample["data"], sample)):
            with redirect_stdout(buf):
                rc = gr.main(["contractor", "Palantir", "--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["data"]["query"], "Palantir")

    def test_webhook_fires_on_imminent_30d_and_mega_100m_and_skips_quiet(self) -> None:
        hot_sample = {
            "preview": True,
            "data": {
                "ok": True,
                "filters": {"naicsCodes": ["541511"]},
                "urgencySummary": {"imminent30d": 2},
                "contracts": [
                    {
                        "awardId": "W519TC26F0012",
                        "recipientName": "PALANTIR USG INC",
                        "obligatedUsd": 145_033_091.2,
                        "sizeTier": "MEGA_100M",
                        "recompeteUrgency": "IMMINENT_30D",
                    }
                ],
            },
        }
        quiet_sample = {
            "preview": True,
            "data": {
                "ok": True,
                "filters": {"naicsCodes": ["541511"]},
                "urgencySummary": {"imminent30d": 0, "pipeline180d": 1},
                "contracts": [
                    {
                        "awardId": "TEST0001",
                        "recipientName": "SMALL CO",
                        "obligatedUsd": 1_500_000,
                        "sizeTier": "MID_1M",
                        "recompeteUrgency": "PIPELINE_180D",
                    }
                ],
            },
        }

        with patch.object(gr.GovConRadarClient, "get", return_value=(hot_sample["data"], hot_sample)):
            with patch.object(gr, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = gr.main(["expiring", "541511", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn("IMMINENT_30D+MEGA_100M", err_buf.getvalue())

        with patch.object(gr.GovConRadarClient, "get", return_value=(quiet_sample["data"], quiet_sample)):
            with patch.object(gr, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    rc = gr.main(["expiring", "541511", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_not_called()

    def test_webhook_payload_adapts_discord_vs_slack(self) -> None:
        discord_body = gr.build_webhook_payload(
            "https://discord.com/api/webhooks/123/abc",
            "expiring",
            ["IMMINENT_30D", "MEGA_100M"],
            "rendered table",
            {"filters": {"naicsCodes": ["541511"]}},
        )
        self.assertIn("content", discord_body)
        self.assertNotIn("text", discord_body)
        self.assertIn("IMMINENT_30D+MEGA_100M", discord_body["content"])

        slack_body = gr.build_webhook_payload(
            "https://hooks.slack.com/services/T/B/X",
            "awards",
            ["MEGA_100M"],
            "rendered table",
            {"filters": {"recipient": "Palantir"}},
        )
        self.assertIn("text", slack_body)
        self.assertIn("[Webin GovCon Radar Alert: MEGA_100M]", slack_body["text"])

    def test_regulations_open_for_comment_flag_dispatch(self) -> None:
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"filters": {"query": "semiconductor"}, "documents": []}, {}

        with patch.object(gr.GovConRadarClient, "get", fake_get):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = gr.main(["regulations", "semiconductor", "--agency", "DoD", "--open-for-comment"])
        self.assertEqual(rc, 0)
        self.assertEqual(captured["endpoint"], "federal-regulations")
        self.assertEqual(captured["params"]["openForComment"], True)
        self.assertEqual(captured["params"]["agency"], "DoD")


if __name__ == "__main__":
    unittest.main()
