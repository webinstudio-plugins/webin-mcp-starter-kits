# `webin-mcp` v1.3.1 — Unified All-Access AI-Agent MCP Bridge (13 Gateways · 118 Paid APIs · 16 MCP Tools)

> **1 command. Zero signup. Zero dependencies. Save `$1,464/mo` (`98.7%`) vs legacy SaaS APIs.**
> Connect **Claude Desktop, Claude Code, Cursor, Windsurf, Cline, Codex, or VS Code Copilot** to **all 13 live Webin Studio Cloudflare Workers edge gateways (`118` paid commercial APIs)** with **2 killer 1-call composite AI-agent tools** (`webin_due_diligence_dossier`, `webin_pre_deploy_safety_check`), **1-command IDE + Agent Skill auto-installers**, and an automatic **25-call cross-gateway free trial key** (`WEBIN_TRIAL_...`).

---

## `$19/mo` vs `$1,483/mo` — Hard ROI Comparison

Stop juggling 5 separate enterprise contracts, 5 SDKs, and 5 billing accounts just so your AI agent can check real-time facts:

| Live Intelligence Capability | Legacy Incumbent | Typical Monthly Cost | `uvx webin-mcp` All-Access Pro (`$19/mo`) |
| :--- | :--- | ---: | :--- |
| Website Tech Stack (75+ fingerprints), HTTP Security Headers & CT Subdomains | **BuiltWith** Basic | **`$295/mo`** | **Included** (Gateway `#15` · 6 Web ASM APIs) |
| Cloud, AI & SaaS Outage Radar + Automated OpenAI/Anthropic Failover + IODA | **StatusGator** Team | **`$89/mo`** | **Included** (Gateway `#17` · 6 SRE/AI-Ops APIs) |
| SEC EDGAR Form 4 Insiders, 13F Hedge Funds (30+ funds) & GAAP XBRL Financials | **FMP** Premium/Ultimate | **`$99/mo`** | **Included** (Gateway `#1` · 6 SEC EDGAR APIs) |
| Corporate KYB, GLEIF LEI Ownership & Daily US Treasury OFAC SDN Sanctions | **ComplyAdvantage** API | **`$500/mo`** | **Included** (Gateway `#8` · 6 KYB/OFAC APIs) |
| US Federal Contracts, Defense Awards & Expiring NAICS Recompetes | **Deltek GovWin IQ** | **`$500/mo`** | **Included** (Gateway `#9` · 6 GovCon APIs) |
| **+8 Additional Production Gateways Included:** CISA KEV/EPSS CVE (`#10`), Fed Net Liquidity (`#11`), Domain/Email/BGP/RPKI (`#12`), OpenSSF Scorecard (`#13`), AI Citation Verifier (`#14`), GeoRisk Supply-Chain (`#16`), FDA Biotech Catalysts (`#7`), 46 Core x402 SaaS/Guardrail/Arb/KRX APIs | 8 Additional Subscriptions | *(`+$400+/mo` extra)* | **Included — All `13` Gateways · `118` APIs · `10,000` calls/mo** |
| **TOTAL MONTHLY COST** | **5-Vendor Fragmented Stack** | **`$1,483/mo`** | **`$19/mo` Flat — Save `$1,464/mo` (`98.7%`)** |

[**Get Instant `$19/mo` All-Access Pro Key (Polar.sh · Instant Key Delivery · 10,000 calls/mo) →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K)

---

## Real Live Output Proof (`2026-12-15` — Caught OpenAI's Live Outage in 266ms)

1-line real production outputs captured from Webin Studio's live Cloudflare Workers edge gateways:

```text
# 1. Live AI Outage Failover Catch (2026-12-15 — OpenAI + Cloudflare degraded, Anthropic healthy):
[AI-FAILOVER] verdict=MULTI_VENDOR_DEGRADED | route_to=anthropic (fallback=openai) | openai=MINOR_OUTAGE (266ms) | anthropic=HEALTHY (31ms) | degraded=['openai', 'cloudflare']

# 2. One-Call Composite Pre-Deploy Safety Gate (`webin_pre_deploy_safety_check` — fuses #17 + #10 + #13):
[PRE-DEPLOY] verdict=WARN (0 blockers, 1 warning) | route_to=anthropic | openai=MINOR_OUTAGE | cve=CLEAR | openssf=8.9/10 (Grade A) | saved ~80% context tokens

# 3. One-Call Composite Due Diligence Dossier (`webin_due_diligence_dossier` — fuses #1 + #8 + #15 + #12):
[DOSSIER] NVDA (NVIDIA CORP, CIK 0001045810) -> LOW_RISK | SEC 10-K rev=$215.94B | KYB/OFAC=CLEAR (LEI 549300S4KLFTLO7GSQ80) | Web ASM=Grade B (68/100) | Domain=ESTABLISHED_TRUSTED (risk 0)
```

---

## 30-Second Quickstart (1-Command IDE + Agent Skill Installers)

