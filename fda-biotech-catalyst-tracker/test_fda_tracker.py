#!/usr/bin/env python3
"""Unit tests for fda_tracker.py (Python stdlib unittest, zero external deps)."""
from __future__ import annotations

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fda_tracker as ft  # noqa: E402


class TestClientRouting(unittest.TestCase):
    def test_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = ft.FdaClinicalClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("catalyst-calendar", {"monthsAhead": 6, "phase": "PHASE3"})
            self.assertIn("/v1/preview/fda/catalyst-calendar?", url)
            self.assertIn("monthsAhead=6", url)
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)

    def test_webin_api_key_routes_to_paid_direct_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_TEST_KEY"}, clear=True):
            client = ft.FdaClinicalClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request("drug-label", {"drug": "Ozempic"})
            self.assertEqual(
                url,
                f"{ft.DIRECT_BASE_URL}/v1/fda/drug-label?drug=Ozempic",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_TEST_KEY")

    def test_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_TEST_KEY"}, clear=True):
            client = ft.FdaClinicalClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("adverse-events", {"drug": "semaglutide", "seriousOnly": True})
            self.assertIn("/v1/preview/fda/adverse-events?", url)
            self.assertIn("seriousOnly=true", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_test_123"}, clear=True):
            client = ft.FdaClinicalClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("drug-recalls", {"classification": "Class I", "status": "Ongoing"})
            self.assertTrue(url.startswith(f"https://{ft.DEFAULT_RAPIDAPI_HOST}/v1/fda/drug-recalls?"))
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_test_123")
            self.assertEqual(headers["X-RapidAPI-Host"], ft.DEFAULT_RAPIDAPI_HOST)


class TestFormatters(unittest.TestCase):
    def test_format_catalysts(self) -> None:
        out = ft.format_catalysts(
            {
                "window": {"startDate": "2026-12-14", "endDate": "2027-06-14", "monthsAhead": 6},
                "totalMatchingCatalysts": 487,
                "catalystsCount": 1,
                "urgencySummary": {"imminent30d": 1, "nearTerm90d": 0, "midTerm": 0},
                "catalysts": [
                    {
                        "nctId": "NCT06430866",
                        "sponsor": "Amgen",
                        "phase": "PHASE3",
                        "drugInterventions": ["ABP 234", "Pembrolizumab"],
                        "condition": "NSCLC",
                        "enrollment": 163,
                        "primaryCompletionDate": "2026-12-14",
                        "daysRemaining": 0,
                        "catalystUrgency": "IMMINENT_30D",
                    }
                ],
            }
        )
        self.assertIn("487", out)
        self.assertIn("NCT06430866", out)
        self.assertIn("IMMINENT_30D", out)
        self.assertIn("Amgen", out)

    def test_format_trials(self) -> None:
        out = ft.format_trials(
            {
                "filters": {"condition": "obesity", "sponsor": "Eli Lilly", "phases": ["PHASE3"]},
                "totalMatches": 14,
                "trialsCount": 1,
                "trials": [
                    {
                        "nctId": "NCT07369011",
                        "sponsor": "Eli Lilly and Company",
                        "phases": ["PHASE3"],
                        "status": "RECRUITING",
                        "enrollment": 800,
                        "primaryCompletionDate": "2028-03",
                        "daysUntilPrimaryCompletion": 473,
                        "interventions": [{"name": "Eloralintide", "type": "DRUG"}],
                        "title": "Eloralintide Obesity Study",
                    }
                ],
            }
        )
        self.assertIn("NCT07369011", out)
        self.assertIn("473d", out)
        self.assertIn("Eloralintide", out)

    def test_format_approvals(self) -> None:
        out = ft.format_approvals(
            {
                "lastUpdated": "2026-12-11",
                "filters": {"drug": "ozempic", "sponsor": None},
                "totalMatches": 2,
                "approvalsCount": 1,
                "approvals": [
                    {
                        "applicationNumber": "NDA213051",
                        "applicationType": "NDA",
                        "brandNames": ["OZEMPIC", "RYBELSUS"],
                        "activeIngredients": ["SEMAGLUTIDE"],
                        "sponsorName": "NOVO",
                        "originalApprovalDate": "2019-09-20",
                        "latestSubmissionType": "SUPPL",
                        "latestSubmissionStatus": "AP",
                        "latestSubmissionDate": "2026-12-02",
                        "pharmClass": ["GLP-1 Receptor Agonist [EPC]"],
                    }
                ],
            }
        )
        self.assertIn("NDA213051", out)
        self.assertIn("OZEMPIC", out)
        self.assertIn("2026-12-02", out)

    def test_format_adverse(self) -> None:
        out = ft.format_adverse(
            {
                "drug": "semaglutide",
                "seriousOnly": True,
                "totalReports": 86031,
                "seriousReports": 45165,
                "nonSeriousReports": 40866,
                "seriousRatePct": 52.5,
                "riskSignalTier": "MODERATE_SERIOUS_RATIO",
                "topReactions": [{"reaction": "NAUSEA", "count": 5919, "sharePct": 13.11}],
                "patientOutcomes": [{"outcome": "Recovered / Resolved", "count": 14945, "sharePct": 24.1}],
            }
        )
        self.assertIn("86,031", out)
        self.assertIn("52.50%", out)
        self.assertIn("NAUSEA", out)

    def test_format_recalls(self) -> None:
        out = ft.format_recalls(
            {
                "lastUpdated": "2026-12-02",
                "totalMatches": 240,
                "recallsCount": 1,
                "severityBreakdown": {"classI": 240, "classII": 2516, "classIII": 178},
                "recalls": [
                    {
                        "reportDate": "2026-11-25",
                        "recallNumber": "D-0200-2027",
                        "classification": "Class I",
                        "status": "Ongoing",
                        "recallingFirm": "Eugia US LLC",
                        "brandNames": ["VANCOMYCIN HYDROCHLORIDE"],
                        "reasonForRecall": "Presence of Particulate Matter",
                    }
                ],
            }
        )
        self.assertIn("D-0200-2027", out)
        self.assertIn("Eugia US LLC", out)

    def test_format_label_with_boxed_warning(self) -> None:
        out = ft.format_label(
            {
                "brandName": "OZEMPIC",
                "genericName": "ORAL SEMAGLUTIDE",
                "applicationNumber": "NDA213051",
                "manufacturer": "Novo Nordisk",
                "effectiveTime": "2026-01-30",
                "route": ["ORAL"],
                "pharmClass": ["GLP-1 Receptor Agonist [EPC]"],
                "hasBoxedWarning": True,
                "boxedWarning": "WARNING: RISK OF THYROID C-CELL TUMORS",
                "indicationsAndUsage": "Type 2 diabetes mellitus.",
                "dailyMedUrl": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=test",
            }
        )
        self.assertIn("YES [BLACK BOX WARNING]", out)
        self.assertIn("THYROID C-CELL TUMORS", out)


class TestCliDispatch(unittest.TestCase):
    def test_json_mode_and_parser_commands(self) -> None:
        sample = {"preview": True, "data": {"ok": True, "brandName": "OZEMPIC", "hasBoxedWarning": True}}
        buf = io.StringIO()
        with patch.object(ft.FdaClinicalClient, "get", return_value=(sample["data"], sample)):
            with redirect_stdout(buf):
                rc = ft.main(["--json", "label", "Ozempic"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertTrue(parsed["data"]["hasBoxedWarning"])


if __name__ == "__main__":
    unittest.main()
