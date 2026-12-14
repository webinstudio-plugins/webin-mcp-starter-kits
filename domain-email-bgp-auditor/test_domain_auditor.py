#!/usr/bin/env python3
"""Unit tests for domain_auditor.py (Python stdlib unittest, zero external deps)."""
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
import domain_auditor as da  # noqa: E402


class TestClientRoutingAndAuthModes(unittest.TestCase):
    def test_01_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = da.DomainBgpClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("email-deliverability", {"domain": "stripe.com"})
            self.assertEqual(
                url,
                f"{da.DIRECT_BASE_URL}/v1/preview/net/email-deliverability?domain=stripe.com",
            )
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)
            self.assertIn("webinstudio-domain-email-bgp-auditor", headers["User-Agent"])

    def test_02_webin_api_key_routes_to_paid_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = da.DomainBgpClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request("domain-risk-triage", {"domain": "stripe.com"})
            self.assertEqual(
                url,
                f"{da.DIRECT_BASE_URL}/v1/net/domain-risk-triage?domain=stripe.com",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_PRO_TEST_KEY")

    def test_03_trial_key_routes_to_paid_origin_as_free_trial(self) -> None:
        trial_token = "WEBIN_TRIAL_1797330000_deadbeef_0123456789abcdef"
        with patch.dict(os.environ, {"WEBIN_API_KEY": trial_token}, clear=True):
            client = da.DomainBgpClient()
            self.assertEqual(client.auth_mode, "free_trial")
            url, headers = client.build_request("ip-bgp-intel", {"ip": "1.1.1.1"})
            self.assertEqual(
                url,
                f"{da.DIRECT_BASE_URL}/v1/net/ip-bgp-intel?ip=1.1.1.1",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], trial_token)

    def test_04_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = da.DomainBgpClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("domain-whois", {"domain": "stripe.com"})
            self.assertIn("/v1/preview/net/domain-whois?", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_05_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_domain_key_456"}, clear=True):
            client = da.DomainBgpClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("asn-profile", {"asn": "AS13335"})
            self.assertEqual(
                url,
                f"https://{da.DEFAULT_RAPIDAPI_HOST}/v1/net/asn-profile?asn=AS13335",
            )
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_domain_key_456")
            self.assertEqual(headers["X-RapidAPI-Host"], da.DEFAULT_RAPIDAPI_HOST)

    def test_06_helper_formatters_handle_nulls_and_lists(self) -> None:
        self.assertEqual(da.fmt_int(11416), "11,416")
        self.assertEqual(da.fmt_int(None), "-")
        self.assertEqual(da.fmt_float(31.26), "31.26")
        self.assertEqual(da.fmt_pct(53.85), "53.85%")
        self.assertEqual(da.fmt_bool(True), "YES")
        self.assertEqual(da.fmt_bool(False), "NO")
        self.assertEqual(da.fmt_bool(None), "-")
        self.assertEqual(da.fmt_list([]), "-")
        self.assertEqual(da.fmt_list(["a", "b", "c", "d"], max_items=2), "a, b (+2 more)")


class TestSixFormatters(unittest.TestCase):
    def test_07_format_email_deliverability(self) -> None:
        out = da.format_email(
            {
                "domain": "stripe.com",
                "mailProvider": "Google Workspace",
                "deliverabilityScore": 92,
                "grade": "A",
                "mx": {
                    "present": True,
                    "count": 5,
                    "primaryHost": "aspmx.l.google.com",
                    "records": [{"priority": 10, "host": "aspmx.l.google.com", "ttl": 86400}],
                },
                "spf": {
                    "present": True,
                    "dnsLookupCount": 3,
                    "maxDnsLookups": 10,
                    "exceedsLookupLimit": False,
                    "allQualifier": "SOFT_FAIL",
                },
                "dmarc": {
                    "present": True,
                    "policy": "reject",
                    "subdomainPolicy": "reject",
                    "pct": 100,
                    "hasRua": True,
                },
                "mtaSts": {"present": False},
                "bimi": {"present": False, "hasVmc": False},
                "dkim": {"foundSelectors": ["google"]},
                "remediationActions": ["Publish MTA-STS policy at _mta-sts.stripe.com"],
            }
        )
        self.assertIn("stripe.com", out)
        self.assertIn("92/100 (Grade A)", out)
        self.assertIn("Google Workspace", out)
        self.assertIn("3/10 (OK)", out)
        self.assertIn("p=reject", out)
        self.assertIn("aspmx.l.google.com", out)

    def test_08_format_whois(self) -> None:
        out = da.format_whois(
            {
                "domain": "stripe.com",
                "rdapAvailable": True,
                "registrar": "SafeNames Ltd.",
                "registrarIanaId": "447",
                "registeredAt": "1995-09-12T04:00:00Z",
                "expiresAt": "2027-09-11T04:00:00Z",
                "domainAgeDays": 11416,
                "domainAgeYears": 31.26,
                "daysUntilExpiry": 270,
                "newlyRegisteredFlag": False,
                "transferLockActive": True,
                "deleteLockActive": True,
                "dnssecEnabled": False,
                "dsRecordCount": 0,
                "nameserverProvider": "AWS Route 53",
                "nameservers": ["ns-1087.awsdns-07.org"],
                "statuses": ["client transfer prohibited"],
                "caa": {"issueIssuers": ["amazon.com", "digicert.com"], "iodefTargets": ["mailto:caa@stripe.com"]},
            }
        )
        self.assertIn("SafeNames Ltd.", out)
        self.assertIn("11,416 days", out)
        self.assertIn("Transfer Lock ACTIVE", out)
        self.assertIn("AWS Route 53", out)

    def test_09_format_ip_bgp(self) -> None:
        out = da.format_ip(
            {
                "ip": "1.1.1.1",
                "ipVersion": 4,
                "asn": "AS13335",
                "asHolder": "CLOUDFLARENET - Cloudflare, Inc.",
                "announced": True,
                "announcedPrefix": "1.1.1.0/24",
                "rpkiStatus": "valid",
                "country": "AU",
                "rir": "APNIC",
                "abuseContacts": ["helpdesk@apnic.net"],
                "hostingClassification": "CDN_EDGE_WAF",
                "rdapAllocation": {
                    "networkName": "APNIC-LABS",
                    "handle": "1.1.1.0 - 1.1.1.255",
                    "registrantOrg": "APNICRANDNET",
                },
                "rpkiValidatingRoas": [
                    {"origin": "13335", "prefix": "1.1.1.0/24", "max_length": 24, "validity": "valid"}
                ],
            }
        )
        self.assertIn("AS13335", out)
        self.assertIn("1.1.1.0/24", out)
        self.assertIn("RPKI ROA State : VALID", out)
        self.assertIn("CDN_EDGE_WAF", out)

    def test_10_format_asn_profile(self) -> None:
        out = da.format_asn(
            {
                "asn": "AS13335",
                "holder": "CLOUDFLARENET - Cloudflare, Inc.",
                "announced": True,
                "rir": "ARIN",
                "hostingClassification": "CDN_EDGE_WAF",
                "networkScale": "TIER1_OR_HYPERSCALE",
                "isCloudOrHosting": True,
                "prefixCounts": {"total": 5931, "ipv4": 2737, "ipv6": 3194, "ipv6SharePct": 53.85},
                "ianaBlock": {"range": "13312-15359", "description": "Assigned by ARIN"},
                "sampleIpv4Prefixes": ["104.29.170.0/24"],
                "sampleIpv6Prefixes": ["2400:cb00:ddf7::/48"],
                "abuseContacts": ["abuse@cloudflare.com"],
            }
        )
        self.assertIn("5,931", out)
        self.assertIn("53.85%", out)
        self.assertIn("abuse@cloudflare.com", out)
        self.assertIn("104.29.170.0/24", out)

    def test_11_format_dns_security_audit(self) -> None:
        out = da.format_dns(
            {
                "domain": "stripe.com",
                "dnsSecurityScore": 58,
                "grade": "D",
                "cdnWafHints": ["AWS Route 53"],
                "dnssec": {"enabled": False, "dsRecordCount": 0, "adBitAuthenticated": False},
                "ipv6Readiness": {"enabled": False, "aCount": 2, "aaaaCount": 0, "aRecords": ["198.137.150.41"], "aaaaRecords": []},
                "nameservers": {"count": 4, "redundant": True, "provider": "AWS Route 53", "hosts": ["ns-1087.awsdns-07.org"]},
                "caa": {"configured": True, "issueIssuers": ["amazon.com", "digicert.com"]},
                "emailAuthSummary": {"spfAllQualifier": "SOFT_FAIL", "dmarcPolicy": "reject"},
                "recommendations": ["Enable DNSSEC signing"],
            }
        )
        self.assertIn("58/100 (Grade D)", out)
        self.assertIn("DNSSEC DISABLED", out)
        self.assertIn("AWS Route 53", out)
        self.assertIn("Enable DNSSEC signing", out)

    def test_12_format_triage_handles_missing_fields(self) -> None:
        out = da.format_triage(
            {
                "domain": "stripe.com",
                "riskScore": 0,
                "trustVerdict": "ESTABLISHED_TRUSTED",
                "summary": {
                    "registrar": "SafeNames Ltd.",
                    "domainAgeDays": 11416,
                    "domainAgeYears": 31.26,
                    "daysUntilExpiry": 270,
                    "transferLockActive": True,
                    "mailProvider": "Google Workspace",
                    "emailDeliverabilityScore": 87,
                    "emailDeliverabilityGrade": "A",
                    "dmarcPolicy": "reject",
                    "dnsSecurityScore": 58,
                    "dnsSecurityGrade": "D",
                    "primaryIp": "198.137.150.41",
                    "primaryAsn": "AS15169",
                    "primaryAsHolder": "GOOGLE - Google LLC",
                    "primaryPrefix": "198.137.150.0/24",
                    "primaryRpkiStatus": "valid",
                },
                "signals": [
                    {"factor": "ESTABLISHED_DOMAIN_AGE", "impact": -15, "severity": "POSITIVE", "detail": "Registered 11416 days ago."}
                ],
            }
        )
        self.assertIn("ESTABLISHED_TRUSTED", out)
        self.assertIn("0/100", out)
        self.assertIn("11,416d", out)
        self.assertIn("RPKI: VALID", out)
        self.assertNotIn("None", out)


class TestAlertsWebhooksTrialAndCli(unittest.TestCase):
    def test_13_extract_alert_triggers_phishing_elevated_rpki_and_email_grades(self) -> None:
        self.assertEqual(
            da.extract_alert_triggers("triage", {"trustVerdict": "HIGH_RISK_PHISHING"}),
            ["HIGH_RISK_PHISHING"],
        )
        self.assertEqual(
            da.extract_alert_triggers("triage", {"trustVerdict": "ELEVATED_RISK"}),
            ["ELEVATED_RISK"],
        )
        self.assertEqual(
            da.extract_alert_triggers("ip", {"rpkiStatus": "invalid"}),
            ["RPKI_INVALID"],
        )
        self.assertEqual(
            da.extract_alert_triggers("email", {"grade": "F"}),
            ["EMAIL_GRADE_F"],
        )
        self.assertEqual(
            da.extract_alert_triggers("email", {"grade": "D"}),
            ["EMAIL_GRADE_D"],
        )
        # Combined high-severity triage trigger
        self.assertEqual(
            da.extract_alert_triggers(
                "triage",
                {
                    "trustVerdict": "HIGH_RISK_PHISHING",
                    "summary": {"primaryRpkiStatus": "invalid", "emailDeliverabilityGrade": "F"},
                },
            ),
            ["HIGH_RISK_PHISHING", "RPKI_INVALID", "EMAIL_GRADE_F"],
        )
        # Clean trusted domain + DNS grade D must NOT false-alert
        self.assertEqual(
            da.extract_alert_triggers("dns", {"grade": "D", "dnsSecurityScore": 58}),
            [],
        )
        self.assertEqual(
            da.extract_alert_triggers(
                "triage",
                {
                    "trustVerdict": "ESTABLISHED_TRUSTED",
                    "summary": {"primaryRpkiStatus": "valid", "emailDeliverabilityGrade": "A"},
                },
            ),
            [],
        )

    def test_14_webhook_payload_adapts_discord_vs_slack(self) -> None:
        discord = da.build_webhook_payload(
            "https://discord.com/api/webhooks/111/aaa",
            "triage",
            ["HIGH_RISK_PHISHING", "RPKI_INVALID"],
            "Alert details",
            {"domain": "phish.example"},
        )
        self.assertIn("content", discord)
        self.assertNotIn("text", discord)
        self.assertIn("HIGH_RISK_PHISHING+RPKI_INVALID", discord["content"])
        self.assertIn("target=phish.example", discord["content"])

        slack = da.build_webhook_payload(
            "https://hooks.slack.com/services/T/B/X",
            "email",
            ["EMAIL_GRADE_F"],
            "SPF +all detected",
            {"domain": "weak.example"},
        )
        self.assertIn("text", slack)
        self.assertIn("[Webin Domain/BGP Security Alert: EMAIL_GRADE_F]", slack["text"])

    def test_15_webhook_fires_on_phishing_and_skips_trusted(self) -> None:
        phish_resp = {
            "preview": True,
            "data": {
                "ok": True,
                "domain": "fresh-login.xyz",
                "riskScore": 92,
                "trustVerdict": "HIGH_RISK_PHISHING",
                "summary": {"primaryRpkiStatus": "invalid", "emailDeliverabilityGrade": "F"},
                "signals": [],
            },
        }
        trusted_resp = {
            "preview": True,
            "data": {
                "ok": True,
                "domain": "stripe.com",
                "riskScore": 0,
                "trustVerdict": "ESTABLISHED_TRUSTED",
                "summary": {"primaryRpkiStatus": "valid", "emailDeliverabilityGrade": "A"},
                "signals": [],
            },
        }

        with patch.object(da.DomainBgpClient, "get", return_value=(phish_resp["data"], phish_resp)):
            with patch.object(da, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = da.main(["triage", "fresh-login.xyz", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn("HIGH_RISK_PHISHING+RPKI_INVALID+EMAIL_GRADE_F", err_buf.getvalue())

        with patch.object(da.DomainBgpClient, "get", return_value=(trusted_resp["data"], trusted_resp)):
            with patch.object(da, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf = io.StringIO()
                with redirect_stdout(out_buf):
                    rc = da.main(["triage", "stripe.com", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_not_called()

    def test_16_standalone_trial_key_helper_prints_and_supports_json(self) -> None:
        minted = {
            "ok": True,
            "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789",
            "callsIncluded": 25,
            "ttlHours": 24,
            "expiresAt": "2026-12-15T12:00:00.000Z",
            "usageHeader": "X-Webin-Api-Key",
            "worksAcrossAllGateways": 8,
            "paidEndpointsUnlocked": 88,
        }
        with patch.object(da.DomainBgpClient, "mint_trial_key", return_value=minted):
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = da.main(["--trial-key"])
            self.assertEqual(rc, 0)
            self.assertIn(minted["apiKey"], out_buf.getvalue())
            self.assertIn("88 paid APIs across all 8", out_buf.getvalue())

            json_buf = io.StringIO()
            with redirect_stdout(json_buf):
                rc2 = da.main(["--trial-key", "--json"])
            self.assertEqual(rc2, 0)
            parsed = json.loads(json_buf.getvalue())
            self.assertEqual(parsed["apiKey"], minted["apiKey"])
            self.assertEqual(parsed["worksAcrossAllGateways"], 8)

    def test_17_trial_key_flag_with_subcommand_auto_upgrades_to_paid_route(self) -> None:
        minted = {"ok": True, "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789"}
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["auth_mode"] = self_client.auth_mode
            captured["api_key"] = self_client.api_key
            captured["endpoint"] = endpoint
            captured["params"] = params
            self_client.last_response_headers = {"x-webin-trial-remaining": "24"}
            return {"ok": True, "domain": "stripe.com", "deliverabilityScore": 92, "grade": "A"}, {"ok": True}

        with patch.object(da.DomainBgpClient, "mint_trial_key", return_value=minted):
            with patch.object(da.DomainBgpClient, "get", fake_get):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = da.main(["email", "stripe.com", "--trial-key"])
                self.assertEqual(rc, 0)
                self.assertEqual(captured["auth_mode"], "free_trial")
                self.assertEqual(captured["api_key"], minted["apiKey"])
                self.assertEqual(captured["endpoint"], "email-deliverability")
                self.assertIn("24 trial calls remaining", buf.getvalue())

    def test_18_cli_dispatch_all_subcommands_and_json_flag(self) -> None:
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"ok": True}, {"preview": True, "ok": True}

        with patch.object(da.DomainBgpClient, "get", fake_get):
            for argv, expected_ep, expected_params in [
                (["email", "cloudflare.com", "--dkim-selector", "google", "--json"], "email-deliverability", {"domain": "cloudflare.com", "dkimSelector": "google"}),
                (["whois", "github.com"], "domain-whois", {"domain": "github.com"}),
                (["ip", "8.8.8.8"], "ip-bgp-intel", {"ip": "8.8.8.8"}),
                (["asn", "AS15169"], "asn-profile", {"asn": "AS15169"}),
                (["dns", "cloudflare.com"], "dns-security-audit", {"domain": "cloudflare.com"}),
                (["triage", "stripe.com"], "domain-risk-triage", {"domain": "stripe.com"}),
            ]:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = da.main(argv)
                self.assertEqual(rc, 0)
                self.assertEqual(captured["endpoint"], expected_ep)
                self.assertEqual(captured["params"], expected_params)
                if "--json" in argv:
                    self.assertTrue(json.loads(buf.getvalue())["ok"])

    def test_19_cli_returns_nonzero_on_runtime_error_and_missing_command(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_missing = da.main([])
        self.assertEqual(rc_missing, 2)

        with patch.object(da.DomainBgpClient, "get", side_effect=RuntimeError("HTTP 502 upstream")):
            err_buf2 = io.StringIO()
            with redirect_stderr(err_buf2):
                rc_err = da.main(["email", "stripe.com"])
        self.assertEqual(rc_err, 1)
        self.assertIn("HTTP 502 upstream", err_buf2.getvalue())

    def test_20_webhook_fires_on_email_grade_d_and_rpki_invalid(self) -> None:
        weak_email = {"preview": True, "data": {"ok": True, "domain": "weak.example", "grade": "D", "deliverabilityScore": 52}}
        bad_ip = {"preview": True, "data": {"ok": True, "ip": "198.51.100.77", "rpkiStatus": "invalid"}}

        with patch.object(da.DomainBgpClient, "get", return_value=(weak_email["data"], weak_email)):
            with patch.object(da, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    rc = da.main(["email", "weak.example", "--webhook", "https://discord.com/api/webhooks/1/2"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()

        with patch.object(da.DomainBgpClient, "get", return_value=(bad_ip["data"], bad_ip)):
            with patch.object(da, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    rc = da.main(["ip", "198.51.100.77", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()


if __name__ == "__main__":
    unittest.main()
