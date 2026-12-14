#!/usr/bin/env python3
"""Unit tests for kyb_screener.py (Python stdlib unittest, zero external deps)."""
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
import kyb_screener as ks  # noqa: E402


class TestClientRouting(unittest.TestCase):
    def test_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = ks.KybSanctionsClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("lei-lookup", {"query": "Apple Inc", "country": "US"})
            self.assertIn("/v1/preview/kyb/lei-lookup?", url)
            self.assertIn("query=Apple+Inc", url)
            self.assertIn("country=US", url)
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)

    def test_webin_api_key_routes_to_paid_direct_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_TEST_KEY"}, clear=True):
            client = ks.KybSanctionsClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request("sanctions-screen", {"name": "Lazarus Group"})
            self.assertEqual(
                url,
                f"{ks.DIRECT_BASE_URL}/v1/kyb/sanctions-screen?name=Lazarus+Group",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_TEST_KEY")

    def test_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_TEST_KEY"}, clear=True):
            client = ks.KybSanctionsClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request(
                "wallet-sanctions",
                {"address": "0x098B716B8Aaf21512996dC57EB0615e2383E2f96"},
            )
            self.assertIn("/v1/preview/kyb/wallet-sanctions?", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_test_999"}, clear=True):
            client = ks.KybSanctionsClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("batch-screen", {"names": "Apple Inc,Lazarus Group"})
            self.assertTrue(url.startswith(f"https://{ks.DEFAULT_RAPIDAPI_HOST}/v1/kyb/batch-screen?"))
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_test_999")
            self.assertEqual(headers["X-RapidAPI-Host"], ks.DEFAULT_RAPIDAPI_HOST)

    def test_is_lei_code_detection(self) -> None:
        self.assertTrue(ks.is_lei_code("HWUPKR0MPOU8FGXBT394"))
        self.assertTrue(ks.is_lei_code("hwupkr0mpou8fgxbt394"))
        self.assertFalse(ks.is_lei_code("Apple Inc"))
        self.assertFalse(ks.is_lei_code("SHORT123"))


class TestFormatters(unittest.TestCase):
    def test_format_lei(self) -> None:
        out = ks.format_lei(
            {
                "lookupMode": "legal_name",
                "query": "Apple Inc",
                "country": "US",
                "totalMatches": 20,
                "entitiesCount": 1,
                "gleifGoldenCopyDate": "2026-12-14T00:00:00Z",
                "entities": [
                    {
                        "lei": "HWUPKR0MPOU8FGXBT394",
                        "legalName": "Apple Inc.",
                        "entityStatus": "ACTIVE",
                        "registrationStatus": "ISSUED",
                        "jurisdiction": "US-CA",
                        "bics": ["APLEUS66XXX"],
                        "headquartersAddress": {"city": "Cupertino", "country": "US"},
                        "nextRenewalDate": "2027-03-08T17:27:20Z",
                    }
                ],
            }
        )
        self.assertIn("HWUPKR0MPOU8FGXBT394", out)
        self.assertIn("Apple Inc.", out)
        self.assertIn("APLEUS66XXX", out)
        self.assertIn("Cupertino, US", out)

    def test_format_tree(self) -> None:
        out = ks.format_tree(
            {
                "lei": "HWUPKR0MPOU8FGXBT394",
                "corporateRole": "ULTIMATE_PARENT_HOLDING",
                "subject": {
                    "lei": "HWUPKR0MPOU8FGXBT394",
                    "legalName": "Apple Inc.",
                    "entityStatus": "ACTIVE",
                    "registrationStatus": "ISSUED",
                    "jurisdiction": "US-CA",
                },
                "directParent": None,
                "ultimateParent": None,
                "totalDirectSubsidiaries": 8,
                "directSubsidiariesCount": 1,
                "directSubsidiaries": [
                    {
                        "lei": "549300YX4S1LLSMK2627",
                        "legalName": "APPLE ENERGY LLC",
                        "entityStatus": "ACTIVE",
                        "jurisdiction": "US-DE",
                        "headquartersAddress": {"city": "Cupertino", "country": "US"},
                    }
                ],
            }
        )
        self.assertIn("ULTIMATE_PARENT_HOLDING", out)
        self.assertIn("APPLE ENERGY LLC", out)
        self.assertIn("549300YX4S1LLSMK2627", out)

    def test_format_sanctions_block(self) -> None:
        out = ks.format_sanctions(
            {
                "query": "Lazarus Group",
                "verdict": "BLOCK",
                "topMatchScore": 100,
                "totalMatches": 2,
                "ofacIndexMeta": {
                    "treasuryPublishDate": "2026-12-09",
                    "totalUniqueEntries": 20028,
                    "totalSanctionedWallets": 1063,
                },
                "matches": [
                    {
                        "ofacId": "27307",
                        "name": "LAZARUS GROUP",
                        "entityType": "entity",
                        "list": "SDN",
                        "programs": ["DPRK3"],
                        "matchScore": 100,
                        "matchType": "EXACT",
                        "sanctionedWalletCount": 8,
                    }
                ],
            }
        )
        self.assertIn("[BLOCK]", out)
        self.assertIn("LAZARUS GROUP", out)
        self.assertIn("DPRK3", out)
        self.assertIn("20,028", out)

    def test_format_wallet_sanctioned(self) -> None:
        out = ks.format_wallet(
            {
                "address": "0x098B716B8Aaf21512996dC57EB0615e2383E2f96",
                "sanctioned": True,
                "verdict": "BLOCK",
                "riskScore": 100,
                "currencyTag": "ETH",
                "chainHint": "EVM (ETH/ERC-20/BSC/Polygon)",
                "entity": {
                    "ofacId": "27307",
                    "name": "LAZARUS GROUP",
                    "entityType": "entity",
                    "programs": ["DPRK3"],
                    "list": "SDN",
                },
                "ofacWalletIndex": {
                    "treasuryPublishDate": "2026-12-09",
                    "totalSanctionedWalletsIndexed": 1063,
                },
            }
        )
        self.assertIn("[BLOCK]", out)
        self.assertIn("LAZARUS GROUP", out)
        self.assertIn("1,063", out)

    def test_format_screen_clear_with_receipt(self) -> None:
        out = ks.format_screen(
            {
                "verdict": "CLEAR",
                "riskScore": 0,
                "subject": {
                    "queryName": "Apple Inc",
                    "resolvedLegalName": "Apple Inc.",
                    "lei": "HWUPKR0MPOU8FGXBT394",
                    "country": "US",
                    "domain": "apple.com",
                },
                "leiVerification": {"verified": True, "entity": {"entityStatus": "ACTIVE"}},
                "sanctionsScreening": {"verdict": "CLEAR", "topMatchScore": 0, "totalMatches": 0},
                "domainVerification": {
                    "domain": "apple.com",
                    "resolvable": True,
                    "hasA": True,
                    "hasMx": True,
                    "hasSpf": True,
                    "hasDmarc": True,
                    "emailReadiness": "HIGH",
                },
                "findings": [
                    {"severity": "INFO", "code": "OFAC_SANCTIONS_CLEAR", "message": "No OFAC matches found."}
                ],
                "auditReceipt": {
                    "auditReceiptHash": "1c1dc192ad42c278959b9f9d2a6a51ab87439a4d464722cb9544fb1e54df1ebb",
                    "screenedAt": "2026-12-14T07:28:00.220Z",
                    "treasuryPublishDate": "2026-12-09",
                },
            }
        )
        self.assertIn("[CLEAR]", out)
        self.assertIn("HWUPKR0MPOU8FGXBT394", out)
        self.assertIn("emailReadiness=HIGH", out)
        self.assertIn("1c1dc192ad42c278959b9f9d2a6a51ab", out)

    def test_format_batch(self) -> None:
        out = ks.format_batch(
            {
                "totalScreened": 2,
                "summary": {"overallVerdict": "BLOCK", "blockCount": 1, "reviewCount": 0, "clearCount": 1},
                "ofacIndexMeta": {"totalUniqueEntries": 20028, "totalSanctionedWallets": 1063},
                "entities": [
                    {"query": "Apple Inc", "verdict": "CLEAR", "topMatchScore": 0, "topMatch": None},
                ],
                "wallets": [
                    {
                        "address": "0x098B716B8Aaf21512996dC57EB0615e2383E2f96",
                        "verdict": "BLOCK",
                        "riskScore": 100,
                        "entity": {"name": "LAZARUS GROUP", "programs": ["DPRK3"]},
                    }
                ],
            }
        )
        self.assertIn("[BLOCK]", out)
        self.assertIn("ENTITY", out)
        self.assertIn("WALLET", out)
        self.assertIn("LAZARUS GROUP", out)


class TestCliAndWebhooks(unittest.TestCase):
    def test_tree_auto_detects_lei_vs_name(self) -> None:
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"lei": "HWUPKR0MPOU8FGXBT394", "subject": {"legalName": "Apple Inc."}}, {}

        with patch.object(ks.KybSanctionsClient, "get", fake_get):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = ks.main(["tree", "Apple Inc", "--country", "US"])
        self.assertEqual(rc, 0)
        self.assertEqual(captured["endpoint"], "ownership-tree")
        self.assertEqual(captured["params"], {"country": "US", "query": "Apple Inc"})

    def test_json_mode_after_subcommand(self) -> None:
        sample = {"preview": True, "data": {"ok": True, "verdict": "CLEAR", "riskScore": 0}}
        buf = io.StringIO()
        with patch.object(ks.KybSanctionsClient, "get", return_value=(sample["data"], sample)):
            with redirect_stdout(buf):
                rc = ks.main(["screen", "Apple Inc", "--country", "US", "--domain", "apple.com", "--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["data"]["verdict"], "CLEAR")

    def test_webhook_triggers_on_block_and_skips_on_clear(self) -> None:
        block_sample = {
            "preview": True,
            "data": {"ok": True, "query": "Lazarus Group", "verdict": "BLOCK", "topMatchScore": 100, "matches": []},
        }
        clear_sample = {
            "preview": True,
            "data": {"ok": True, "query": "Apple Inc", "verdict": "CLEAR", "topMatchScore": 0, "matches": []},
        }
        with patch.object(ks.KybSanctionsClient, "get", return_value=(block_sample["data"], block_sample)):
            with patch.object(ks, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = ks.main(["sanctions", "Lazarus Group", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn("Sent BLOCK alert", err_buf.getvalue())

        with patch.object(ks.KybSanctionsClient, "get", return_value=(clear_sample["data"], clear_sample)):
            with patch.object(ks, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    rc = ks.main(["sanctions", "Apple Inc", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_not_called()

    def test_webhook_payload_adapts_discord_vs_slack(self) -> None:
        discord_body = ks.build_webhook_payload(
            "https://discord.com/api/webhooks/123/abc",
            "wallet",
            "BLOCK",
            "rendered table",
            {"address": "0x098B716B8Aaf21512996dC57EB0615e2383E2f96"},
        )
        self.assertIn("content", discord_body)
        self.assertNotIn("text", discord_body)
        slack_body = ks.build_webhook_payload(
            "https://hooks.slack.com/services/T/B/X",
            "sanctions",
            "REVIEW",
            "rendered table",
            {"query": "Test Corp"},
        )
        self.assertIn("text", slack_body)
        self.assertIn("[Webin KYB Compliance Alert: REVIEW]", slack_body["text"])


if __name__ == "__main__":
    unittest.main()
