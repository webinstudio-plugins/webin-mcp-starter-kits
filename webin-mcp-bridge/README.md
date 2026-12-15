# `webin-mcp` v1.2.0 — Unified All-Access MCP Bridge (13 Gateways · 118 Paid APIs)

> **1 command. Zero signup. Zero dependencies.** Connect **Claude Desktop, Claude Code, Cursor, Windsurf, Cline, or VS Code Copilot** to **all 13 live Webin Studio Cloudflare Workers edge gateways (`118` paid commercial APIs)** with **1-command IDE auto-install**, **3-second live `--demo` mode**, and automatic **25-call cross-gateway free trial key** provisioning (`WEBIN_TRIAL_...`).

---

## 1-Command IDE Auto-Installer (Updated in `v1.2.0` — Now 13 Gateways · 118 APIs)

Automatically merges `"webin-studio": { "command": "uvx", "args": ["webin-mcp"] }` into your IDE config (preserving all existing MCP servers, creating a `.bak` backup before editing, and pre-provisioning your free 25-call `WEBIN_TRIAL_...` key):

```bash
# Claude Desktop (macOS / Windows / Linux)
uvx webin-mcp --install claude

# Cursor (~/.cursor/mcp.json)
uvx webin-mcp --install cursor

# Windsurf (~/.codeium/windsurf/mcp_config.json)
uvx webin-mcp --install windsurf

# VS Code (.vscode/mcp.json)
uvx webin-mcp --install vscode

# Preview merged JSON safely without writing any files
uvx webin-mcp --install claude --dry-run
```

### Instant 3-Second Live Edge Demo (`--demo`)

Verify real live data across **3 distinct Cloudflare Workers gateways** (`SEC EDGAR 13F`, `Web ASM Tech Stack`, `GeoRisk Supply Chain`) right in your terminal:

```bash
uvx webin-mcp --demo
```

---

## Why `webin-mcp`?

Instead of manually pasting 13 separate MCP URLs and juggling API keys, `webin-mcp` runs a clean, zero-external-dependency **MCP stdio JSON-RPC 2.0 server** (available on **PyPI** for Python 3.9+ and in **Node.js 20+**) that:

1. **Zero-Friction Auto-Trial Engine:** Checks `WEBIN_API_KEY` → checks `~/.webin-mcp/credentials.json` → automatically calls `POST https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/v1/trial-key` to mint and cache a real **25-call free cross-gateway trial key** (`WEBIN_TRIAL_...`).
2. **14 Read-Only Flagship Composite Tools:** Covers every vertical gateway (including **Cloud, AI & SaaS Outage Radar + LLM Failover + Georgia Tech IODA**) with rich JSON schemas, smart mode routing, and MCP `readOnlyHint: true` annotations.
3. **Built-In Seamless Upgrade Path:** When your free trial reaches `<= 5` calls remaining (or hits `HTTP 402` / `429`), tool responses automatically surface the instant upgrade link for the [**Polar.sh `$19/mo` All-Access Pro Key**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) (**all 13 gateways · 118 APIs · 10,000 calls/mo · instant automated key delivery**), plus RapidAPI Hub, MCPize, and Base Mainnet USDC x402.

---

## Manual / CLI Configuration

### Claude Code CLI

```bash
# PyPI via uvx (recommended, zero dependencies, Python 3.9+)
claude mcp add webin-studio -- uvx webin-mcp

# Or local Node.js (zero dependencies, Node 20+)
claude mcp add webin-studio -- node /path/to/webin-mcp-starter-kits/webin-mcp-bridge/bin/webin-mcp.mjs
```

### Claude Desktop / Cursor / Windsurf / Cline (`mcpServers` JSON)

```json
{
  "mcpServers": {
    "webin-studio": {
      "command": "uvx",
      "args": ["webin-mcp"]
    }
  }
}
```

### VS Code (`.vscode/mcp.json`)

```json
{
  "servers": {
    "webin-studio": {
      "type": "stdio",
      "command": "uvx",
      "args": ["webin-mcp"]
    }
  }
}
```

> Leave `WEBIN_API_KEY` unset to auto-provision a free 25-call trial key in `~/.webin-mcp/credentials.json` on your first call. When ready for production (`10,000 calls/mo` across all 13 gateways / 118 APIs), grab an instant key via [**Polar.sh `$19/mo` All-Access Pro**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) and set `WEBIN_API_KEY` in your MCP `env`.

---

## 14 Flagship Composite MCP Tools (13 Gateways · 118 Paid APIs)

