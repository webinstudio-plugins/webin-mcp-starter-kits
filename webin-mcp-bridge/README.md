# `webin-mcp` v1.4.0 — Unified All-Access AI-Agent MCP Bridge (`api.webinstudio.co.kr` · 13 Gateways · 122+ APIs · 20 MCP Tools)

> **1 command. Zero signup. Zero dependencies. One custom domain (`https://api.webinstudio.co.kr`) & one `$19/mo` All-Access key across 13 Cloudflare Workers edge gateways.**
> Connect **Claude Desktop, Claude Code, Cursor, Windsurf, Cline, Codex, or VS Code Copilot** to **Webin Studio's unified custom edge router (`https://api.webinstudio.co.kr` · `13` gateways · `122+` commercial APIs)** with **2 single-call composite AI-agent workflows** (`webin_due_diligence_dossier`, `webin_pre_deploy_safety_check`), **flagship tools** (`webin_security_headers_compat`, `webin_security_headers_batch`, `webin_sec_form4_insider_buys`, `webin_sec_13f_qoq_diff`, `webin_cve_kev_triage` w/ `repo_sbom_audit`, `webin_cloud_status_radar` 6-LLM failover, `webin_oss_supplychain_audit` OpenSSF Scorecard), **1-command IDE + Agent Skill auto-installers**, and an automatic **25-call cross-gateway free trial key** (`WEBIN_TRIAL_...`).

### Unified Custom Edge Domain (`https://api.webinstudio.co.kr`)

Every tool in `webin-mcp` v1.4.0 routes directly through **`https://api.webinstudio.co.kr`** (Cloudflare Service Bindings, zero extra network hops) and sends both `X-API-Key` and `X-Webin-Api-Key`:

```bash
# Instant 25-call free trial key (no signup, no credit card):
curl -s -X POST https://api.webinstudio.co.kr/v1/trial-key

# Test immediately via the unified custom domain:
curl -s "https://api.webinstudio.co.kr/v1/security-headers-compat?url=https://stripe.com" \
  -H "X-API-Key: <YOUR_TRIAL_OR_PRO_KEY>"
```

---

## `$19/mo` All-Access vs Separate SaaS Contracts

Stop juggling separate vendor contracts, SDKs, and API keys just so your AI agent can check real-time production signals:

| Live Intelligence Capability | Comparable Standalone Vendors | Typical Paid Tier Pricing | `uvx webin-mcp` All-Access Pro (`$19/mo`) |
| :--- | :--- | ---: | :--- |
| SecurityHeaders.com drop-in replacement (`A+`–`F` + Nginx/CF/Vercel/Next.js fixes + 20-URL CI batch), Web Tech Stack (`101+` fingerprints), CT Subdomains & AI Crawler Policy (`llms.txt`) | **BuiltWith** Basic / **Wappalyzer** Starter | **`$250–$295/mo`** | **Included** (Web ASM & SecurityHeaders Gateway · 8 APIs) |
| Cloud, AI & SaaS Outage Radar (`28` tier-1 providers) + 6-LLM Failover Router + Georgia Tech IODA | **StatusGator** Starter / Team *(Free tier has 3 monitors)* | **`$79–$149/mo`** | **Included** (Cloud & AI Outage Radar Gateway · 6 APIs) |
| SEC EDGAR Form 4 C-Suite Open-Market Buys (`>=$250k`), D1-Cached 13F Hedge Fund QoQ Diffs (`30+` funds) & GAAP XBRL Financials | **FMP** Ultimate *(13F)* / **SEC-API** *(Form 4 starts at `$29/mo`)* | **`$55–$139/mo`** | **Included** (SEC EDGAR Filings Gateway · 8 APIs) |
| Corporate KYB, GLEIF LEI Ownership Trees & Daily-Synced US Treasury OFAC SDN Sanctions | **ComplyAdvantage** / Commercial AML APIs | **`$500+/mo`** | **Included** (KYB & OFAC Sanctions Gateway · 6 APIs) |
| US Federal Contracts, Defense Awards & Expiring NAICS Recompetes | **HigherGov** / **Deltek GovWin IQ** | **`$42–$500+/mo`** | **Included** (US GovCon Contracts Gateway · 6 APIs) |
| **+8 Additional Edge Gateways Included:** CISA KEV/EPSS CVE & OSV SBOM, US Fed Net Liquidity, Domain/SPF/DMARC/BGP/RPKI, OpenSSF Scorecard, AI Citation Verifier, GeoRisk Weather/Earthquakes, US FDA Clinical Trials & FAERS, and the Core Intelligence/KRX/Guardrail Gateway (`46` APIs) | Multi-vendor API stack | *Separate plans* | **Included — All `13` Gateways · `122` APIs · `10,000` calls/mo** |

[**Get Instant `$19/mo` All-Access Pro Key (Polar.sh · Instant Key Delivery · 10,000 calls/mo) →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K)

---