### Step 1 — Install the MCP Server into Your AI IDE (`--install`)

Safely merges `"webin-studio": { "command": "uvx", "args": ["webin-mcp"] }` into your IDE config, preserves all existing servers, creates a `.bak` backup, and pre-provisions a **free 25-call `WEBIN_TRIAL_...` key** (no signup, no credit card):

```bash
# Claude Desktop (macOS / Windows / Linux)
uvx webin-mcp --install claude

# Cursor (~/.cursor/mcp.json)
uvx webin-mcp --install cursor

# Windsurf (~/.codeium/windsurf/mcp_config.json)
uvx webin-mcp --install windsurf

# VS Code (.vscode/mcp.json)
uvx webin-mcp --install vscode

# Claude Code CLI (native one-liner)
claude mcp add webin-studio -- uvx webin-mcp

# Preview any config merge safely without writing files
uvx webin-mcp --install claude --dry-run

# Role-scoped suites (~65% less MCP prompt token bloat — 6 tools instead of 16)
uvx webin-mcp --install cursor --suite devsecops
uvx webin-mcp --install claude --suite fintech

# Activate your Polar.sh $19/mo Pro API Key globally across Claude/Cursor/Windsurf/Cline/Codex (zero JSON editing)
uvx webin-mcp --set-key "<YOUR_WEBIN_API_KEY>"
```

### Step 2 — Install the AI-Agent Routing Skill (`--install-skill`, NEW in `v1.3.0`)

Make sure Claude Code, Cursor, and OpenAI Codex **actually call `webin_*` tools automatically** instead of hallucinating stale SEC financials, outdated CVEs, sanctions, or vendor outages:

```bash
# Claude Code -> writes .claude/skills/webin-intelligence/SKILL.md (add --global for ~/.claude/skills)
uvx webin-mcp --install-skill claude

# Cursor -> writes .cursor/rules/webin-intelligence.mdc (intelligent rule frontmatter)
uvx webin-mcp --install-skill cursor

# OpenAI Codex / Universal -> safely merges managed block into AGENTS.md (creates .bak if existing)
uvx webin-mcp --install-skill codex

# Install all 3 at once (or add --dry-run to preview)
uvx webin-mcp --install-skill all
```

### Step 3 — Verify 3 Live Edge Gateways in ~3 Seconds (`--demo`)

```bash
uvx webin-mcp --demo
```

---

## What's New in `v1.3.0`: 2 Killer Multi-Gateway Composite Tools (~80% Fewer Context Tokens)

Instead of forcing an AI agent through 4–6 sequential raw JSON tool calls (bloating the context window and burning extra LLM turns), `webin-mcp v1.3.0` runs parallel edge fan-out server-side and returns **one compact executive JSON brief**:

1. **`webin_due_diligence_dossier`** (`ticker` / `company_name` + `domain`, e.g. `NVDA` + `nvidia.com`)
   - Fuses **`#1 SEC EDGAR` + `#8 KYB/OFAC Sanctions` + `#15 Web ASM Tech Stack` + `#12 Domain/Email & BGP Security`** in parallel in ONE call.
   - Returns deterministic `overallVerdict` (`LOW_RISK` / `ELEVATED_RISK` / `HIGH_RISK` / `SANCTIONS_BLOCK`), `compositeRiskScore`, `executiveSummary`, `keyFindings[]`, and 4 concise pillar blocks.
2. **`webin_pre_deploy_safety_check`** (`vendors` + optional `packages` / `cves` / `repo`)
   - Fuses **`#17 AI/Cloud Outage Failover` + `#10 CISA KEV/EPSS & Google OSV` + `#13 OpenSSF Scorecard`** in parallel in ONE call.
   - Returns a deterministic **`GO` / `WARN` / `BLOCK`** pre-deploy verdict with exact `blockers[]`, `warnings[]`, `recommendedLlmProvider`, and `nextActions[]`.

---

## All 16 MCP Tools (2 Multi-Gateway Composites + 13 Vertical Gateways + Local Status)