| # | MCP Tool Name | Vertical Gateway | Flagship Modes Included |
| :- | :--- | :--- | :--- |
| 1 | `webin_sec_edgar_intel` | `sec-edgar-api` (6 APIs) | Form 4 `insider_trades`, `13f_holdings` (30+ funds), `financials`, `company_resolve`, `recent_filings`, `screener` |
| 2 | `webin_fda_biotech_catalysts` | `fda-clinical-api` (6 APIs) | `catalyst_calendar`, `drug_label` (boxed warnings), `clinical_trials`, `adverse_events`, `drug_approvals`, `drug_recalls` |
| 3 | `webin_kyb_ofac_screen` | `kyb-sanctions-api` (6 APIs) | `screen_entity` (SHA-256 receipt), `sanctions_screen` (20k+ OFAC SDN), `wallet_sanctions`, `lei_lookup`, `ownership_tree` |
| 4 | `webin_govcon_contracts` | `govcon-intel-api` (6 APIs) | `expiring_contracts` (NAICS recompetes), `contractor_profile`, `awards_search`, `agency_spending`, `federal_regulations` |
| 5 | `webin_cve_kev_triage` | `cve-kev-intel-api` (6 APIs) | `cve_triage` (CISA KEV + FIRST EPSS), `package_audit` (OSV.dev), `cisa_kev_feed`, `epss_top`, `vendor_advisories` |
| 6 | `webin_fed_macro_liquidity` | `macro-liquidity-api` (6 APIs) | `macro_dashboard`, `fed_liquidity` (SOMA−TGA−RRP), `policy_rates` (SOFR/EFFR), `treasury_debt`, `fx_rates`, `country_macro` |
| 7 | `webin_domain_bgp_security` | `domain-bgp-intel-api` (6 APIs) | `domain_risk_triage`, `email_deliverability` (SPF/DMARC/BIMI), `domain_whois`, `ip_bgp_intel` (RPKI), `asn_profile`, `dns_security_audit` |
| 8 | `webin_oss_supplychain_audit` | `oss-supplychain-api` (6 APIs) | `supply_chain_triage`, `package_health`, `dependency_tree`, `openssf_scorecard`, `license_compliance`, `download_velocity` |
| 9 | `webin_ai_citation_verifier` | `sci-citation-api` (6 APIs) | `verify_citation` (hallucination/retraction check), `paper_search`, `author_profile`, `pubmed_clinical`, `arxiv_radar`, `topic_frontier` |
| 10 | `webin_web_asm_techstack` | `web-asm-techstack-api` (6 APIs) | `site_dossier`, `tech_stack` (75+ BuiltWith alt), `security_headers`, `ct_subdomains`, `ai_crawler_policy`, `redirect_chain` |
| 11 | `webin_georisk_supplychain` | `georisk-weather-api` (6 APIs) | `supply_chain_risk` (6-source), `weather_ops`, `air_quality`, `marine_sea_state`, `earthquakes`, `space_weather` |
| 12 | `webin_cloud_status_radar` | `cloud-status-api` (6 APIs) | `ai_failover` (OpenAI/Anthropic router), `vendor_status` (20 providers), `stack_health` (0–100 blast radius), `incidents_feed`, `internet_outages` (Georgia Tech IODA), `endpoint_probe` |
| 13 | `webin_saas_ai_market_intel` | `x402-mcp-gateway` (46 APIs) | `ai_mcp_intel` (450+ LLM prices), `saas_pricing`, `guardrail_batch` (`<2ms`), `prediction_arb_live`, `kr_investor_flow`, `structured_web_extract` |
| 14 | `webin_account_status` | Local (0 calls) | Inspects active key source, cached trial remaining quota, full 13-gateway catalog & upgrade links |

---

## CLI Utilities & Verification Tests

```bash
# Auto-install, demo, inspect tools & status
uvx webin-mcp --install claude --dry-run
uvx webin-mcp --demo
node webin-mcp-bridge/bin/webin-mcp.mjs --install cursor --dry-run
node webin-mcp-bridge/bin/webin-mcp.mjs --demo
node webin-mcp-bridge/bin/webin-mcp.mjs --list-tools
python webin-mcp-bridge/webin_mcp_bridge.py --version

# Run Node.js unit tests & live E2E tests
node --test webin-mcp-bridge/test/bridge.test.mjs
node --test webin-mcp-bridge/test/live_e2e.test.mjs

# Run Python unit tests (and optional live E2E)
python -m unittest discover -s webin-mcp-bridge -v
WEBIN_RUN_LIVE_E2E=1 python -m unittest discover -s webin-mcp-bridge -v
```

---

## Billing Rails & Publisher

- **Polar.sh `$19/mo` All-Access Pro Key (All 13 Gateways · 118 APIs · 10,000 calls/mo):** https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K
- **RapidAPI Hub (16 Credit-Card Storefronts):** https://rapidapi.com/organization/webinstudio-plugins
- **MCPize Managed MCP Storefronts:** https://mcpize.com/mcp/webin-intelligence-security-suite
- **Base Mainnet USDC x402 (`eip155:8453`):** https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/.well-known/x402.json
- **Publisher:** Webin Studio (`웹인스튜디오`, Business Reg. `145-65-00656`) · `support@webinstudio.co.kr`

<!-- mcp-name: io.github.webinstudio-plugins/webin-all-access-mcp -->
