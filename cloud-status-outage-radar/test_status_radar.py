#!/usr/bin/env python3
"""Offline unit tests for status_radar.py (Python stdlib unittest, zero external deps)."""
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
import status_radar as sr  # noqa: E402


class TestClientRoutingAndHelpers(unittest.TestCase):
    def test_01_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = sr.CloudStatusClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("vendor", {"vendor": "openai"})
            self.assertEqual(
                url,
                f"{sr.DIRECT_BASE_URL}/v1/preview/status/vendor?vendor=openai",
            )
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)
            self.assertIn("webinstudio-cloud-status-outage-radar", headers["User-Agent"])

    def test_02_webin_api_key_routes_to_paid_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = sr.CloudStatusClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request("ai-failover", {"preferred_llm": "anthropic"})
            self.assertEqual(
                url,
                f"{sr.DIRECT_BASE_URL}/v1/status/ai-failover?preferred_llm=anthropic",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_PRO_TEST_KEY")

    def test_03_trial_key_routes_to_paid_origin_as_free_trial(self) -> None:
        trial_token = "WEBIN_TRIAL_1797330000_deadbeef_0123456789abcdef"
        with patch.dict(os.environ, {"WEBIN_API_KEY": trial_token}, clear=True):
            client = sr.CloudStatusClient()
            self.assertEqual(client.auth_mode, "free_trial")
            url, headers = client.build_request("incidents-feed", {"category": "ai", "limit": 20})
            self.assertIn("/v1/status/incidents-feed?", url)
            self.assertIn("category=ai", url)
            self.assertIn("limit=20", url)
            self.assertEqual(headers["X-Webin-Api-Key"], trial_token)

    def test_04_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = sr.CloudStatusClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("stack-health", {"vendors": "openai,anthropic"})
            self.assertIn("/v1/preview/status/stack-health?", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_05_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_status_key_999"}, clear=True):
            client = sr.CloudStatusClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("endpoint-probe", {"url": "https://stripe.com"})
            self.assertIn(f"https://{sr.DEFAULT_RAPIDAPI_HOST}/v1/status/endpoint-probe?", url)
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_status_key_999")
            self.assertEqual(headers["X-RapidAPI-Host"], sr.DEFAULT_RAPIDAPI_HOST)

    def test_06_supported_vendors_contains_20_tier1_providers(self) -> None:
        self.assertEqual(len(sr.SUPPORTED_VENDORS), 20)
        for v in ("openai", "anthropic", "cloudflare", "github", "stripe", "vercel", "supabase"):
            self.assertIn(v, sr.SUPPORTED_VENDORS)

    def test_07_helper_formatters_handle_nulls_and_truncation(self) -> None:
        self.assertEqual(sr.fmt_int(12345), "12,345")
        self.assertEqual(sr.fmt_int(None), "-")
        self.assertEqual(sr.fmt_float(91.74, 1, "%"), "91.7%")
        self.assertEqual(sr.fmt_float(None, 1, "%"), "-")
        self.assertEqual(sr.fmt_bool(True), "YES")
        self.assertEqual(sr.fmt_bool(False), "NO")
        self.assertEqual(sr.fmt_list(["IQ", "KW", "MK"]), "IQ, KW, MK")
        self.assertEqual(sr.truncate("   hello   world  ", 50), "hello world")
        self.assertTrue(sr.truncate("x" * 30, 10).endswith("..."))


class TestSixFormatters(unittest.TestCase):
    def test_08_format_vendor(self) -> None:
        out = sr.format_vendor(
            {
                "vendor": {"slug": "openai", "name": "OpenAI", "category": "ai", "statusPageUrl": "https://status.openai.com"},
                "statusVerdict": "MINOR_OUTAGE",
                "indicator": "minor",
                "description": "Partial System Degradation",
                "pageUpdatedAt": "2026-12-15T01:35:11Z",
                "componentSummary": {
                    "total": 24,
                    "operational": 22,
                    "degradedPerformance": 2,
                    "partialOutage": 0,
                    "majorOutage": 0,
                    "healthPct": 91.7,
                },
                "degradedComponents": [{"name": "Conversations", "status": "degraded_performance"}],
                "activeIncidents": [
                    {
                        "name": "Delays opening and sharing files in ChatGPT",
                        "status": "monitoring",
                        "impact": "minor",
                        "updatedAt": "2026-12-15T01:35:11Z",
                    }
                ],
                "scheduledMaintenances": [],
            }
        )
        self.assertIn("OpenAI", out)
        self.assertIn("MINOR_OUTAGE", out)
        self.assertIn("91.7%", out)
        self.assertIn("Conversations", out)
        self.assertNotIn("None", out)

    def test_09_format_failover(self) -> None:
        out = sr.format_failover(
            {
                "routingVerdict": "FAILOVER_RECOMMENDED",
                "recommendedLlmProvider": "anthropic",
                "fallbackLlmProvider": "openai",
                "totalVendorsChecked": 6,
                "healthyCount": 5,
                "degradedCount": 1,
                "llmHealth": {
                    "openai": {"statusVerdict": "MINOR_OUTAGE", "activeIncidentCount": 1},
                    "anthropic": {"statusVerdict": "HEALTHY", "activeIncidentCount": 0},
                },
                "routingAdvice": {
                    "summary": "Route primary LLM traffic to Anthropic.",
                    "retryBackoffRecommended": True,
                },
                "vendors": [
                    {
                        "slug": "anthropic",
                        "name": "Anthropic",
                        "category": "ai",
                        "statusVerdict": "HEALTHY",
                        "activeIncidentCount": 0,
                        "degradedComponentCount": 0,
                        "latencyMs": 32,
                        "description": "All Systems Operational",
                        "topIncident": None,
                    }
                ],
            }
        )
        self.assertIn("FAILOVER_RECOMMENDED", out)
        self.assertIn("ANTHROPIC", out)
        self.assertIn("32 ms", out)
        self.assertNotIn("None", out)

    def test_10_format_stack(self) -> None:
        out = sr.format_stack(
            {
                "availabilityScore": 92,
                "blastRadiusTier": "AMBER",
                "totalChecked": 6,
                "healthyCount": 4,
                "affectedCount": 2,
                "totalActiveIncidents": 2,
                "totalDegradedComponents": 92,
                "alertSummary": {
                    "title": "Stack Blast Radius AMBER: 2/6 vendor(s) degraded (score 92/100)",
                    "pagerDutySummary": "AMBER: OpenAI (MINOR_OUTAGE), Cloudflare (MINOR_OUTAGE)",
                },
                "vendors": [
                    {
                        "slug": "stripe",
                        "name": "Stripe",
                        "category": "payments",
                        "statusVerdict": "HEALTHY",
                        "activeIncidentCount": 0,
                        "degradedComponentCount": 0,
                        "description": "All Systems Operational",
                        "topIncident": None,
                    }
                ],
            }
        )
        self.assertIn("92/100", out)
        self.assertIn("AMBER", out)
        self.assertIn("Stripe", out)
        self.assertNotIn("None", out)

    def test_11_format_incidents(self) -> None:
        out = sr.format_incidents(
            {
                "category": "all",
                "vendorsScanned": 20,
                "vendorsReachable": 20,
                "vendorsWithActiveIncidents": 5,
                "totalActiveIncidents": 11,
                "returnedCount": 1,
                "severityBreakdown": {"critical": 1, "major": 1, "minor": 9, "maintenance": 0},
                "incidents": [
                    {
                        "vendorSlug": "hashicorp",
                        "vendorName": "HashiCorp Cloud",
                        "severity": "critical",
                        "status": "investigating",
                        "title": "HCP Terraform service suspension",
                        "updatedAt": "2026-12-14T19:39:22Z",
                    }
                ],
            }
        )
        self.assertIn("CRITICAL", out)
        self.assertIn("HashiCorp Cloud", out)
        self.assertIn("20/20", out)
        self.assertNotIn("None", out)

    def test_12_format_outages(self) -> None:
        out = sr.format_outages(
            {
                "windowHours": 24,
                "entityTypeFilter": "all",
                "globalStabilityTier": "MAJOR_DISRUPTION",
                "totalAlertsFetched": 30,
                "returnedCount": 1,
                "summary": {"criticalCount": 13, "warningCount": 0, "affectedAsnsCount": 8},
                "affectedCountries": ["IQ", "KW", "MK"],
                "alerts": [
                    {
                        "severity": "CRITICAL",
                        "entityType": "asn",
                        "entityName": "AS10439 (CARINET)",
                        "datasource": "merit-nt",
                        "dropPct": 86.7,
                        "isoTime": "2026-12-14T02:28:00.000Z",
                    }
                ],
            }
        )
        self.assertIn("MAJOR_DISRUPTION", out)
        self.assertIn("AS10439", out)
        self.assertIn("86.7%", out)
        self.assertNotIn("None", out)

    def test_13_format_probe(self) -> None:
        out = sr.format_probe(
            {
                "inputUrl": "https://stripe.com/",
                "finalUrl": "https://stripe.com/",
                "reachable": True,
                "httpStatus": 200,
                "statusText": "OK",
                "ttfbMs": 112,
                "totalLatencyMs": 140,
                "redirectHops": 0,
                "cdnEdgeDetected": "Cloudflare",
                "tlsHttps": True,
                "verdict": "UP",
                "hops": [{"hop": 0, "url": "https://stripe.com/", "httpStatus": 200, "ttfbMs": 112}],
            }
        )
        self.assertIn("UP", out)
        self.assertIn("112 ms", out)
        self.assertIn("Cloudflare", out)
        self.assertNotIn("None", out)


class TestAlertsWebhooksTrialAndCli(unittest.TestCase):
    def test_14_extract_alert_triggers_vendor_failover_stack(self) -> None:
        self.assertEqual(
            sr.extract_alert_triggers("vendor", {"statusVerdict": "MAJOR_OUTAGE"}),
            [sr.ALERT_VENDOR_OUTAGE],
        )
        self.assertEqual(
            sr.extract_alert_triggers("vendor", {"statusVerdict": "HEALTHY"}),
            [],
        )
        self.assertEqual(
            sr.extract_alert_triggers("failover", {"routingVerdict": "FAILOVER_RECOMMENDED"}),
            [sr.ALERT_LLM_FAILOVER],
        )
        self.assertEqual(
            sr.extract_alert_triggers("stack", {"blastRadiusTier": "AMBER", "availabilityScore": 92}),
            [sr.ALERT_STACK_BLAST],
        )
        self.assertEqual(
            sr.extract_alert_triggers("stack", {"blastRadiusTier": "GREEN", "availabilityScore": 100}),
            [],
        )

    def test_15_extract_alert_triggers_incidents_outages_probe(self) -> None:
        self.assertIn(
            sr.ALERT_CRITICAL_INCIDENT,
            sr.extract_alert_triggers("incidents", {"severityBreakdown": {"critical": 1, "major": 0}}),
        )
        self.assertIn(
            sr.ALERT_GLOBAL_OUTAGE,
            sr.extract_alert_triggers("outages", {"globalStabilityTier": "MAJOR_DISRUPTION"}),
        )
        self.assertIn(
            sr.ALERT_ENDPOINT_DOWN,
            sr.extract_alert_triggers("probe", {"verdict": "DOWN", "reachable": False}),
        )
        self.assertEqual(
            sr.extract_alert_triggers("probe", {"verdict": "UP", "reachable": True}),
            [],
        )

    def test_16_webhook_payload_adapts_discord_vs_slack(self) -> None:
        discord = sr.build_webhook_payload(
            "https://discord.com/api/webhooks/111/aaa",
            "failover",
            [sr.ALERT_LLM_FAILOVER],
            "Route traffic to Anthropic",
            {"recommendedLlmProvider": "anthropic"},
        )
        self.assertIn("content", discord)
        self.assertNotIn("text", discord)
        self.assertIn(sr.ALERT_LLM_FAILOVER, discord["content"])
        self.assertIn("llm->anthropic", discord["content"])

        slack = sr.build_webhook_payload(
            "https://hooks.slack.com/services/T/B/X",
            "vendor",
            [sr.ALERT_VENDOR_OUTAGE],
            "OpenAI MINOR_OUTAGE",
            {"vendor": {"name": "OpenAI"}},
        )
        self.assertIn("text", slack)
        self.assertIn("[Webin Cloud & AI Outage Radar Alert: VENDOR_OUTAGE]", slack["text"])
        self.assertIn("target=OpenAI", slack["text"])

    def test_17_webhook_fires_on_outage_and_skips_healthy(self) -> None:
        outage_res = {
            "preview": True,
            "data": {"ok": True, "blastRadiusTier": "RED", "availabilityScore": 65},
        }
        healthy_res = {
            "preview": True,
            "data": {"ok": True, "blastRadiusTier": "GREEN", "availabilityScore": 100},
        }
        with patch.object(sr.CloudStatusClient, "get", return_value=(outage_res["data"], outage_res)):
            with patch.object(sr, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = sr.main(["stack", "openai,anthropic", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn(sr.ALERT_STACK_BLAST, err_buf.getvalue())

        with patch.object(sr.CloudStatusClient, "get", return_value=(healthy_res["data"], healthy_res)):
            with patch.object(sr, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                with redirect_stdout(io.StringIO()):
                    rc = sr.main(["stack", "openai,anthropic", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_not_called()

    def test_18_standalone_trial_key_prints_118_apis_and_supports_json(self) -> None:
        minted = {
            "ok": True,
            "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789",
            "callsIncluded": 25,
            "ttlHours": 24,
            "expiresAt": "2026-12-16T02:00:00.000Z",
            "usageHeader": "X-Webin-Api-Key",
            "worksAcrossAllGateways": 13,
            "paidEndpointsUnlocked": 118,
        }
        with patch.object(sr.CloudStatusClient, "mint_trial_key", return_value=minted):
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = sr.main(["--trial-key"])
            self.assertEqual(rc, 0)
            self.assertIn(minted["apiKey"], out_buf.getvalue())
            self.assertIn("118 paid APIs across all 13", out_buf.getvalue())

            json_buf = io.StringIO()
            with redirect_stdout(json_buf):
                rc2 = sr.main(["--trial-key", "--json"])
            self.assertEqual(rc2, 0)
            parsed = json.loads(json_buf.getvalue())
            self.assertEqual(parsed["worksAcrossAllGateways"], 13)
            self.assertEqual(parsed["paidEndpointsUnlocked"], 118)

    def test_19_trial_key_with_subcommand_auto_upgrades_to_paid_route(self) -> None:
        minted = {"ok": True, "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789"}
        captured: dict = {}

        def fake_get(self_client, endpoint, params):
            captured["auth_mode"] = self_client.auth_mode
            captured["api_key"] = self_client.api_key
            captured["endpoint"] = endpoint
            captured["params"] = params
            self_client.last_response_headers = {"x-webin-trial-remaining": "24"}
            return {"ok": True, "routingVerdict": "ALL_PRIMARY_HEALTHY"}, {"ok": True}

        with patch.object(sr.CloudStatusClient, "mint_trial_key", return_value=minted):
            with patch.object(sr.CloudStatusClient, "get", fake_get):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = sr.main(["failover", "--trial-key"])
                self.assertEqual(rc, 0)
                self.assertEqual(captured["auth_mode"], "free_trial")
                self.assertEqual(captured["api_key"], minted["apiKey"])
                self.assertEqual(captured["endpoint"], "ai-failover")
                self.assertIn("24 trial calls remaining", buf.getvalue())

    def test_20_cli_dispatch_all_six_subcommands_and_json_flag(self) -> None:
        captured: dict = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"ok": True}, {"preview": True, "ok": True}

        with patch.object(sr.CloudStatusClient, "get", fake_get):
            for argv, expected_ep, expected_params in [
                (["vendor", "anthropic", "--json"], "vendor", {"vendor": "anthropic"}),
                (["failover", "--preferred-llm", "openai"], "ai-failover", {"preferred_llm": "openai"}),
                (["stack", "openai,anthropic,stripe"], "stack-health", {"vendors": "openai,anthropic,stripe"}),
                (["incidents", "--category", "ai", "--limit", "10"], "incidents-feed", {"category": "ai", "limit": 10}),
                (["outages", "--hours", "48", "--limit", "15", "--entity-type", "asn"], "internet-outages", {"hours": 48, "limit": 15, "entity_type": "asn"}),
                (["probe", "https://stripe.com", "--json"], "endpoint-probe", {"url": "https://stripe.com"}),
            ]:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = sr.main(argv)
                self.assertEqual(rc, 0)
                self.assertEqual(captured["endpoint"], expected_ep)
                self.assertEqual(captured["params"], expected_params)
                if "--json" in argv:
                    self.assertTrue(json.loads(buf.getvalue())["ok"])

    def test_21_cli_returns_nonzero_on_runtime_error_and_missing_command(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_missing = sr.main([])
        self.assertEqual(rc_missing, 2)

        with patch.object(sr.CloudStatusClient, "get", side_effect=RuntimeError("HTTP 400 SSRF_BLOCKED")):
            err_buf2 = io.StringIO()
            with redirect_stderr(err_buf2):
                rc_err = sr.main(["probe", "http://169.254.169.254/"])
        self.assertEqual(rc_err, 1)
        self.assertIn("SSRF_BLOCKED", err_buf2.getvalue())

    def test_22_trial_key_mint_error_returns_nonzero(self) -> None:
        with patch.object(sr.CloudStatusClient, "mint_trial_key", side_effect=RuntimeError("HTTP 429 trial_ip_limit_reached")):
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc = sr.main(["--trial-key"])
        self.assertEqual(rc, 1)
        self.assertIn("429", err_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
