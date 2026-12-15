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
    def test_all_13_gateways_and_118_apis_covered(self) -> None:
        self.assertEqual(bridge.TOTAL_GATEWAYS, 13)
        self.assertEqual(bridge.TOTAL_PAID_APIS, 118)
        tools = bridge.get_mcp_tools_list()
        self.assertEqual(len(tools), 14)

        covered = {
            spec["gatewayKey"] for spec in bridge.TOOL_SPECS if spec.get("gatewayKey")
        }
        self.assertEqual(covered, set(bridge.GATEWAYS.keys()))

        for tool in tools:
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertIs(tool["annotations"]["readOnlyHint"], True)

        self.assertEqual(bridge.UPGRADE_LINKS["polarAllAccess19"], POLAR_PRO_URL)

    def test_composite_mode_auto_inference(self) -> None:
        sec_path, _ = bridge.TOOL_SPEC_MAP["webin_sec_edgar_intel"]["resolver"](
            {"manager": "berkshire"}
        )
        self.assertEqual(sec_path, "/v1/sec/13f-holdings")

        kyb_path, _ = bridge.TOOL_SPEC_MAP["webin_kyb_ofac_screen"]["resolver"](
            {"address": "0x098B716B8Aaf21512996dC57EB0615e2383E2f96"}
        )
        self.assertEqual(kyb_path, "/v1/kyb/wallet-sanctions")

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
                self.assertEqual(headers["X-Webin-Api-Key"], trial_key)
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
        self.assertEqual(lines[0]["result"]["serverInfo"]["version"], "1.2.0")
        self.assertEqual(lines[1]["result"], {})
        self.assertEqual(len(lines[2]["result"]["tools"]), 14)


class TestV120InstallerAndDemo(unittest.TestCase):
    def test_version_1_2_0_parity(self) -> None:
        self.assertEqual(bridge.BRIDGE_VERSION, "1.2.0")
        pyproject_txt = (BRIDGE_DIR / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('version = "1.2.0"', pyproject_txt)
        pkg_json = json.loads((BRIDGE_DIR / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg_json["version"], "1.2.0")
        readme_txt = (BRIDGE_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- mcp-name: io.github.webinstudio-plugins/webin-all-access-mcp -->", readme_txt)

        proc = subprocess.run(
            [sys.executable, str(BRIDGE_DIR / "webin_mcp_bridge.py"), "--version"],
            text=True,
            capture_output=True,
            timeout=15,
            check=True,
        )
        self.assertIn("webin-mcp 1.2.0", proc.stdout)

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
