"""Unit, Stdio Subprocess, and Optional Live E2E Tests for webin_mcp_bridge.py.

Run unit tests:
  python -m unittest discover -s webin-mcp-bridge -v

Run with live E2E gateway tests:
  WEBIN_RUN_LIVE_E2E=1 python -m unittest discover -s webin-mcp-bridge -v
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

BRIDGE_DIR = Path(__file__).resolve().parent
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

import webin_mcp_bridge as bridge  # noqa: E402

POLAR_PRO_URL = (
    "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
)


class TestCatalogAndSchemas(unittest.TestCase):
    def test_all_13_gateways_and_122_apis_covered(self) -> None:
        self.assertEqual(bridge.TOTAL_GATEWAYS, 13)
        self.assertEqual(bridge.TOTAL_PAID_APIS, 122)
        tools = bridge.get_mcp_tools_list()
        self.assertEqual(len(tools), 20)
        tool_names = {t["name"] for t in tools}
        self.assertIn("webin_due_diligence_dossier", tool_names)
        self.assertIn("webin_pre_deploy_safety_check", tool_names)
        self.assertIn("webin_sec_13f_qoq_diff", tool_names)
        self.assertIn("webin_sec_form4_insider_buys", tool_names)
        self.assertIn("webin_security_headers_compat", tool_names)
        self.assertIn("webin_security_headers_batch", tool_names)

        covered = {
            spec["gatewayKey"] for spec in bridge.TOOL_SPECS if spec.get("gatewayKey")
        }
        self.assertEqual(covered, set(bridge.GATEWAYS.keys()))

        for tool in tools:
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertIs(tool["annotations"]["readOnlyHint"], True)

        self.assertEqual(bridge.UPGRADE_LINKS["polarAllAccess19"], POLAR_PRO_URL)
        self.assertEqual(bridge.API_BASE_URL, "https://api.webinstudio.co.kr")
        self.assertEqual(bridge.TRIAL_PROVISION_URL, "https://api.webinstudio.co.kr/v1/trial-key")
        self.assertEqual(bridge.KEY_VALIDATE_URL, "https://api.webinstudio.co.kr/v1/status/ai-failover")
        self.assertEqual(bridge.UPGRADE_LINKS["x402Manifest"], "https://api.webinstudio.co.kr/.well-known/x402.json")
        for gw_key, gw in bridge.GATEWAYS.items():
            self.assertEqual(gw["baseUrl"], "https://api.webinstudio.co.kr", f"Gateway {gw_key} must use custom domain")
            self.assertNotIn("workers.dev", gw["baseUrl"])

    def test_composite_mode_auto_inference(self) -> None:
        sec_path, _ = bridge.TOOL_SPEC_MAP["webin_sec_edgar_intel"]["resolver"](
            {"manager": "berkshire"}
        )
        self.assertEqual(sec_path, "/v1/sec/13f-holdings")

        kyb_path, _ = bridge.TOOL_SPEC_MAP["webin_kyb_ofac_screen"]["resolver"](
            {"address": "0x098B716B8Aaf21512996dC57EB0615e2383E2f96"}
        )
        self.assertEqual(kyb_path, "/v1/kyb/wallet-sanctions")

        cve_sbom_path, cve_sbom_body = bridge.TOOL_SPEC_MAP["webin_cve_kev_triage"]["resolver"](
            {"mode": "repo_sbom_audit", "packages": ["npm:lodash@4.17.20"]}
        )
        self.assertEqual(cve_sbom_path, "/v1/vuln/sbom-batch")
        self.assertEqual(cve_sbom_body["packages"], ["npm:lodash@4.17.20"])

        cve_auto_path, _ = bridge.TOOL_SPEC_MAP["webin_cve_kev_triage"]["resolver"](
            {"packages": ["PyPI:urllib3@1.26.4"]}
        )
        self.assertEqual(cve_auto_path, "/v1/vuln/sbom-batch")

        x402_path, x402_body = bridge.TOOL_SPEC_MAP["webin_saas_ai_market_intel"][
            "resolver"
        ]({"vendor": "Linear", "pricingUrl": "https://linear.app/pricing"})
        self.assertEqual(x402_path, "/v1/saas-pricing")
        self.assertEqual(
            x402_body["targets"][0]["pricingUrl"], "https://linear.app/pricing"
        )

        st_fn = bridge.TOOL_SPEC_MAP["webin_cloud_status_radar"]["resolver"]
        self.assertEqual(st_fn({})[0], "/v1/status/ai-failover")
        self.assertEqual(st_fn({"vendor": "openai"})[0], "/v1/status/vendor")
        self.assertEqual(st_fn({"vendors": "openai,anthropic"})[0], "/v1/status/stack-health")
        self.assertEqual(st_fn({"category": "ai"})[0], "/v1/status/incidents-feed")
        self.assertEqual(st_fn({"hours": 24})[0], "/v1/status/internet-outages")
        self.assertEqual(st_fn({"url": "https://stripe.com"})[0], "/v1/status/endpoint-probe")


class TestAutoTrialAndConversion(unittest.TestCase):
    def test_env_key_takes_precedence_over_cache_and_provision(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cred_path = Path(td) / "credentials.json"
            calls = []

            def fake_post(url, payload, headers, timeout):
                calls.append(url)
                raise AssertionError("Should not mint trial key when WEBIN_API_KEY set")

            mgr = bridge.CredentialManager(
                env={"WEBIN_API_KEY": "WEBIN_PRO_python_test_9999"},
                credentials_path=cred_path,
                http_post=fake_post,
            )
            res = mgr.resolve_api_key()
            self.assertTrue(res["ok"])
            self.assertEqual(res["authSource"], "env_pro_key")
            self.assertFalse(res["isTrial"])
            self.assertEqual(len(calls), 0)

    def test_auto_provisions_caches_and_reuses_trial_key(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cred_path = Path(td) / "credentials.json"
            future_sec = int(time.time()) + 86400
            fake_key = f"WEBIN_TRIAL_{future_sec}_abcdef12_0123456789abcdef"
            mint_calls = []

            def fake_post(url, payload, headers, timeout):
                mint_calls.append(url)
                return (
                    200,
                    {"x-webin-trial-remaining": "25"},
                    json.dumps(
                        {
                            "ok": True,
                            "apiKey": fake_key,
                            "callsIncluded": 25,
                            "worksAcrossAllGateways": 12,
                            "paidEndpointsUnlocked": 112,
                        }
                    ),
                )

            mgr = bridge.CredentialManager(
                env={}, credentials_path=cred_path, http_post=fake_post
            )
            first = mgr.resolve_api_key()
            self.assertTrue(first["ok"])
            self.assertEqual(first["apiKey"], fake_key)
            self.assertTrue(first["newlyProvisioned"])
            self.assertTrue(cred_path.exists())
            self.assertEqual(len(mint_calls), 1)

            second = mgr.resolve_api_key()
            self.assertTrue(second["ok"])
            self.assertEqual(second["apiKey"], fake_key)
            self.assertEqual(second["authSource"], "cached_trial_key")
            self.assertEqual(len(mint_calls), 1)

    def test_low_trial_and_402_429_attach_polar_upgrade_cta(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cred_path = Path(td) / "credentials.json"
            future_sec = int(time.time()) + 86400
            trial_key = f"WEBIN_TRIAL_{future_sec}_12345678_0123456789abcdef"

            # Low remaining <= 5 on HTTP 200
            def low_post(url, payload, headers, timeout):
                self.assertEqual(url, "https://api.webinstudio.co.kr/v1/vuln/cve-triage")
                self.assertEqual(headers["X-Webin-Api-Key"], trial_key)
                self.assertEqual(headers["X-API-Key"], trial_key)
                return (
                    200,
                    {"x-webin-auth-mode": "free-trial", "x-webin-trial-remaining": "4"},
                    json.dumps({"ok": True, "cveId": "CVE-2021-44228"}),
                )

            srv_low = bridge.WebinMcpBridgeServer(
                env={"WEBIN_API_KEY": trial_key},
                credentials_path=cred_path,
                http_post=low_post,
            )
            resp_low = srv_low.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "webin_cve_kev_triage",
                        "arguments": {"cve": "CVE-2021-44228"},
                    },
                }
            )
            assert resp_low is not None
            self.assertFalse(resp_low["result"]["isError"])
            txt_low = resp_low["result"]["content"][0]["text"]
            self.assertIn(POLAR_PRO_URL, txt_low)
            self.assertIn("10,000 calls/mo", txt_low)

            # HTTP 402 and HTTP 429 conversion CTA
            for code in (402, 429):
                def err_post(url, payload, headers, timeout, _code=code):
                    return (
                        _code,
                        {},
                        json.dumps({"ok": False, "code": "trial_limit_reached"}),
                    )

                srv_err = bridge.WebinMcpBridgeServer(
                    env={"WEBIN_API_KEY": trial_key},
                    credentials_path=cred_path,
                    http_post=err_post,
                )
                resp_err = srv_err.handle_message(
                    {
                        "jsonrpc": "2.0",
                        "id": code,
                        "method": "tools/call",
                        "params": {
                            "name": "webin_web_asm_techstack",
                            "arguments": {"domain": "stripe.com"},
                        },
                    }
                )
                assert resp_err is not None
                self.assertTrue(resp_err["result"]["isError"])
                txt = resp_err["result"]["content"][0]["text"]
                self.assertIn(POLAR_PRO_URL, txt)
                self.assertIn("rapidapi.com", txt)
                self.assertIn("mcpize.com", txt)
                self.assertIn("eip155:8453", txt)

    def test_mcp_stdio_subprocess_roundtrip(self) -> None:
        script = str(BRIDGE_DIR / "webin_mcp_bridge.py")
        stdin_payload = "\n".join(
            [
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "ping"}),
                json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}),
            ]
        ) + "\n"
        proc = subprocess.run(
            [sys.executable, script],
            input=stdin_payload,
            text=True,
            capture_output=True,
            timeout=15,
            check=True,
        )
        lines = [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0]["result"]["serverInfo"]["name"], "webin-mcp")
        self.assertEqual(lines[0]["result"]["serverInfo"]["version"], "1.4.0")
        self.assertEqual(lines[1]["result"], {})
        self.assertEqual(len(lines[2]["result"]["tools"]), 20)


class TestV140InstallerDemoCompositesSkillsSetKeyAndSuites(unittest.TestCase):
    def test_version_1_4_0_parity(self) -> None:
        self.assertEqual(bridge.BRIDGE_VERSION, "1.4.0")
        self.assertEqual(bridge.__version__, "1.4.0")
        pyproject_txt = (BRIDGE_DIR / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('version = "1.4.0"', pyproject_txt)
        pkg_json = json.loads((BRIDGE_DIR / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg_json["version"], "1.4.0")
        readme_txt = (BRIDGE_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- mcp-name: io.github.webinstudio-plugins/webin-all-access-mcp -->", readme_txt)
        self.assertIn("https://api.webinstudio.co.kr", readme_txt)
        self.assertNotIn("workers.dev", readme_txt)
        self.assertIn("$19/mo", readme_txt)
        self.assertNotIn("$89/mo", readme_txt)
        self.assertNotIn("Gateway `#15`", readme_txt)
        self.assertNotIn("Gateway `#17`", readme_txt)
        self.assertIn("--install-skill", readme_txt)
        self.assertIn("--set-key", readme_txt)
        self.assertIn("--suite", readme_txt)

        proc = subprocess.run(
            [sys.executable, str(BRIDGE_DIR / "webin_mcp_bridge.py"), "--version"],
            text=True,
            capture_output=True,
            timeout=15,
            check=True,
        )
        self.assertIn("webin-mcp 1.4.0", proc.stdout)

    def test_install_dry_run_all_four_clients_and_platforms(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td) / "home"
            cwd = Path(td) / "project"
            home.mkdir()
            cwd.mkdir()

            # Cross-platform Claude Desktop path resolution
            mac = bridge.resolve_client_config_spec("claude", platform="darwin", home_dir=home, cwd=cwd)
            self.assertTrue(str(mac["configPath"]).endswith(os.path.join("Application Support", "Claude", "claude_desktop_config.json")))
            win = bridge.resolve_client_config_spec(
                "claude",
                platform="win32",
                env={"APPDATA": str(Path(td) / "Roaming")},
                home_dir=home,
                cwd=cwd,
            )
            self.assertTrue(str(win["configPath"]).endswith(os.path.join("Roaming", "Claude", "claude_desktop_config.json")))
            lin = bridge.resolve_client_config_spec(
                "claude",
                platform="linux",
                env={"XDG_CONFIG_HOME": str(Path(td) / "xdg")},
                home_dir=home,
                cwd=cwd,
            )
            self.assertTrue(str(lin["configPath"]).endswith(os.path.join("xdg", "Claude", "claude_desktop_config.json")))

            for client_name, expected_root in [
                ("claude", "mcpServers"),
                ("cursor", "mcpServers"),
                ("windsurf", "mcpServers"),
                ("vscode", "servers"),
            ]:
                res = bridge.install_client_config(
                    client_name,
                    dry_run=True,
                    home_dir=home,
                    cwd=cwd,
                    env={},
                    credentials_path=Path(td) / "creds.json",
                )
                self.assertTrue(res["ok"])
                self.assertTrue(res["dryRun"])
                self.assertEqual(res["rootKey"], expected_root)
                self.assertEqual(res["serverName"], "webin-studio")
                self.assertEqual(res["serverEntry"]["command"], "uvx")
                self.assertEqual(res["serverEntry"]["args"], ["webin-mcp"])
                if client_name == "vscode":
                    self.assertEqual(res["serverEntry"]["type"], "stdio")
                self.assertFalse(Path(res["configPath"]).exists(), "dry-run must not write config file")
                report = bridge.format_install_report(res)
                self.assertIn("DRY RUN", report)
                self.assertIn(POLAR_PRO_URL, report)

    def test_install_temp_dir_real_json_merge_preserves_servers_and_creates_bak(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td) / "home"
            cred_path = Path(td) / "credentials.json"
            cursor_cfg = home / ".cursor" / "mcp.json"
            cursor_cfg.parent.mkdir(parents=True)

            original_obj = {
                "theme": "obsidian",
                "mcpServers": {
                    "filesystem": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem"]},
                    "github": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-github"]},
                },
            }
            original_raw = json.dumps(original_obj, indent=2) + "\n"
            cursor_cfg.write_text(original_raw, encoding="utf-8")

            future_sec = int(time.time()) + 86400
            fake_key = f"WEBIN_TRIAL_{future_sec}_cafe1234_0123456789abcdef"
            mint_calls = []

            def fake_post(url, payload, headers, timeout):
                mint_calls.append(url)
                return (
                    200,
                    {},
                    json.dumps({"ok": True, "apiKey": fake_key, "callsIncluded": 25}),
                )

            res = bridge.install_client_config(
                "cursor",
                dry_run=False,
                home_dir=home,
                env={},
                credentials_path=cred_path,
                http_post=fake_post,
            )
            self.assertTrue(res["ok"])
            self.assertEqual(len(mint_calls), 1)
            self.assertTrue(cred_path.exists())
            self.assertEqual(res["auth"]["status"], "auto_provisioned_trial_key")
            self.assertEqual(set(res["preservedServers"]), {"filesystem", "github"})

            bak_path = Path(f"{cursor_cfg}.bak")
            self.assertTrue(bak_path.exists(), "Expected .bak backup file to be created")
            self.assertEqual(bak_path.read_text(encoding="utf-8"), original_raw)

            merged = json.loads(cursor_cfg.read_text(encoding="utf-8"))
            self.assertEqual(merged["theme"], "obsidian")
            self.assertEqual(merged["mcpServers"]["filesystem"], original_obj["mcpServers"]["filesystem"])
            self.assertEqual(merged["mcpServers"]["github"], original_obj["mcpServers"]["github"])
            self.assertEqual(
                merged["mcpServers"]["webin-studio"],
                {"command": "uvx", "args": ["webin-mcp"]},
            )

            report = bridge.format_install_report(res)
            self.assertIn("INSTALLED", report)
            self.assertIn(".bak", report)
            self.assertIn(POLAR_PRO_URL, report)

    def test_install_refuses_corrupt_json_without_overwriting(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad_cfg = Path(td) / "mcp.json"
            bad_cfg.write_text("{not-valid-json", encoding="utf-8")
            res = bridge.install_client_config(
                "claude",
                config_path=bad_cfg,
                skip_trial=True,
                env={},
            )
            self.assertFalse(res["ok"])
            self.assertEqual(res["error"], "INVALID_EXISTING_JSON")
            self.assertEqual(bad_cfg.read_text(encoding="utf-8"), "{not-valid-json")

    def test_install_cli_subprocess_dry_run(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(BRIDGE_DIR / "webin_mcp_bridge.py"), "--install", "claude", "--dry-run", "--json"],
            text=True,
            capture_output=True,
            timeout=15,
            check=True,
        )
        parsed = json.loads(proc.stdout)
        self.assertTrue(parsed["ok"])
        self.assertTrue(parsed["dryRun"])
        self.assertEqual(parsed["client"], "claude")
        self.assertEqual(parsed["serverEntry"], {"command": "uvx", "args": ["webin-mcp"]})

    def test_demo_trial_and_preview_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cred_path = Path(td) / "credentials.json"
            future_sec = int(time.time()) + 86400
            fake_key = f"WEBIN_TRIAL_{future_sec}_deadbeef_0123456789abcdef"

            def fake_post(url, payload, headers, timeout):
                if "/v1/trial-key" in url:
                    return (200, {}, json.dumps({"ok": True, "apiKey": fake_key, "callsIncluded": 25}))
                if "/v1/sec/13f-holdings" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "24"},
                        json.dumps(
                            {
                                "ok": True,
                                "managerName": "BERKSHIRE HATHAWAY INC",
                                "totalPortfolioValueUsd": 304196581325,
                                "totalUniquePositions": 30,
                                "reportDate": "2026-09-30",
                                "holdings": [{"issuer": "APPLE INC"}],
                            }
                        ),
                    )
                if "/v1/asm/tech-stack" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "23"},
                        json.dumps(
                            {
                                "ok": True,
                                "domain": "stripe.com",
                                "techCount": 12,
                                "technologies": [{"name": "Stripe"}, {"name": "Cloudflare"}],
                            }
                        ),
                    )
                if "/v1/geo/supply-chain-risk" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "22"},
                        json.dumps(
                            {
                                "ok": True,
                                "location": {"name": "Busan", "countryCode": "KR"},
                                "disruptionScore": 4,
                                "disruptionTier": "LOW",
                            }
                        ),
                    )
                raise AssertionError(f"Unexpected POST URL: {url}")

            res = bridge.run_live_demo(
                env={},
                credentials_path=cred_path,
                http_post=fake_post,
            )
            self.assertTrue(res["ok"])
            self.assertEqual(res["passedCount"], 3)
            self.assertEqual(res["totalCalls"], 3)
            report = bridge.format_demo_report(res)
            self.assertIn("BERKSHIRE HATHAWAY INC", report)
            self.assertIn("$304.20B", report)
            self.assertIn("stripe.com", report)
            self.assertIn("Busan, KR", report)
            self.assertIn("uvx webin-mcp --install claude", report)
            self.assertIn(POLAR_PRO_URL, report)

            # Verify automatic fallback to /v1/preview/... when trial provisioning hits HTTP 429
            def rate_limited_post(url, payload, headers, timeout):
                return (429, {}, json.dumps({"ok": False, "code": "trial_ip_limit_reached"}))

            def preview_get(url, headers, timeout):
                if "/v1/preview/sec/13f-holdings" in url:
                    return (
                        200,
                        {},
                        json.dumps({"preview": True, "data": {"ok": True, "managerName": "BERKSHIRE HATHAWAY INC", "totalUniquePositions": 30}}),
                    )
                if "/v1/preview/asm/tech-stack" in url:
                    return (
                        200,
                        {},
                        json.dumps({"preview": True, "data": {"ok": True, "domain": "stripe.com", "technologies": [{"name": "Stripe"}]}}),
                    )
                if "/v1/preview/geo/supply-chain-risk" in url:
                    return (
                        200,
                        {},
                        json.dumps({"preview": True, "data": {"ok": True, "location": {"name": "Busan", "countryCode": "KR"}, "disruptionScore": 5, "disruptionTier": "LOW"}}),
                    )
                raise AssertionError(f"Unexpected GET URL: {url}")

            res_fallback = bridge.run_live_demo(
                env={},
                credentials_path=Path(td) / "fresh_creds.json",
                http_post=rate_limited_post,
                http_get=preview_get,
            )
            self.assertTrue(res_fallback["ok"])
            self.assertEqual(res_fallback["auth"]["mode"], "free_preview_fallback")
            self.assertTrue(all(c["mode"] == "preview" for c in res_fallback["calls"]))

    def test_composite_due_diligence_dossier_fuses_4_gateways(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cred_path = Path(td) / "credentials.json"
            future_sec = int(time.time()) + 86400
            trial_key = f"WEBIN_TRIAL_{future_sec}_aaaabbbb_0123456789abcdef"
            called_urls: list[str] = []

            def fake_post(url, payload, headers, timeout):
                called_urls.append(url)
                if "/v1/sec/financials" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "20"},
                        json.dumps(
                            {
                                "ok": True,
                                "ticker": "NVDA",
                                "cik": "0001045810",
                                "companyName": "NVIDIA CORP",
                                "latest": {
                                    "form": "10-K",
                                    "periodEnd": "2026-01-25",
                                    "revenueUsd": 215938000000,
                                    "netIncomeUsd": 120067000000,
                                },
                            }
                        ),
                    )
                if "/v1/kyb/screen-entity" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "19"},
                        json.dumps(
                            {
                                "ok": True,
                                "verdict": "CLEAR",
                                "riskScore": 0,
                                "subject": {"resolvedLegalName": "NVIDIA CORPORATION", "lei": "549300S4KLFTLO7GSQ80"},
                                "sanctionsScreening": {"matchCount": 0},
                                "findings": [],
                                "auditReceipt": {"sha256": "abc123def456"},
                            }
                        ),
                    )
                if "/v1/asm/site-dossier" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "18"},
                        json.dumps(
                            {
                                "ok": True,
                                "domain": "nvidia.com",
                                "postureScore": 72,
                                "postureGrade": "B",
                                "attackSurfaceRiskTier": "LOW",
                                "techStackSummary": {"techCount": 4, "technologies": [{"name": "Cloudflare"}]},
                                "securityHeadersSummary": {"grade": "B"},
                            }
                        ),
                    )
                if "/v1/net/domain-risk-triage" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "17"},
                        json.dumps(
                            {
                                "ok": True,
                                "domain": "nvidia.com",
                                "trustVerdict": "ESTABLISHED_TRUSTED",
                                "riskScore": 0,
                                "emailAuth": {"grade": "A"},
                                "dnsSecurity": {"dnssecEnabled": True},
                                "primaryIpBgp": {"asn": "AS11414", "rpkiStatus": "valid"},
                                "signals": [{"factor": "ESTABLISHED_DOMAIN_AGE", "detail": "33.6 years"}],
                            }
                        ),
                    )
                raise AssertionError(f"Unexpected URL: {url}")

            srv = bridge.WebinMcpBridgeServer(
                env={"WEBIN_API_KEY": trial_key},
                credentials_path=cred_path,
                http_post=fake_post,
            )
            resp = srv.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 77,
                    "method": "tools/call",
                    "params": {
                        "name": "webin_due_diligence_dossier",
                        "arguments": {"ticker": "NVDA", "domain": "nvidia.com"},
                    },
                }
            )
            assert resp is not None
            self.assertFalse(resp["result"]["isError"])
            self.assertEqual(len(called_urls), 4)
            data = json.loads(resp["result"]["content"][0]["text"])
            self.assertEqual(data["workflow"], "due_diligence_dossier")
            self.assertEqual(data["overallVerdict"], "LOW_RISK")
            self.assertEqual(data["subject"]["cik"], "0001045810")
            self.assertEqual(data["pillars"]["kybCompliance"]["lei"], "549300S4KLFTLO7GSQ80")
            self.assertEqual(data["pillars"]["webAsmPosture"]["postureGrade"], "B")
            self.assertEqual(data["pillars"]["domainEmailSecurity"]["trustVerdict"], "ESTABLISHED_TRUSTED")
            self.assertEqual(data["efficiency"]["gatewaysFused"], 4)
            self.assertEqual(data["efficiency"]["sequentialCallsSaved"], 3)
            self.assertIn("$215.94B", data["executiveSummary"])

            # Verify SANCTIONS_BLOCK on OFAC hit
            def sanctioned_post(url, payload, headers, timeout):
                if "/v1/kyb/screen-entity" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "15"},
                        json.dumps(
                            {
                                "ok": True,
                                "verdict": "SANCTIONS_MATCH",
                                "riskScore": 98,
                                "sanctionsScreening": {"matchCount": 2},
                            }
                        ),
                    )
                return fake_post(url, payload, headers, timeout)

            srv_sanc = bridge.WebinMcpBridgeServer(
                env={"WEBIN_API_KEY": trial_key},
                credentials_path=cred_path,
                http_post=sanctioned_post,
            )
            sanc_resp = srv_sanc.execute_tool_call(
                "webin_due_diligence_dossier", {"company_name": "Lazarus Group", "domain": "example.com"}
            )
            sanc_data = json.loads(sanc_resp["content"][0]["text"])
            self.assertEqual(sanc_data["overallVerdict"], "SANCTIONS_BLOCK")
            self.assertGreaterEqual(sanc_data["compositeRiskScore"], 95)

    def test_composite_pre_deploy_safety_check_go_warn_block(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cred_path = Path(td) / "credentials.json"
            future_sec = int(time.time()) + 86400
            trial_key = f"WEBIN_TRIAL_{future_sec}_ccccdddd_0123456789abcdef"

            # 1. WARN case: OpenAI MINOR_OUTAGE -> failover to anthropic + clean package + Grade A OpenSSF
            def warn_post(url, payload, headers, timeout):
                if "/v1/status/stack-health" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "14"},
                        json.dumps(
                            {
                                "ok": True,
                                "availabilityScore": 92,
                                "blastRadiusTier": "AMBER",
                                "healthyCount": 4,
                                "totalChecked": 6,
                                "affectedVendors": [{"slug": "openai", "statusVerdict": "MINOR_OUTAGE"}],
                                "vendors": [
                                    {"slug": "openai", "statusVerdict": "MINOR_OUTAGE"},
                                    {"slug": "anthropic", "statusVerdict": "HEALTHY"},
                                ],
                            }
                        ),
                    )
                if "/v1/vuln/package-audit" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "13"},
                        json.dumps({"ok": True, "vulnerabilitiesCount": 0, "kevCount": 0}),
                    )
                if "/v1/oss/supply-chain-triage" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "12"},
                        json.dumps(
                            {
                                "ok": True,
                                "ecosystem": "npm",
                                "name": "express",
                                "trustScore": 93,
                                "agentInstallDecision": "ALLOW",
                                "openssfScorecard": {"score": 8.9, "postureGrade": "A"},
                            }
                        ),
                    )
                raise AssertionError(f"Unexpected URL: {url}")

            srv_warn = bridge.WebinMcpBridgeServer(
                env={"WEBIN_API_KEY": trial_key},
                credentials_path=cred_path,
                http_post=warn_post,
            )
            warn_res = srv_warn.execute_tool_call(
                "webin_pre_deploy_safety_check",
                {
                    "vendors": "openai,anthropic,cloudflare",
                    "preferred_llm": "openai",
                    "packages": ["npm:express@5.3.0"],
                },
            )
            self.assertFalse(warn_res["isError"])
            warn_data = json.loads(warn_res["content"][0]["text"])
            self.assertEqual(warn_data["verdict"], "WARN")
            self.assertEqual(warn_data["recommendedLlmProvider"], "anthropic")
            self.assertEqual(warn_data["pillars"]["ossSupplyChain"]["openssfScore"], 8.9)
            self.assertEqual(warn_data["efficiency"]["gatewaysFused"], 3)

            # 2. BLOCK case: Active CISA KEV CVE-2021-44228 + OpenSSF scorecard
            def block_post(url, payload, headers, timeout):
                if "/v1/status/ai-failover" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "10"},
                        json.dumps(
                            {
                                "ok": True,
                                "routingVerdict": "ALL_PRIMARY_HEALTHY",
                                "recommendedLlmProvider": "anthropic",
                                "degradedVendors": [],
                                "healthyCount": 6,
                                "totalVendorsChecked": 6,
                            }
                        ),
                    )
                if "/v1/vuln/cve-triage" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "9"},
                        json.dumps(
                            {
                                "ok": True,
                                "cveId": "CVE-2021-44228",
                                "inCisaKev": True,
                                "priorityTier": "P0_ACTIVE_KEV",
                                "cvss": {"score": 10.0},
                                "epss": {"score": 0.94},
                            }
                        ),
                    )
                if "/v1/oss/openssf-scorecard" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "8"},
                        json.dumps({"ok": True, "repo": "github.com/expressjs/express", "score": 8.9, "postureGrade": "A"}),
                    )
                raise AssertionError(f"Unexpected URL: {url}")

            srv_block = bridge.WebinMcpBridgeServer(
                env={"WEBIN_API_KEY": trial_key},
                credentials_path=cred_path,
                http_post=block_post,
            )
            block_res = srv_block.execute_tool_call(
                "webin_pre_deploy_safety_check",
                {"cves": ["CVE-2021-44228"], "repo": "github.com/expressjs/express"},
            )
            block_data = json.loads(block_res["content"][0]["text"])
            self.assertEqual(block_data["verdict"], "BLOCK")
            self.assertTrue(any("CVE-2021-44228" in b for b in block_data["blockers"]))

            # 3. GO case: all healthy + no KEV + good OpenSSF
            def go_post(url, payload, headers, timeout):
                if "/v1/status/ai-failover" in url:
                    return (
                        200,
                        {"x-webin-trial-remaining": "18"},
                        json.dumps(
                            {
                                "ok": True,
                                "routingVerdict": "ALL_PRIMARY_HEALTHY",
                                "recommendedLlmProvider": "openai",
                                "degradedVendors": [],
                            }
                        ),
                    )
                if "/v1/vuln/cisa-kev-feed" in url:
                    return (200, {"x-webin-trial-remaining": "17"}, json.dumps({"ok": True, "catalogTotal": 1826, "vulnerabilities": []}))
                if "/v1/oss/openssf-scorecard" in url:
                    return (200, {"x-webin-trial-remaining": "16"}, json.dumps({"ok": True, "score": 8.9, "postureGrade": "A"}))
                raise AssertionError(f"Unexpected URL: {url}")

            srv_go = bridge.WebinMcpBridgeServer(
                env={"WEBIN_API_KEY": trial_key},
                credentials_path=cred_path,
                http_post=go_post,
            )
            go_res = srv_go.execute_tool_call(
                "webin_pre_deploy_safety_check", {"repo": "github.com/expressjs/express"}
            )
            go_data = json.loads(go_res["content"][0]["text"])
            self.assertEqual(go_data["verdict"], "GO")
            self.assertEqual(go_data["blockers"], [])
            self.assertEqual(go_data["warnings"], [])

    def test_install_skill_claude_cursor_codex_and_idempotent_agents_md(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td) / "workspace"
            home = Path(td) / "home"
            cwd.mkdir()
            home.mkdir()

            # Dry run installs nothing on disk
            dry = bridge.install_agent_skill("all", dry_run=True, cwd=cwd, home_dir=home)
            self.assertTrue(dry["ok"])
            self.assertEqual(len(dry["installed"]), 3)
            self.assertFalse((cwd / ".claude" / "skills" / "webin-intelligence" / "SKILL.md").exists())
            self.assertFalse((cwd / ".cursor" / "rules" / "webin-intelligence.mdc").exists())
            self.assertFalse((cwd / "AGENTS.md").exists())

            # Pre-seed AGENTS.md to verify non-destructive managed-block merge + .bak backup
            agents_md = cwd / "AGENTS.md"
            agents_md.write_text("# My Repo Instructions\n- Keep tests green.\n", encoding="utf-8")

            real = bridge.install_agent_skill("all", dry_run=False, cwd=cwd, home_dir=home)
            self.assertTrue(real["ok"])
            claude_file = cwd / ".claude" / "skills" / "webin-intelligence" / "SKILL.md"
            cursor_file = cwd / ".cursor" / "rules" / "webin-intelligence.mdc"
            self.assertTrue(claude_file.exists())
            self.assertTrue(cursor_file.exists())
            self.assertTrue(Path(f"{agents_md}.bak").exists())

            claude_txt = claude_file.read_text(encoding="utf-8")
            cursor_txt = cursor_file.read_text(encoding="utf-8")
            agents_txt = agents_md.read_text(encoding="utf-8")
            self.assertIn("name: webin-intelligence", claude_txt)
            self.assertIn("webin_due_diligence_dossier", claude_txt)
            self.assertIn("alwaysApply: false", cursor_txt)
            self.assertIn("webin_pre_deploy_safety_check", cursor_txt)
            self.assertIn("# My Repo Instructions", agents_txt)
            self.assertIn(bridge.SKILL_BLOCK_START, agents_txt)

            # Re-running codex install updates managed block idempotently (no duplicate start markers)
            again = bridge.install_agent_skill("codex", dry_run=False, cwd=cwd, home_dir=home)
            self.assertTrue(again["ok"])
            self.assertEqual(again["installed"][0]["action"], "updated_managed_block")
            agents_txt_2 = agents_md.read_text(encoding="utf-8")
            self.assertEqual(agents_txt_2.count(bridge.SKILL_BLOCK_START), 1)
            self.assertIn("# My Repo Instructions", agents_txt_2)

            # Verify --install automatically surfaces --install-skill hint
            inst = bridge.install_client_config("cursor", dry_run=True, home_dir=home, cwd=cwd, env={})
            self.assertEqual(inst["skillInstallHint"], "uvx webin-mcp --install-skill cursor")
            self.assertIn("--install-skill cursor", bridge.format_install_report(inst))

            # CLI subprocess check
            proc = subprocess.run(
                [sys.executable, str(BRIDGE_DIR / "webin_mcp_bridge.py"), "--install-skill", "cursor", "--dry-run", "--json"],
                text=True,
                capture_output=True,
                timeout=15,
                check=True,
            )
            parsed = json.loads(proc.stdout)
            self.assertTrue(parsed["ok"])
            self.assertEqual(parsed["target"], "cursor")
            self.assertEqual(len(parsed["installed"]), 1)

    def test_set_key_validates_live_saves_pro_key_and_resolves_before_trial(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cred_path = Path(td) / "credentials.json"
            get_calls = []

            def fake_get(url, headers, timeout):
                get_calls.append((url, headers))
                if headers.get("X-Webin-Api-Key") == "WEBIN_PRO_LIVE_KEY_998877":
                    return (
                        200,
                        {"x-webin-auth-mode": "polar-api-key"},
                        json.dumps({"ok": True, "routingVerdict": "ALL_PRIMARY_HEALTHY"}),
                    )
                return (402, {}, json.dumps({"ok": False, "error": "PAYMENT_REQUIRED"}))

            def fail_if_trial_minted(url, payload, headers, timeout):
                raise AssertionError(f"Must NOT mint trial key when saved_pro_key exists: {url}")

            # 1. Invalid key is rejected without writing credentials file
            mgr = bridge.CredentialManager(
                env={},
                credentials_path=cred_path,
                http_get=fake_get,
                http_post=fail_if_trial_minted,
            )
            bad = mgr.set_api_key("   'INVALID_KEY_000'   ")
            self.assertFalse(bad["ok"])
            self.assertEqual(bad["status"], 402)
            self.assertEqual(bad["error"], "INVALID_API_KEY")
            self.assertFalse(cred_path.exists())

            # 2. Empty/quoted-empty key rejected without network call
            empty = mgr.set_api_key('  ""  ')
            self.assertFalse(empty["ok"])
            self.assertEqual(empty["error"], "EMPTY_API_KEY")

            # 3. Valid key with whitespace & surrounding quotes validates live & saves saved_pro_key
            res = mgr.set_api_key('  "WEBIN_PRO_LIVE_KEY_998877"  ')
            self.assertTrue(res["ok"])
            self.assertEqual(res["authSource"], "saved_pro_key")
            self.assertEqual(res["authMode"], "polar-api-key")
            self.assertFalse(res["isTrial"])
            self.assertTrue(cred_path.exists())
            self.assertEqual(get_calls[-1][0], bridge.KEY_VALIDATE_URL)
            self.assertEqual(get_calls[-1][1]["X-Webin-Api-Key"], "WEBIN_PRO_LIVE_KEY_998877")

            saved = json.loads(cred_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["apiKey"], "WEBIN_PRO_LIVE_KEY_998877")
            self.assertEqual(saved["authSource"], "saved_pro_key")
            self.assertTrue(saved.get("savedAt"))

            report = bridge.format_set_key_report(res)
            self.assertIn("VERIFIED LIVE", report)
            self.assertIn("saved_pro_key", report)
            self.assertIn("Claude Desktop", report)
            self.assertIn("Codex", report)

            # 4. CredentialManager.resolve_api_key() resolves saved_pro_key BEFORE trial minting
            resolved = mgr.resolve_api_key()
            self.assertTrue(resolved["ok"])
            self.assertEqual(resolved["apiKey"], "WEBIN_PRO_LIVE_KEY_998877")
            self.assertEqual(resolved["authSource"], "saved_pro_key")
            self.assertFalse(resolved["isTrial"])

            status_snap = mgr.inspect_status()
            self.assertTrue(status_snap["configured"])
            self.assertEqual(status_snap["authSource"], "saved_pro_key")
            self.assertFalse(status_snap["isTrial"])

            # 5. WEBIN_API_KEY env var still takes precedence over saved_pro_key
            mgr_env = bridge.CredentialManager(
                env={"WEBIN_API_KEY": ' "WEBIN_ENV_OVERRIDE_5555" '},
                credentials_path=cred_path,
                http_post=fail_if_trial_minted,
            )
            env_res = mgr_env.resolve_api_key()
            self.assertEqual(env_res["apiKey"], "WEBIN_ENV_OVERRIDE_5555")
            self.assertEqual(env_res["authSource"], "env_pro_key")

            # 6. --install preserves saved_pro_key and does NOT mint a trial key over it
            inst = bridge.install_client_config(
                "cursor",
                dry_run=False,
                home_dir=Path(td) / "home",
                env={},
                credentials_path=cred_path,
                http_post=fail_if_trial_minted,
            )
            self.assertTrue(inst["ok"])
            self.assertEqual(inst["auth"]["status"], "saved_pro_key")

    def test_suite_filtering_devsecops_fintech_all_and_cli_integration(self) -> None:
        all_tools = bridge.get_mcp_tools_list("all")
        dev_tools = bridge.get_mcp_tools_list("devsecops")
        fin_tools = bridge.get_mcp_tools_list("fintech")

        self.assertEqual(len(all_tools), 20)
        self.assertEqual(
            [t["name"] for t in dev_tools],
            [
                "webin_pre_deploy_safety_check",
                "webin_security_headers_compat",
                "webin_security_headers_batch",
                "webin_cve_kev_triage",
                "webin_oss_supplychain_audit",
                "webin_cloud_status_radar",
                "webin_web_asm_techstack",
                "webin_domain_bgp_security",
            ],
        )
        self.assertEqual(
            [t["name"] for t in fin_tools],
            [
                "webin_due_diligence_dossier",
                "webin_sec_13f_qoq_diff",
                "webin_sec_form4_insider_buys",
                "webin_sec_edgar_intel",
                "webin_kyb_ofac_screen",
                "webin_fed_macro_liquidity",
                "webin_fda_biotech_catalysts",
                "webin_govcon_contracts",
            ],
        )

        # Verify all 4 new v1.3.2 flagship resolvers
        p1, b1 = bridge.TOOL_SPEC_MAP["webin_sec_13f_qoq_diff"]["resolver"]({})
        self.assertEqual(p1, "/v1/sec/13f-qoq-diff")
        self.assertEqual(b1, {"cik": "0001067983"})

        p2, b2 = bridge.TOOL_SPEC_MAP["webin_sec_form4_insider_buys"]["resolver"]({"ticker": "INTC"})
        self.assertEqual(p2, "/v1/sec/form4-insider-buys-feed")
        self.assertEqual(b2, {"ticker": "INTC", "minUsd": 250000})

        p3, b3 = bridge.TOOL_SPEC_MAP["webin_security_headers_compat"]["resolver"]({"domain": "stripe.com"})
        self.assertEqual(p3, "/v1/security-headers-compat")
        self.assertEqual(b3, {"url": "https://stripe.com"})

        p4, b4 = bridge.TOOL_SPEC_MAP["webin_security_headers_batch"]["resolver"](
            {"urls": ["https://stripe.com", "https://github.com"], "minGrade": "a"}
        )
        self.assertEqual(p4, "/v1/security-headers-batch")
        self.assertEqual(b4, {"urls": ["https://stripe.com", "https://github.com"], "minGrade": "A"})

        # Confirm significant prompt token/schema reduction (>50% smaller serialized payload)
        all_bytes = len(json.dumps(all_tools))
        dev_bytes = len(json.dumps(dev_tools))
        fin_bytes = len(json.dumps(fin_tools))
        self.assertLess(dev_bytes / all_bytes, 0.50)
        self.assertLess(fin_bytes / all_bytes, 0.50)

        # Invalid suite raises ValueError
        with self.assertRaises(ValueError):
            bridge.get_mcp_tools_list("nonexistent")

        # Server tools/list + account_status reflect suite
        srv_dev = bridge.WebinMcpBridgeServer(suite="devsecops")
        list_resp = srv_dev.handle_message({"jsonrpc": "2.0", "id": 10, "method": "tools/list"})
        assert list_resp is not None
        self.assertEqual(len(list_resp["result"]["tools"]), 8)
        st_payload = json.loads(srv_dev.execute_account_status()["content"][0]["text"])
        self.assertEqual(st_payload["bridge"]["suite"], "devsecops")
        self.assertEqual(st_payload["bridge"]["toolsExposed"], 8)

        # CLI stdio subprocess with --suite fintech exposes 8 tools
        script = str(BRIDGE_DIR / "webin_mcp_bridge.py")
        proc = subprocess.run(
            [sys.executable, script, "--suite", "fintech"],
            input=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n",
            text=True,
            capture_output=True,
            timeout=15,
            check=True,
        )
        stdio_resp = json.loads(proc.stdout.strip())
        self.assertEqual(len(stdio_resp["result"]["tools"]), 8)
        self.assertEqual(stdio_resp["result"]["tools"][0]["name"], "webin_due_diligence_dossier")

        # CLI --install claude --suite devsecops --dry-run --json includes ["--suite", "devsecops"]
        inst_proc = subprocess.run(
            [sys.executable, script, "--install", "claude", "--suite", "devsecops", "--dry-run", "--json"],
            text=True,
            capture_output=True,
            timeout=15,
            check=True,
        )
        inst_data = json.loads(inst_proc.stdout)
        self.assertTrue(inst_data["ok"])
        self.assertEqual(inst_data["suite"], "devsecops")
        self.assertEqual(inst_data["toolsExposed"], 8)
        self.assertEqual(
            inst_data["serverEntry"],
            {"command": "uvx", "args": ["webin-mcp", "--suite", "devsecops"]},
        )

        # CLI invalid --suite exits with code 1
        bad_proc = subprocess.run(
            [sys.executable, script, "--list-tools", "--suite", "bogus"],
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(bad_proc.returncode, 1)
        self.assertIn("Invalid --suite", bad_proc.stderr)


@unittest.skipUnless(
    os.environ.get("WEBIN_RUN_LIVE_E2E") == "1",
    "Set WEBIN_RUN_LIVE_E2E=1 to execute live production gateway E2E tests",
)
class TestLiveE2E(unittest.TestCase):
    def test_live_auto_trial_and_multi_gateway_calls(self) -> None:
        external_cred = (os.environ.get("WEBIN_CREDENTIALS_PATH") or "").strip()
        with tempfile.TemporaryDirectory() as td:
            cred_path = Path(external_cred) if external_cred else Path(td) / "credentials.json"
            env_map = {}
            if os.environ.get("WEBIN_API_KEY"):
                env_map["WEBIN_API_KEY"] = os.environ["WEBIN_API_KEY"]

            srv = bridge.WebinMcpBridgeServer(env=env_map, credentials_path=cred_path)

            auth = srv.credentials.resolve_api_key()
            self.assertTrue(auth["ok"], f"Trial provisioning failed: {auth}")
            if not env_map.get("WEBIN_API_KEY"):
                self.assertTrue(auth["apiKey"].startswith("WEBIN_TRIAL_"))
                self.assertTrue(cred_path.exists())

            # Call 3 distinct live gateways using the provisioned trial key
            sec_resp = srv.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 11,
                    "method": "tools/call",
                    "params": {
                        "name": "webin_sec_edgar_intel",
                        "arguments": {"mode": "13f_holdings", "manager": "berkshire", "limit": 3},
                    },
                }
            )
            assert sec_resp is not None
            self.assertFalse(sec_resp["result"]["isError"], sec_resp["result"]["content"][0]["text"])
            sec_data = json.loads(sec_resp["result"]["content"][0]["text"].split("\n\n---\n")[0])
            self.assertEqual(sec_data["cik"], "0001067983")

            asm_resp = srv.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 12,
                    "method": "tools/call",
                    "params": {
                        "name": "webin_web_asm_techstack",
                        "arguments": {"mode": "tech_stack", "domain": "stripe.com"},
                    },
                }
            )
            assert asm_resp is not None
            self.assertFalse(asm_resp["result"]["isError"], asm_resp["result"]["content"][0]["text"])
            asm_data = json.loads(asm_resp["result"]["content"][0]["text"].split("\n\n---\n")[0])
            self.assertTrue(asm_data["ok"])
            self.assertGreaterEqual(int(asm_data["techCount"]), 3)

            geo_resp = srv.handle_message(
                {
                    "jsonrpc": "2.0",
                    "id": 13,
                    "method": "tools/call",
                    "params": {
                        "name": "webin_georisk_supplychain",
                        "arguments": {"mode": "weather_ops", "city": "Busan"},
                    },
                }
            )
            assert geo_resp is not None
            self.assertFalse(geo_resp["result"]["isError"], geo_resp["result"]["content"][0]["text"])
            geo_data = json.loads(geo_resp["result"]["content"][0]["text"].split("\n\n---\n")[0])
            self.assertTrue(geo_data["ok"])
            self.assertEqual(geo_data["location"]["name"], "Busan")


if __name__ == "__main__":
    unittest.main()
