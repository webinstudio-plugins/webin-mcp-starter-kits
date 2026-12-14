#!/usr/bin/env python3
"""Offline unit tests for asm_scanner.py (Python stdlib unittest, zero external deps)."""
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
import asm_scanner as asm  # noqa: E402


class TestClientRoutingAndParsing(unittest.TestCase):
    def test_01_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = asm.WebAsmClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("tech-stack", {"domain": "stripe.com"})
            self.assertEqual(
                url,
                f"{asm.DIRECT_BASE_URL}/v1/preview/asm/tech-stack?domain=stripe.com",
            )
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)
            self.assertIn("webinstudio-web-asm-techstack-scanner", headers["User-Agent"])

    def test_02_webin_api_key_routes_to_paid_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = asm.WebAsmClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request("security-headers", {"domain": "stripe.com"})
            self.assertEqual(
                url,
                f"{asm.DIRECT_BASE_URL}/v1/asm/security-headers?domain=stripe.com",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_PRO_TEST_KEY")

    def test_03_trial_key_routes_to_paid_origin_as_free_trial(self) -> None:
        trial_token = "WEBIN_TRIAL_1797330000_deadbeef_0123456789abcdef"
        with patch.dict(os.environ, {"WEBIN_API_KEY": trial_token}, clear=True):
            client = asm.WebAsmClient()
            self.assertEqual(client.auth_mode, "free_trial")
            url, headers = client.build_request("ct-subdomains", {"domain": "stripe.com", "limit": 50})
            self.assertIn("/v1/asm/ct-subdomains?", url)
            self.assertIn("limit=50", url)
            self.assertEqual(headers["X-Webin-Api-Key"], trial_token)

    def test_04_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = asm.WebAsmClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("ai-crawler-policy", {"domain": "stripe.com"})
            self.assertIn("/v1/preview/asm/ai-crawler-policy?", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_05_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_asm_key_999"}, clear=True):
            client = asm.WebAsmClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("site-dossier", {"domain": "stripe.com"})
            self.assertEqual(
                url,
                f"https://{asm.DEFAULT_RAPIDAPI_HOST}/v1/asm/site-dossier?domain=stripe.com",
            )
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_asm_key_999")
            self.assertEqual(headers["X-RapidAPI-Host"], asm.DEFAULT_RAPIDAPI_HOST)

    def test_06_normalize_domain_variants(self) -> None:
        self.assertEqual(asm.normalize_domain("stripe.com"), "stripe.com")
        self.assertEqual(asm.normalize_domain("https://Stripe.COM/en-us?foo=1"), "stripe.com")
        self.assertEqual(asm.normalize_domain("http://github.com:443/org"), "github.com")
        self.assertEqual(asm.normalize_domain("cloudflare.com."), "cloudflare.com")
        self.assertEqual(asm.normalize_domain(""), "stripe.com")

    def test_07_resolve_redirect_params_variants(self) -> None:
        self.assertEqual(asm.resolve_redirect_params(), {"url": "http://stripe.com"})
        self.assertEqual(asm.resolve_redirect_params("https://stripe.com"), {"url": "https://stripe.com"})
        self.assertEqual(asm.resolve_redirect_params("github.com"), {"domain": "github.com"})
        self.assertEqual(asm.resolve_redirect_params(url_flag="http://vercel.com"), {"url": "http://vercel.com"})
        self.assertEqual(asm.resolve_redirect_params(domain_flag="https://cloudflare.com/"), {"domain": "cloudflare.com"})

    def test_08_helper_formatters_handle_nulls_and_lists(self) -> None:
        self.assertEqual(asm.fmt_int(69815), "69,815")
        self.assertEqual(asm.fmt_int(None), "-")
        self.assertEqual(asm.fmt_bool(True), "YES")
        self.assertEqual(asm.fmt_bool(False), "NO")
        self.assertEqual(asm.fmt_bool(None), "-")
        self.assertEqual(asm.fmt_list(["Cloudflare", "Next.js"]), "Cloudflare, Next.js")
        self.assertEqual(asm.fmt_list(["a", "b", "c", "d"], max_items=2), "a, b (+2 more)")
        self.assertEqual(asm.fmt_list([]), "-")


class TestSixFormatters(unittest.TestCase):
    def test_09_format_tech(self) -> None:
        out = asm.format_tech(
            {
                "domain": "stripe.com",
                "finalUrl": "https://stripe.com/en-us",
                "httpStatus": 200,
                "htmlBytesInspected": 204800,
                "techCount": 7,
                "signatureCatalogSize": 76,
                "saasSignalCount": 13,
                "dnsSummary": {"nameservers": ["ns-1.awsdns-01.com"], "hasSpf": True},
                "technologies": [
                    {"name": "Cloudflare", "category": "CDN/WAF", "confidence": "high", "evidence": ["Header: cf-ray"]},
                    {"name": "Next.js", "category": "Frontend/CMS", "confidence": "high", "evidence": ["HTML: Next.js runtime"]},
                ],
                "saasSignals": [
                    {"vendor": "Atlassian (Jira/Confluence)", "category": "DevOps/Collaboration", "recordPrefix": "atlassian-domain-verification"},
                ],
            }
        )
        self.assertIn("stripe.com", out)
        self.assertIn("7 technologies", out)
        self.assertIn("Cloudflare", out)
        self.assertIn("Atlassian (Jira/Confluence)", out)
        self.assertNotIn("None", out)

    def test_10_format_headers(self) -> None:
        out = asm.format_headers(
            {
                "domain": "stripe.com",
                "finalUrl": "https://stripe.com/",
                "httpStatus": 200,
                "securityScore": 84,
                "grade": "A-",
                "passedChecks": ["Strict-Transport-Security present (max-age=63072000)"],
                "missingHeaders": ["Permissions-Policy", "Cross-Origin-Embedder-Policy"],
                "warnings": ["CSP omits object-src"],
                "cookieAudit": {"totalCookies": 0, "missingSecureCount": 0, "missingSameSiteCount": 0},
                "remediation": [{"priority": "LOW", "header": "Permissions-Policy", "recommendation": "Set Permissions-Policy."}],
                "parsedHeaders": {
                    "hsts": {"present": True, "maxAge": 63072000, "includeSubDomains": True, "preload": True},
                    "csp": {"present": True, "directiveCount": 18, "hasUnsafeInline": False, "hasUnsafeEval": False},
                    "infoLeak": {"detected": False},
                },
            }
        )
        self.assertIn("84/100", out)
        self.assertIn("Grade: A-", out)
        self.assertIn("Permissions-Policy", out)
        self.assertNotIn("None", out)

    def test_11_format_subdomains(self) -> None:
        out = asm.format_subdomains(
            {
                "domain": "stripe.com",
                "source": "CertSpotter Certificate Transparency API",
                "usedFallback": False,
                "totalUniqueSubdomains": 99,
                "returnedCount": 10,
                "issuancesAnalyzed": 100,
                "wildcardCertCount": 16,
                "highValueCount": 7,
                "expiringWithin30dCount": 36,
                "caIssuers": [{"issuer": "DigiCert", "certificateCount": 93}],
                "highValueSubdomains": [
                    {
                        "subdomain": "dashboard-admin.stripe.com",
                        "matchedPrefix": "admin",
                        "riskLevel": "CRITICAL",
                        "reason": "Administrative control interface",
                    }
                ],
                "subdomains": ["api.stripe.com", "auth.stripe.com"],
            }
        )
        self.assertIn("99 unique subdomains", out)
        self.assertIn("dashboard-admin.stripe.com", out)
        self.assertIn("DigiCert (93)", out)
        self.assertNotIn("None", out)

    def test_12_format_ai_policy(self) -> None:
        out = asm.format_ai_policy(
            {
                "domain": "stripe.com",
                "robotsTxtPresent": True,
                "aiTrainingPosture": "SELECTIVE",
                "crawlerSummary": {"totalEvaluated": 12, "allowed": 0, "partial": 12, "disallowed": 0, "unspecified": 0},
                "crawlers": [{"bot": "GPTBot", "status": "PARTIAL", "matchedBy": "wildcard", "disallowRules": ["/sources/refund"]}],
                "llmsTxt": {"present": True, "title": "Stripe", "byteLength": 69815, "linkCount": 307, "sectionCount": 31},
                "securityTxt": {"present": True, "isExpired": False, "expires": "2026-12-31T23:59:00.000Z", "contacts": ["https://hackerone.com/stripe"]},
            }
        )
        self.assertIn("SELECTIVE", out)
        self.assertIn("GPTBot", out)
        self.assertIn("69,815 B", out)
        self.assertIn("hackerone.com/stripe", out)
        self.assertNotIn("None", out)

    def test_13_format_redirects(self) -> None:
        out = asm.format_redirects(
            {
                "inputUrl": "http://stripe.com/",
                "hopCount": 2,
                "enforcesHttps": True,
                "downgradedToHttp": False,
                "hasRedirectLoop": False,
                "finalUrl": "https://stripe.com/en-us",
                "finalStatus": 200,
                "canonicalUrl": "https://stripe.com/en-us",
                "idnHomographRisk": {"isPunycode": False, "mixedScriptWarning": False, "riskLevel": "NONE"},
                "hops": [
                    {"step": 1, "url": "http://stripe.com/", "status": 301, "location": "https://stripe.com/", "latencyMs": 110},
                    {"step": 2, "url": "https://stripe.com/", "status": 200, "location": None, "latencyMs": 55},
                ],
            }
        )
        self.assertIn("HTTPS Enforced : YES", out)
        self.assertIn("301", out)
        self.assertIn("110 ms", out)
        self.assertNotIn("None", out)

    def test_14_format_dossier(self) -> None:
        out = asm.format_dossier(
            {
                "domain": "stripe.com",
                "postureScore": 85,
                "postureGrade": "A-",
                "attackSurfaceRiskTier": "MODERATE",
                "executiveSummary": "stripe.com achieved an overall ASM posture score of 85/100.",
                "sourcesSucceeded": ["tech-stack", "security-headers", "ai-crawler-policy", "redirect-chain", "ct-subdomains"],
                "techStackSummary": {"techCount": 7, "saasSignalCount": 13, "topTechnologies": [{"name": "Cloudflare"}, {"name": "Next.js"}]},
                "securityHeadersSummary": {"securityScore": 84, "grade": "A-", "missingHeaders": ["Permissions-Policy"]},
                "aiCrawlerSummary": {"aiTrainingPosture": "SELECTIVE", "robotsTxtPresent": True, "llmsTxtPresent": True, "securityTxtPresent": True},
                "redirectSummary": {"enforcesHttps": True, "hopCount": 2, "finalUrl": "https://stripe.com/", "idnRiskLevel": "NONE"},
                "ctSubdomainSummary": {"totalUniqueSubdomains": 99, "highValueCount": 7, "wildcardCertCount": 16, "expiringWithin30dCount": 36},
            }
        )
        self.assertIn("85/100", out)
        self.assertIn("Grade: A-", out)
        self.assertIn("MODERATE", out)
        self.assertIn("Cloudflare, Next.js", out)
        self.assertNotIn("None", out)


class TestAlertsWebhooksTrialAndCli(unittest.TestCase):
    def test_15_extract_alert_triggers_headers_and_cookies(self) -> None:
        self.assertEqual(
            asm.extract_alert_triggers("headers", {"grade": "F", "securityScore": 25}),
            [asm.ALERT_LOW_SECURITY_GRADE],
        )
        self.assertEqual(
            asm.extract_alert_triggers("headers", {"grade": "A", "securityScore": 90, "cookieAudit": {"missingSecureCount": 1}}),
            [asm.ALERT_LOW_SECURITY_GRADE],
        )
        self.assertEqual(
            asm.extract_alert_triggers("headers", {"grade": "A", "securityScore": 92, "cookieAudit": {"missingSecureCount": 0}}),
            [],
        )

    def test_16_extract_alert_triggers_subdomains_redirects_ai_and_dossier(self) -> None:
        sub_triggers = asm.extract_alert_triggers(
            "subdomains",
            {
                "highValueSubdomains": [{"subdomain": "admin.example.com", "riskLevel": "CRITICAL"}],
                "expiringWithin30dCount": 3,
            },
        )
        self.assertIn(asm.ALERT_CRITICAL_SUBDOMAIN, sub_triggers)
        self.assertIn(asm.ALERT_CERT_EXPIRING_30D, sub_triggers)

        redir_triggers = asm.extract_alert_triggers(
            "redirects",
            {"enforcesHttps": False, "idnHomographRisk": {"riskLevel": "HIGH"}},
        )
        self.assertIn(asm.ALERT_HTTPS_NOT_ENFORCED, redir_triggers)
        self.assertIn(asm.ALERT_IDN_HOMOGRAPH, redir_triggers)

        ai_triggers = asm.extract_alert_triggers(
            "ai-policy",
            {"aiTrainingPosture": "BLOCKED_ALL", "securityTxt": {"isExpired": True}},
        )
        self.assertIn(asm.ALERT_AI_BLOCKED_ALL, ai_triggers)
        self.assertIn(asm.ALERT_SECURITY_TXT_EXPIRED, ai_triggers)

        dossier_triggers = asm.extract_alert_triggers(
            "dossier",
            {"attackSurfaceRiskTier": "HIGH", "postureGrade": "D"},
        )
        self.assertIn(asm.ALERT_HIGH_RISK_POSTURE, dossier_triggers)

    def test_17_webhook_payload_adapts_discord_vs_slack(self) -> None:
        discord = asm.build_webhook_payload(
            "https://discord.com/api/webhooks/111/aaa",
            "headers",
            [asm.ALERT_LOW_SECURITY_GRADE],
            "Grade F detected",
            {"domain": "legacy.example.com"},
        )
        self.assertIn("content", discord)
        self.assertNotIn("text", discord)
        self.assertIn(asm.ALERT_LOW_SECURITY_GRADE, discord["content"])
        self.assertIn("legacy.example.com", discord["content"])

        slack = asm.build_webhook_payload(
            "https://hooks.slack.com/services/T/B/X",
            "subdomains",
            [asm.ALERT_CRITICAL_SUBDOMAIN],
            "admin subdomain exposed",
            {"domain": "acme.com"},
        )
        self.assertIn("text", slack)
        self.assertIn("[Webin ASM & Tech Stack Scanner Alert: CRITICAL_ATTACK_SURFACE_SUBDOMAIN]", slack["text"])

    def test_18_webhook_fires_on_risky_and_skips_clean(self) -> None:
        risky_res = {
            "preview": True,
            "data": {"ok": True, "domain": "insecure.example.com", "securityScore": 30, "grade": "F"},
        }
        clean_res = {
            "preview": True,
            "data": {"ok": True, "domain": "stripe.com", "securityScore": 92, "grade": "A"},
        }
        with patch.object(asm.WebAsmClient, "get", return_value=(risky_res["data"], risky_res)):
            with patch.object(asm, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = asm.main(["headers", "insecure.example.com", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn(asm.ALERT_LOW_SECURITY_GRADE, err_buf.getvalue())

        with patch.object(asm.WebAsmClient, "get", return_value=(clean_res["data"], clean_res)):
            with patch.object(asm, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                with redirect_stdout(io.StringIO()):
                    rc = asm.main(["headers", "stripe.com", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_not_called()

    def test_19_standalone_trial_key_prints_106_apis_and_supports_json(self) -> None:
        minted = {
            "ok": True,
            "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789",
            "callsIncluded": 25,
            "ttlHours": 24,
            "expiresAt": "2026-12-15T14:30:00.000Z",
            "usageHeader": "X-Webin-Api-Key",
            "worksAcrossAllGateways": 11,
            "paidEndpointsUnlocked": 106,
        }
        with patch.object(asm.WebAsmClient, "mint_trial_key", return_value=minted):
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = asm.main(["--trial-key"])
            self.assertEqual(rc, 0)
            self.assertIn(minted["apiKey"], out_buf.getvalue())
            self.assertIn("106 paid APIs across all 11", out_buf.getvalue())

            json_buf = io.StringIO()
            with redirect_stdout(json_buf):
                rc2 = asm.main(["--trial-key", "--json"])
            self.assertEqual(rc2, 0)
            parsed = json.loads(json_buf.getvalue())
            self.assertEqual(parsed["worksAcrossAllGateways"], 11)
            self.assertEqual(parsed["paidEndpointsUnlocked"], 106)

    def test_20_trial_key_with_subcommand_auto_upgrades_to_paid_route(self) -> None:
        minted = {"ok": True, "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789"}
        captured: dict = {}

        def fake_get(self_client, endpoint, params):
            captured["auth_mode"] = self_client.auth_mode
            captured["api_key"] = self_client.api_key
            captured["endpoint"] = endpoint
            captured["params"] = params
            self_client.last_response_headers = {"x-webin-trial-remaining": "24"}
            return {"ok": True, "domain": "stripe.com", "techCount": 7}, {"ok": True}

        with patch.object(asm.WebAsmClient, "mint_trial_key", return_value=minted):
            with patch.object(asm.WebAsmClient, "get", fake_get):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = asm.main(["tech", "stripe.com", "--trial-key"])
                self.assertEqual(rc, 0)
                self.assertEqual(captured["auth_mode"], "free_trial")
                self.assertEqual(captured["api_key"], minted["apiKey"])
                self.assertEqual(captured["endpoint"], "tech-stack")
                self.assertIn("24 trial calls remaining", buf.getvalue())

    def test_21_cli_dispatch_all_six_subcommands_and_json_flag(self) -> None:
        captured: dict = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"ok": True, "domain": "stripe.com"}, {"preview": True, "ok": True}

        with patch.object(asm.WebAsmClient, "get", fake_get):
            for argv, expected_ep, expected_params in [
                (["tech", "stripe.com", "--json"], "tech-stack", {"domain": "stripe.com"}),
                (["headers", "cloudflare.com"], "security-headers", {"domain": "cloudflare.com"}),
                (["subdomains", "stripe.com", "--limit", "25"], "ct-subdomains", {"domain": "stripe.com", "limit": 25}),
                (["ai-policy", "nytimes.com"], "ai-crawler-policy", {"domain": "nytimes.com"}),
                (["redirects", "http://stripe.com"], "redirect-chain", {"url": "http://stripe.com"}),
                (["dossier", "stripe.com", "--json"], "site-dossier", {"domain": "stripe.com"}),
            ]:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = asm.main(argv)
                self.assertEqual(rc, 0)
                self.assertEqual(captured["endpoint"], expected_ep)
                self.assertEqual(captured["params"], expected_params)
                if "--json" in argv:
                    self.assertTrue(json.loads(buf.getvalue())["ok"])

    def test_22_cli_returns_nonzero_on_runtime_error_and_missing_command(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_missing = asm.main([])
        self.assertEqual(rc_missing, 2)

        with patch.object(asm.WebAsmClient, "get", side_effect=RuntimeError("HTTP 400 SSRF_BLOCKED")):
            err_buf2 = io.StringIO()
            with redirect_stderr(err_buf2):
                rc_err = asm.main(["tech", "169.254.169.254"])
        self.assertEqual(rc_err, 1)
        self.assertIn("SSRF_BLOCKED", err_buf2.getvalue())


if __name__ == "__main__":
    unittest.main()