| # | MCP Tool Name | Coverage | Flagship Capabilities |
| :- | :--- | :--- | :--- |
| **1** | **`webin_due_diligence_dossier`** | **4 Gateways Fused** (`#1 + #8 + #15 + #12`) | **1-call company dossier:** SEC GAAP + KYB/LEI/OFAC + Web ASM + Domain/Email/BGP trust |
| **2** | **`webin_pre_deploy_safety_check`** | **3 Gateways Fused** (`#17 + #10 + #13`) | **1-call `GO / WARN / BLOCK` gate:** AI/Cloud outage failover + CISA KEV/OSV + OpenSSF Scorecard |
| 3 | `webin_sec_edgar_intel` | `sec-edgar-api` (6 APIs) | Form 4 `insider_trades`, `13f_holdings` (30+ funds), `financials`, `company_resolve`, `recent_filings`, `screener` |
| 4 | `webin_fda_biotech_catalysts` | `fda-clinical-api` (6 APIs) | `catalyst_calendar`, `drug_label` (boxed warnings), `clinical_trials`, `adverse_events`, `drug_approvals`, `drug_recalls` |
| 5 | `webin_kyb_ofac_screen` | `kyb-sanctions-api` (6 APIs) | `screen_entity` (SHA-256 receipt), `sanctions_screen` (20k+ OFAC SDN), `wallet_sanctions`, `lei_lookup`, `ownership_tree` |
| 6 | `webin_govcon_contracts` | `govcon-intel-api` (6 APIs) | `expiring_contracts` (NAICS recompetes), `contractor_profile`, `awards_search`, `agency_spending`, `federal_regulations` |
| 7 | `webin_cve_kev_triage` | `cve-kev-intel-api` (6 APIs) | `cve_triage` (CISA KEV + FIRST EPSS), `package_audit` (OSV.dev), `cisa_kev_feed`, `epss_top`, `vendor_advisories` |
| 8 | `webin_fed_macro_liquidity` | `macro-liquidity-api` (6 APIs) | `macro_dashboard`, `fed_liquidity` (SOMA−TGA−RRP), `policy_rates` (SOFR/EFFR), `treasury_debt`, `fx_rates`, `country_macro` |
| 9 | `webin_domain_bgp_security` | `domain-bgp-intel-api` (6 APIs) | `domain_risk_triage`, `email_deliverability` (SPF/DMARC/BIMI), `domain_whois`, `ip_bgp_intel` (RPKI), `asn_profile`, `dns_security_audit` |
| 10 | `webin_oss_supplychain_audit` | `oss-supplychain-api` (6 APIs) | `supply_chain_triage`, `package_health`, `dependency_tree`, `openssf_scorecard`, `license_compliance`, `download_velocity` |
| 11 | `webin_ai_citation_verifier` | `sci-citation-api` (6 APIs) | `verify_citation` (hallucination/retraction check), `paper_search`, `author_profile`, `pubmed_clinical`, `arxiv_radar`, `topic_frontier` |
| 12 | `webin_web_asm_techstack` | `web-asm-techstack-api` (6 APIs) | `site_dossier`, `tech_stack` (75+ BuiltWith alt), `security_headers`, `ct_subdomains`, `ai_crawler_policy`, `redirect_chain` |
| 13 | `webin_georisk_supplychain` | `georisk-weather-api` (6 APIs) | `supply_chain_risk` (6-source), `weather_ops`, `air_quality`, `marine_sea_state`, `earthquakes`, `space_weather` |
| 14 | `webin_cloud_status_radar` | `cloud-status-api` (6 APIs) | `ai_failover` (OpenAI/Anthropic router), `vendor_status` (20 providers), `stack_health` (0–100 blast radius), `incidents_feed`, `internet_outages` (Georgia Tech IODA), `endpoint_probe` |
| 15 | `webin_saas_ai_market_intel` | `x402-mcp-gateway` (46 APIs) | `ai_mcp_intel` (450+ LLM prices), `saas_pricing`, `guardrail_batch` (`<2ms`), `prediction_arb_live`, `kr_investor_flow`, `structured_web_extract` |
| 16 | `webin_account_status` | Local (0 calls) | Inspects active key source, cached trial remaining quota, full 13-gateway catalog & upgrade links |

---

## Manual JSON Configuration (`WEBIN_API_KEY` Optional — Auto-Mints 25-Call Free Trial)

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

> Leave `WEBIN_API_KEY` unset to auto-provision a free 25-call trial key in `~/.webin-mcp/credentials.json` on your first call. When ready for production (`10,000 calls/mo` across all `13` gateways / `118` APIs), activate your instant [**Polar.sh `$19/mo` All-Access Pro Key**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) via `env.WEBIN_API_KEY`.

---

## CLI Utilities & Verification Tests

```bash
# Auto-install MCP config & AI-agent skills
uvx webin-mcp --install claude --dry-run
uvx webin-mcp --install-skill all --dry-run
uvx webin-mcp --demo
uvx webin-mcp --list-tools
uvx webin-mcp --status

# Run Node.js & Python verification tests
node --test webin-mcp-bridge/test/bridge.test.mjs
python -m unittest discover -s webin-mcp-bridge -v
```

---

## Billing Rails & Publisher

- **Polar.sh `$19/mo` All-Access Pro Key (All 13 Gateways · 118 APIs · 10,000 calls/mo):** https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K
- **RapidAPI Hub (16 Credit-Card Storefronts):** https://rapidapi.com/organization/webinstudio-plugins
- **MCPize Managed MCP Storefronts:** https://mcpize.com/mcp/webin-intelligence-security-suite
- **Base Mainnet USDC x402 (`eip155:8453`):** https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/.well-known/x402.json
- **Publisher:** Webin Studio (`웹인스튜디오`, Business Reg. `145-65-00656`) · `support@webinstudio.co.kr`

<!-- mcp-name: io.github.webinstudio-plugins/webin-all-access-mcp -->