## Real Live Output Proof (`2026-12-16` — Component- & Region-Scoped Edge Intelligence)

Real production outputs captured from Webin Studio's live Cloudflare Workers edge gateways:

```text
# 1. Live 6-LLM AI Failover Radar (2026-12-16 — filters consumer-only ChatGPT & regional AWS UAE/Bahrain noise):
[AI-FAILOVER] verdict=ALL_PRIMARY_HEALTHY | route_to=anthropic (fallback=openai) | healthy=6/6 (openai, anthropic, gcp, aws, groq, cohere) | filtered=[openai:consumer-only, aws:regional-non-llm]

# 2. One-Call Composite Pre-Deploy Safety Gate (`webin_pre_deploy_safety_check` — Cloud/AI + CISA KEV/OSV + OpenSSF):
[PRE-DEPLOY] verdict=GO (0 blockers, 0 warnings) | route_to=anthropic | cve_kev=CLEAR | openssf=8.9/10 (Grade A) | saved ~80% context tokens

# 3. One-Call Composite Due Diligence Dossier (`webin_due_diligence_dossier` — SEC EDGAR + KYB/OFAC + Web ASM + Domain/BGP):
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

# Role-scoped suites (~60% less MCP prompt token bloat — 8 tools instead of 20)
uvx webin-mcp --install cursor --suite devsecops
uvx webin-mcp --install claude --suite fintech

# Activate your Polar.sh $19/mo Pro API Key globally across Claude/Cursor/Windsurf/Cline/Codex (zero JSON editing)
uvx webin-mcp --set-key "<YOUR_WEBIN_API_KEY>"
```

### Step 2 — Install the AI-Agent Routing Skill (`--install-skill`)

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

## Multi-Gateway Composite Tools (~80% Fewer Context Tokens)

Instead of forcing an AI agent through 4–6 sequential raw JSON tool calls (bloating the context window and burning extra LLM turns), `webin-mcp` runs parallel edge fan-out server-side and returns **one compact executive JSON brief**:

1. **`webin_due_diligence_dossier`** (`ticker` / `company_name` + `domain`, e.g. `NVDA` + `nvidia.com`)
   - Fuses **SEC EDGAR + KYB/OFAC Sanctions + Web ASM & Security Headers + Domain/Email & BGP Security** in parallel in ONE call.
   - Returns deterministic `overallVerdict` (`LOW_RISK` / `ELEVATED_RISK` / `HIGH_RISK` / `SANCTIONS_BLOCK`), `compositeRiskScore`, `executiveSummary`, `keyFindings[]`, and 4 concise pillar blocks.
2. **`webin_pre_deploy_safety_check`** (`vendors` + optional `packages` / `cves` / `repo`)
   - Fuses **AI/Cloud Outage Failover + CISA KEV/EPSS & Google OSV + OpenSSF Scorecard** in parallel in ONE call.
   - Returns a deterministic **`GO` / `WARN` / `BLOCK`** pre-deploy verdict with exact `blockers[]`, `warnings[]`, `recommendedLlmProvider`, and `nextActions[]`.

---

## All 20 MCP Tools (2 Multi-Gateway Composites + 4 v1.1.0 Flagships + 13 Vertical Gateways + Local Status)

