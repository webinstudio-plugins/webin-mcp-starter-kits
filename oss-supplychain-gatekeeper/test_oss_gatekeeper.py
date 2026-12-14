#!/usr/bin/env python3
"""Offline unit tests for oss_gatekeeper.py (Python stdlib unittest, zero external deps)."""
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
import oss_gatekeeper as og  # noqa: E402


class TestClientRoutingAndParsing(unittest.TestCase):
    def test_01_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = og.OssSupplyChainClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("package-health", {"ecosystem": "npm", "name": "lodash"})
            self.assertEqual(
                url,
                f"{og.DIRECT_BASE_URL}/v1/preview/oss/package-health?ecosystem=npm&name=lodash",
            )
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)
            self.assertIn("webinstudio-oss-supplychain-gatekeeper", headers["User-Agent"])

    def test_02_webin_api_key_routes_to_paid_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = og.OssSupplyChainClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request("supply-chain-triage", {"ecosystem": "npm", "name": "express"})
            self.assertEqual(
                url,
                f"{og.DIRECT_BASE_URL}/v1/oss/supply-chain-triage?ecosystem=npm&name=express",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_PRO_TEST_KEY")

    def test_03_trial_key_routes_to_paid_origin_as_free_trial(self) -> None:
        trial_token = "WEBIN_TRIAL_1797330000_deadbeef_0123456789abcdef"
        with patch.dict(os.environ, {"WEBIN_API_KEY": trial_token}, clear=True):
            client = og.OssSupplyChainClient()
            self.assertEqual(client.auth_mode, "free_trial")
            url, headers = client.build_request("openssf-scorecard", {"repo": "github.com/lodash/lodash"})
            self.assertIn("/v1/oss/openssf-scorecard?", url)
            self.assertEqual(headers["X-Webin-Api-Key"], trial_token)

    def test_04_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = og.OssSupplyChainClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("dependency-tree", {"ecosystem": "npm", "name": "express"})
            self.assertIn("/v1/preview/oss/dependency-tree?", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_05_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_oss_key_789"}, clear=True):
            client = og.OssSupplyChainClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("download-velocity", {"ecosystem": "pypi", "name": "requests"})
            self.assertEqual(
                url,
                f"https://{og.DEFAULT_RAPIDAPI_HOST}/v1/oss/download-velocity?ecosystem=pypi&name=requests",
            )
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_oss_key_789")
            self.assertEqual(headers["X-RapidAPI-Host"], og.DEFAULT_RAPIDAPI_HOST)

    def test_06_parse_package_target_variants(self) -> None:
        self.assertEqual(og.parse_package_target(None), ("npm", "lodash", None))
        self.assertEqual(og.parse_package_target("express"), ("npm", "express", None))
        self.assertEqual(og.parse_package_target("pypi", "requests"), ("pypi", "requests", None))
        self.assertEqual(og.parse_package_target("cargo", "serde", "1.0.230"), ("cargo", "serde", "1.0.230"))
        self.assertEqual(og.parse_package_target("npm:lodash@4.17.21"), ("npm", "lodash", "4.17.21"))
        self.assertEqual(og.parse_package_target("npm:@types/node@22.1.0"), ("npm", "@types/node", "22.1.0"))
        self.assertEqual(
            og.parse_package_target("requests", ecosystem_flag="python", version_flag="2.34.2"),
            ("pypi", "requests", "2.34.2"),
        )

    def test_07_helper_formatters_handle_nulls_and_compact_numbers(self) -> None:
        self.assertEqual(og.fmt_int(876377817), "876,377,817")
        self.assertEqual(og.fmt_int(None), "-")
        self.assertEqual(og.fmt_compact_num(1458597111), "1.46B")
        self.assertEqual(og.fmt_compact_num(876377817), "876.4M")
        self.assertEqual(og.fmt_compact_num(5400), "5.4K")
        self.assertEqual(og.fmt_float(8.9, 1), "8.9")
        self.assertEqual(og.fmt_bool(True), "YES")
        self.assertEqual(og.fmt_bool(False), "NO")
        self.assertEqual(og.fmt_list(["MIT", "Apache-2.0"]), "MIT, Apache-2.0")


class TestSixFormatters(unittest.TestCase):
    def test_08_format_package_health(self) -> None:
        out = og.format_health(
            {
                "ecosystem": "npm",
                "name": "lodash",
                "resolvedVersion": "4.18.1",
                "latestVersion": "4.18.1",
                "isLatestVersion": True,
                "publishedAt": "2026-04-01T21:01:20Z",
                "daysSincePublish": 256,
                "licenses": ["MIT"],
                "licenseClassification": "PERMISSIVE",
                "advisoryCount": 0,
                "monthlyDownloads": 876377817,
                "sourceRepo": "github.com/lodash/lodash",
                "isDeprecated": False,
                "hasProvenanceAttestation": True,
                "healthScore": 100,
                "verdict": "INSTALL_SAFE",
                "signals": ["CLEAN: Zero known vulnerability advisories for resolved version"],
            }
        )
        self.assertIn("npm:lodash@4.18.1", out)
        self.assertIn("INSTALL_SAFE", out)
        self.assertIn("100/100", out)
        self.assertIn("876.4M", out)
        self.assertIn("MIT", out)

    def test_09_format_dependency_tree(self) -> None:
        out = og.format_tree(
            {
                "ecosystem": "npm",
                "name": "express",
                "version": "5.3.0",
                "totalNodes": 68,
                "totalDependencies": 67,
                "directCount": 28,
                "transitiveCount": 39,
                "edgeCount": 127,
                "maxDepth": 6,
                "cycleDetected": False,
                "blastRadiusTier": "LARGE",
                "directDependencies": [
                    {"name": "accepts", "version": "2.0.0", "ecosystem": "npm", "requirement": "^2.0.0"},
                    {"name": "body-parser", "version": "2.4.0", "ecosystem": "npm", "requirement": "^2.3.0"},
                ],
            }
        )
        self.assertIn("npm:express@5.3.0", out)
        self.assertIn("Total Nodes: 68", out)
        self.assertIn("LARGE", out)
        self.assertIn("accepts", out)
        self.assertIn("body-parser", out)

    def test_10_format_openssf_scorecard(self) -> None:
        out = og.format_scorecard(
            {
                "repo": "github.com/lodash/lodash",
                "score": 6.4,
                "postureGrade": "C",
                "date": "2026-12-08T07:23:17Z",
                "commit": "2b5e6f7399a7b48005140b5d5c6bc6c0e62919a8",
                "scorecardVersion": "v5.5.0",
                "totalChecksCount": 18,
                "scoredChecksCount": 15,
                "criticalWeaknessesCount": 5,
                "strengthsCount": 8,
                "checks": [
                    {"name": "CII-Best-Practices", "score": 0, "inconclusive": False, "reason": "no badge detected"},
                    {"name": "Security-Policy", "score": 10, "inconclusive": False, "reason": "security policy file detected"},
                ],
            }
        )
        self.assertIn("github.com/lodash/lodash", out)
        self.assertIn("6.4/10 (Grade C)", out)
        self.assertIn("18 total", out)
        self.assertIn("CII-Best-Practices", out)

    def test_11_format_license_compliance(self) -> None:
        out = og.format_license(
            {
                "packagesRequestedCount": 3,
                "legalApprovalStatus": "AUTO_APPROVED",
                "summary": {
                    "permissiveCount": 3,
                    "weakCopyleftCount": 0,
                    "strongCopyleftCount": 0,
                    "unknownCount": 0,
                },
                "packages": [
                    {"ecosystem": "npm", "name": "lodash", "resolvedVersion": "4.17.21", "licenses": ["MIT"], "classification": "PERMISSIVE", "advisoryCount": 2},
                    {"ecosystem": "pypi", "name": "requests", "resolvedVersion": "2.34.2", "licenses": ["Apache-2.0"], "classification": "PERMISSIVE", "advisoryCount": 0},
                    {"ecosystem": "cargo", "name": "serde", "resolvedVersion": "1.0.230", "licenses": ["Apache-2.0 OR MIT"], "classification": "PERMISSIVE", "advisoryCount": 0},
                ],
            }
        )
        self.assertIn("AUTO_APPROVED", out)
        self.assertIn("pypi:requests", out)
        self.assertIn("Apache-2.0 OR MIT", out)
        self.assertIn("1.0.230", out)

    def test_12_format_download_velocity(self) -> None:
        out = og.format_downloads(
            {
                "source": "PyPIStats Official API (pypistats.org)",
                "ecosystem": "pypi",
                "name": "requests",
                "monthlyDownloads": 1458597111,
                "dailyAverageDownloads": 35262823,
                "weeklyDownloads": 351720952,
                "adoptionTier": "ECOSYSTEM_STANDARD",
                "typosquatRiskFlag": False,
                "typosquatLookalikeTarget": None,
            }
        )
        self.assertIn("pypi:requests", out)
        self.assertIn("1.46B/mo", out)
        self.assertIn("ECOSYSTEM_STANDARD", out)
        self.assertIn("CLEAN", out)

    def test_13_format_supply_chain_triage(self) -> None:
        out = og.format_triage(
            {
                "ecosystem": "npm",
                "name": "express",
                "version": "5.3.0",
                "latestVersion": "5.3.0",
                "trustScore": 93,
                "agentInstallDecision": "ALLOW",
                "decisionReasons": [
                    "Strong OpenSSF Scorecard posture (8.9/10, Grade A)",
                    "Ecosystem-standard adoption velocity",
                    "Permissive SPDX license (MIT)",
                ],
                "scoreBreakdown": {
                    "securityAndHealth": {"score": 30, "max": 30},
                    "openssfScorecard": {"score": 22, "max": 25},
                    "adoptionAndTyposquat": {"score": 20, "max": 20},
                    "licenseSafety": {"score": 15, "max": 15},
                    "dependencyBlastRadius": {"score": 6, "max": 10},
                },
                "packageHealth": {"verdict": "INSTALL_SAFE", "healthScore": 100, "advisoryCount": 0, "isDeprecated": False},
                "dependencyTree": {"available": True, "totalNodes": 68, "directCount": 28, "transitiveCount": 39, "maxDepth": 6, "blastRadiusTier": "LARGE"},
                "licenseCompliance": {"licenses": ["MIT"], "classification": "PERMISSIVE", "legalApprovalStatus": "AUTO_APPROVED"},
                "downloadVelocity": {"available": True, "monthlyDownloads": 265000000, "adoptionTier": "ECOSYSTEM_STANDARD", "typosquatRiskFlag": False},
                "openssfScorecard": {"available": True, "score": 8.9, "postureGrade": "A"},
            }
        )
        self.assertIn("npm:express@5.3.0", out)
        self.assertIn("ALLOW", out)
        self.assertIn("93/100", out)
        self.assertIn("8.9/10 (Grade A)", out)
        self.assertIn("68 nodes", out)
        self.assertNotIn("None", out)


class TestAlertsWebhooksTrialAndCli(unittest.TestCase):
    def test_14_extract_alert_triggers_all_four_conditions(self) -> None:
        self.assertEqual(
            og.extract_alert_triggers("triage", {"agentInstallDecision": "BLOCK_REVIEW"}),
            ["BLOCK_REVIEW"],
        )
        self.assertEqual(
            og.extract_alert_triggers("license", {"legalApprovalStatus": "COPYLEFT_BLOCKED"}),
            ["COPYLEFT_BLOCKED"],
        )
        self.assertEqual(
            og.extract_alert_triggers("health", {"verdict": "OUTDATED_OR_RISKY"}),
            ["OUTDATED_OR_RISKY"],
        )
        self.assertEqual(
            og.extract_alert_triggers("downloads", {"typosquatRiskFlag": True}),
            ["TYPOSQUAT_RISK"],
        )
        # Combined multi-trigger triage payload
        self.assertEqual(
            og.extract_alert_triggers(
                "triage",
                {
                    "agentInstallDecision": "BLOCK_REVIEW",
                    "licenseCompliance": {"legalApprovalStatus": "COPYLEFT_BLOCKED"},
                    "packageHealth": {"verdict": "OUTDATED_OR_RISKY"},
                    "downloadVelocity": {"typosquatRiskFlag": True},
                },
            ),
            ["BLOCK_REVIEW", "COPYLEFT_BLOCKED", "OUTDATED_OR_RISKY", "TYPOSQUAT_RISK"],
        )
        # Clean safe payload must NOT alert
        self.assertEqual(
            og.extract_alert_triggers(
                "triage",
                {
                    "agentInstallDecision": "ALLOW",
                    "licenseCompliance": {"legalApprovalStatus": "AUTO_APPROVED"},
                    "packageHealth": {"verdict": "INSTALL_SAFE"},
                    "downloadVelocity": {"typosquatRiskFlag": False},
                },
            ),
            [],
        )

    def test_15_webhook_payload_adapts_discord_vs_slack(self) -> None:
        discord = og.build_webhook_payload(
            "https://discord.com/api/webhooks/111/aaa",
            "triage",
            ["BLOCK_REVIEW", "TYPOSQUAT_RISK"],
            "Alert body",
            {"ecosystem": "npm", "name": "lodahs"},
        )
        self.assertIn("content", discord)
        self.assertNotIn("text", discord)
        self.assertIn("BLOCK_REVIEW+TYPOSQUAT_RISK", discord["content"])
        self.assertIn("target=npm:lodahs", discord["content"])

        slack = og.build_webhook_payload(
            "https://hooks.slack.com/services/T/B/X",
            "license",
            ["COPYLEFT_BLOCKED"],
            "GPL-3.0 detected",
            {"packagesRequestedCount": 4},
        )
        self.assertIn("text", slack)
        self.assertIn("[Webin OSS Supply-Chain Gatekeeper Alert: COPYLEFT_BLOCKED]", slack["text"])

    def test_16_webhook_fires_on_block_review_and_skips_allow(self) -> None:
        blocked = {
            "preview": True,
            "data": {
                "ok": True,
                "ecosystem": "npm",
                "name": "lodahs-bad",
                "version": "0.0.1",
                "trustScore": 18,
                "agentInstallDecision": "BLOCK_REVIEW",
                "downloadVelocity": {"typosquatRiskFlag": True},
            },
        }
        allowed = {
            "preview": True,
            "data": {
                "ok": True,
                "ecosystem": "npm",
                "name": "express",
                "version": "5.3.0",
                "trustScore": 93,
                "agentInstallDecision": "ALLOW",
                "downloadVelocity": {"typosquatRiskFlag": False},
            },
        }
        with patch.object(og.OssSupplyChainClient, "get", return_value=(blocked["data"], blocked)):
            with patch.object(og, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = og.main(["triage", "npm", "lodahs-bad", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn("BLOCK_REVIEW+TYPOSQUAT_RISK", err_buf.getvalue())

        with patch.object(og.OssSupplyChainClient, "get", return_value=(allowed["data"], allowed)):
            with patch.object(og, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                with redirect_stdout(io.StringIO()):
                    rc = og.main(["triage", "npm", "express", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_not_called()

    def test_17_standalone_trial_key_prints_94_apis_and_supports_json(self) -> None:
        minted = {
            "ok": True,
            "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789",
            "callsIncluded": 25,
            "ttlHours": 24,
            "expiresAt": "2026-12-15T13:00:00.000Z",
            "usageHeader": "X-Webin-Api-Key",
            "worksAcrossAllGateways": 9,
            "paidEndpointsUnlocked": 94,
        }
        with patch.object(og.OssSupplyChainClient, "mint_trial_key", return_value=minted):
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = og.main(["--trial-key"])
            self.assertEqual(rc, 0)
            self.assertIn(minted["apiKey"], out_buf.getvalue())
            self.assertIn("94 paid APIs across all 9", out_buf.getvalue())

            json_buf = io.StringIO()
            with redirect_stdout(json_buf):
                rc2 = og.main(["--trial-key", "--json"])
            self.assertEqual(rc2, 0)
            parsed = json.loads(json_buf.getvalue())
            self.assertEqual(parsed["worksAcrossAllGateways"], 9)
            self.assertEqual(parsed["paidEndpointsUnlocked"], 94)

    def test_18_trial_key_with_subcommand_auto_upgrades_to_paid_route(self) -> None:
        minted = {"ok": True, "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789"}
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["auth_mode"] = self_client.auth_mode
            captured["api_key"] = self_client.api_key
            captured["endpoint"] = endpoint
            captured["params"] = params
            self_client.last_response_headers = {"x-webin-trial-remaining": "24"}
            return {"ok": True, "ecosystem": "npm", "name": "express", "version": "5.3.0", "trustScore": 93, "agentInstallDecision": "ALLOW"}, {"ok": True}

        with patch.object(og.OssSupplyChainClient, "mint_trial_key", return_value=minted):
            with patch.object(og.OssSupplyChainClient, "get", fake_get):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = og.main(["triage", "npm", "express", "--trial-key"])
                self.assertEqual(rc, 0)
                self.assertEqual(captured["auth_mode"], "free_trial")
                self.assertEqual(captured["api_key"], minted["apiKey"])
                self.assertEqual(captured["endpoint"], "supply-chain-triage")
                self.assertIn("24 trial calls remaining", buf.getvalue())

    def test_19_cli_dispatch_all_six_subcommands_and_json_flag(self) -> None:
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"ok": True}, {"preview": True, "ok": True}

        with patch.object(og.OssSupplyChainClient, "get", fake_get):
            for argv, expected_ep, expected_params in [
                (["health", "npm", "lodash", "--json"], "package-health", {"ecosystem": "npm", "name": "lodash"}),
                (["tree", "npm", "express"], "dependency-tree", {"ecosystem": "npm", "name": "express"}),
                (["scorecard", "github.com/expressjs/express"], "openssf-scorecard", {"repo": "github.com/expressjs/express"}),
                (["license", "npm:lodash@4.17.21,pypi:requests,cargo:serde"], "license-compliance", {"packages": "npm:lodash@4.17.21,pypi:requests,cargo:serde"}),
                (["downloads", "pypi", "requests"], "download-velocity", {"ecosystem": "pypi", "name": "requests"}),
                (["triage", "cargo:serde@1.0.230"], "supply-chain-triage", {"ecosystem": "cargo", "name": "serde", "version": "1.0.230"}),
            ]:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = og.main(argv)
                self.assertEqual(rc, 0)
                self.assertEqual(captured["endpoint"], expected_ep)
                self.assertEqual(captured["params"], expected_params)
                if "--json" in argv:
                    self.assertTrue(json.loads(buf.getvalue())["ok"])

    def test_20_cli_returns_nonzero_on_runtime_error_and_missing_command(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_missing = og.main([])
        self.assertEqual(rc_missing, 2)

        with patch.object(og.OssSupplyChainClient, "get", side_effect=RuntimeError("HTTP 502 upstream")):
            err_buf2 = io.StringIO()
            with redirect_stderr(err_buf2):
                rc_err = og.main(["health", "npm", "lodash"])
        self.assertEqual(rc_err, 1)
        self.assertIn("HTTP 502 upstream", err_buf2.getvalue())

    def test_21_webhook_fires_on_copyleft_blocked_and_outdated_or_risky(self) -> None:
        gpl = {"preview": True, "data": {"ok": True, "packagesRequestedCount": 2, "legalApprovalStatus": "COPYLEFT_BLOCKED"}}
        stale = {"preview": True, "data": {"ok": True, "ecosystem": "npm", "name": "request", "resolvedVersion": "2.88.2", "verdict": "OUTDATED_OR_RISKY"}}

        with patch.object(og.OssSupplyChainClient, "get", return_value=(gpl["data"], gpl)):
            with patch.object(og, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    rc = og.main(["license", "npm:gpl-pkg", "--webhook", "https://discord.com/api/webhooks/1/2"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()

        with patch.object(og.OssSupplyChainClient, "get", return_value=(stale["data"], stale)):
            with patch.object(og, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    rc = og.main(["health", "npm", "request", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()

    def test_22_license_flag_overrides_default_packages(self) -> None:
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"ok": True, "packagesRequestedCount": 1, "legalApprovalStatus": "AUTO_APPROVED", "packages": []}, {"ok": True}

        with patch.object(og.OssSupplyChainClient, "get", fake_get):
            with redirect_stdout(io.StringIO()):
                rc = og.main(["license", "--packages", "cargo:serde"])
        self.assertEqual(rc, 0)
        self.assertEqual(captured["endpoint"], "license-compliance")
        self.assertEqual(captured["params"], {"packages": "cargo:serde"})


if __name__ == "__main__":
    unittest.main()