| # | MCP Tool Name | Coverage | Flagship Capabilities |
| :- | :--- | :--- | :--- |
| **1** | **`webin_due_diligence_dossier`** | **4 Gateways Fused** (SEC + KYB + ASM + Domain) | **1-call company dossier:** SEC GAAP + KYB/LEI/OFAC + Web ASM + Domain/Email/BGP trust |
| **2** | **`webin_pre_deploy_safety_check`** | **3 Gateways Fused** (Cloud/AI + CVE + OpenSSF) | **1-call `GO / WARN / BLOCK` gate:** 6-LLM outage failover + CISA KEV/OSV + OpenSSF Scorecard |
| **3** | **`webin_sec_13f_qoq_diff`** | `sec-edgar-api` (`fintech` suite) | CUSIP-deduped 13F-HR QoQ portfolio diff (new/exited/increased/decreased, D1-cached, Berkshire/30+ funds/any CIK) |
| **4** | **`webin_sec_form4_insider_buys`** | `sec-edgar-api` (`fintech` suite) | Zero-noise C-suite & Director open-market Form 4 buys (`Code P >= $250k`, D1-cached) |
| **5** | **`webin_security_headers_compat`** | `web-asm-techstack-api` (`devsecops` suite) | SecurityHeaders.com (April 2026 sunset) drop-in grader (`A+`–`F`) + Nginx, CF Workers, Vercel & Next.js fixes |
| **6** | **`webin_security_headers_batch`** | `web-asm-techstack-api` (`devsecops` suite) | CI/CD batch security headers gate for up to 20 URLs with configurable `minGrade` (`ciPassed`) |
| 7 | `webin_sec_edgar_intel` | `sec-edgar-api` (8 APIs) | Form 4 `insider_trades`, `13f_holdings` (30+ funds), `13f_qoq_diff`, `form4_insider_buys_feed`, `financials`, `company_resolve`, `recent_filings`, `screener` |
| 8 | `webin_fda_biotech_catalysts` | `fda-clinical-api` (6 APIs) | `catalyst_calendar`, `drug_label` (boxed warnings), `clinical_trials`, `adverse_events`, `drug_approvals`, `drug_recalls` |
| 9 | `webin_kyb_ofac_screen` | `kyb-sanctions-api` (6 APIs) | `screen_entity` (SHA-256 receipt), `sanctions_screen` (20k+ OFAC SDN), `wallet_sanctions`, `lei_lookup`, `ownership_tree` |
| 10 | `webin_govcon_contracts` | `govcon-intel-api` (6 APIs) | `expiring_contracts` (NAICS recompetes), `contractor_profile`, `awards_search`, `agency_spending`, `federal_regulations` |
| 11 | `webin_cve_kev_triage` | `cve-kev-intel-api` (6 APIs) | `cve_triage` (CISA KEV + FIRST EPSS), `package_audit` (OSV.dev), `sbom_batch` / `repo_sbom_audit`, `cisa_kev_feed`, `epss_top`, `vendor_advisories` |
| 12 | `webin_fed_macro_liquidity` | `macro-liquidity-api` (6 APIs) | `macro_dashboard`, `fed_liquidity` (SOMA−TGA−RRP), `policy_rates` (SOFR/EFFR), `treasury_debt`, `fx_rates`, `country_macro` |
| 13 | `webin_domain_bgp_security` | `domain-bgp-intel-api` (6 APIs) | `domain_risk_triage`, `email_deliverability` (SPF/DMARC/BIMI), `domain_whois`, `ip_bgp_intel` (RPKI), `asn_profile`, `dns_security_audit` |
| 14 | `webin_oss_supplychain_audit` | `oss-supplychain-api` (6 APIs) | `supply_chain_triage`, `package_health`, `dependency_tree`, `openssf_scorecard`, `license_compliance`, `download_velocity` |
| 15 | `webin_ai_citation_verifier` | `sci-citation-api` (6 APIs) | `verify_citation` (hallucination/retraction check), `paper_search`, `author_profile`, `pubmed_clinical`, `arxiv_radar`, `topic_frontier` |
| 16 | `webin_web_asm_techstack` | `web-asm-techstack-api` (8 APIs) | `site_dossier`, `tech_stack` (101+ fingerprints), `security_headers`, `security_headers_compat`, `security_headers_batch`, `ct_subdomains`, `ai_crawler_policy` (`llms.txt`), `redirect_chain` |
| 17 | `webin_georisk_supplychain` | `georisk-weather-api` (6 APIs) | `supply_chain_risk` (6-source), `weather_ops`, `air_quality`, `marine_sea_state`, `earthquakes`, `space_weather` |
| 18 | `webin_cloud_status_radar` | `cloud-status-api` (6 APIs) | `ai_failover` (6-LLM router: OpenAI/Anthropic/GCP/AWS/Groq/Cohere), `vendor_status` (28 providers), `stack_health` (0–100 blast radius), `incidents_feed`, `internet_outages` (Georgia Tech IODA), `endpoint_probe` |
| 19 | `webin_saas_ai_market_intel` | `x402-mcp-gateway` (46 APIs) | `ai_mcp_intel` (450+ LLM prices), `saas_pricing`, `guardrail_batch` (`<2ms`), `prediction_arb_live`, `kr_investor_flow`, `structured_web_extract` |
| 20 | `webin_account_status` | Local (0 calls) | Inspects active key source, cached trial remaining quota, full 13-gateway catalog & upgrade links |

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

> Leave `WEBIN_API_KEY` unset to auto-provision a free 25-call trial key in `~/.webin-mcp/credentials.json` on your first call. When ready for production (`10,000 calls/mo` across all `13` gateways / `122` APIs), activate your instant [**Polar.sh `$19/mo` All-Access Pro Key**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) via `env.WEBIN_API_KEY`.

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

- **Unified Edge API Base URL (`122+` APIs):** https://api.webinstudio.co.kr
- **Polar.sh `$19/mo` All-Access Pro Key (All 13 Gateways · 122+ APIs · 10,000 calls/mo):** https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K
- **RapidAPI Hub Storefronts:** https://rapidapi.com/organization/webinstudio-plugins
- **API.market Storefront:** https://api.market/store/webinstudio
- **MCPize Managed MCP Storefront:** https://mcpize.com/mcp/webin-intelligence-security-suite
- **Base Mainnet USDC x402 (`eip155:8453`):** https://api.webinstudio.co.kr/.well-known/x402.json
- **Publisher:** Webin Studio (`웹인스튜디오`, Business Reg. `145-65-00656`) · `support@webinstudio.co.kr`

<!-- mcp-name: io.github.webinstudio-plugins/webin-all-access-mcp -->
