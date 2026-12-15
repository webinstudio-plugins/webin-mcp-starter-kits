# Cloud, AI & SaaS Outage Radar, LLM Failover Health & Global Internet Disruption CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's Cloud, AI & SaaS Outage Radar, LLM Failover Health & Global Internet Disruption API](https://webinstudio-cloud-status-api.thenthenthen.workers.dev/)** — our **13th Edge Gateway (`118` Paid Commercial APIs)**.

Monitor **20 official tier-1 Cloud/AI/DevOps/Payments/Database vendor Statuspage v2 feeds** (`OpenAI`, `Anthropic`, `Cloudflare`, `GitHub`, `Stripe`, `Vercel`, `Supabase`, `Sentry`, `npm`, `PyPI`, `Netlify`, `Linear`, `Twilio`, `Discord`, `Atlassian`, `DigitalOcean`, `MongoDB`, `Snowflake`, `Render`, `HashiCorp`), **automated AI agent OpenAI/Anthropic LLM failover routing**, **custom 1–10 vendor stack blast-radius scoring (0–100 + Slack/PagerDuty summaries)**, **cross-vendor severity-sorted active incident feeds**, **Georgia Tech IODA API v2 global ISP/ASN/country internet outages**, and **SSRF-hardened synthetic HTTPS endpoint probing** — with built-in **1-command free 25-call cross-gateway trial key minting (`--trial-key`)** and automatic **Slack or Discord webhook alerts**.

> **Try it in your browser (zero signup + 1-Click Free 25-Call Trial Key):** [Live Cloud, AI & SaaS Outage Radar Playground #15 (`cloud-status-radar.html`) →](https://webinstudio-plugins.github.io/webin-studio-products/cloud-status-radar.html)

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
# 1. Automated AI agent stack health & OpenAI/Anthropic LLM failover routing verdict
python status_radar.py failover --preferred-llm anthropic

# 2. Single-vendor real-time status & degraded components (20 supported providers)
python status_radar.py vendor openai
python status_radar.py vendor anthropic

# 3. Custom 1-10 vendor stack availability score (0-100), blast radius & PagerDuty summary
python status_radar.py stack openai,anthropic,stripe,github,cloudflare,vercel

# 4. Live severity-sorted active incidents across all 20 vendors (or by category)
python status_radar.py incidents --category all

# 5. Global ISP, ASN & country internet outage alerts (Georgia Tech IODA API v2)
python status_radar.py outages --hours 24

# 6. SSRF-hardened synthetic HTTPS endpoint health probe (TTFB, redirects & CDN detection)
python status_radar.py probe https://stripe.com
```

Need uncapped full payloads right away? Mint a **free 25-call / 24-hour cross-gateway trial key** (works across **all 13 Webin Studio gateways / 118 paid APIs**, no credit card required) in one command:

```bash
# Mint and print your free 25-call cross-gateway WEBIN_TRIAL_... key
python status_radar.py --trial-key

# Or auto-mint a free trial key and immediately execute a full uncapped paid assessment!
python status_radar.py failover --trial-key --json
```

Add `--json` to any subcommand for SRE/CI/AI-agent pipelines, or `--webhook https://hooks.slack.com/...` (or Discord webhook URL) to fire instant alerts on **`VENDOR_OUTAGE`**, **`LLM_FAILOVER_RECOMMENDED`**, **`STACK_BLAST_RADIUS_DEGRADED`**, **`CRITICAL_OR_MAJOR_INCIDENT`**, **`GLOBAL_INTERNET_DISRUPTION`**, or **`ENDPOINT_PROBE_DEGRADED`**:

```bash
python status_radar.py stack openai,anthropic,stripe,github,cloudflare,vercel --webhook "$SLACK_WEBHOOK_URL" --json
```

---

## Unlock Full Uncapped Outage Feeds (Instant Free Trial, Polar `$19/mo` All-118, RapidAPI, MCPize)

Without an API key, `status_radar.py` runs in free `--preview` mode calling `/v1/preview/status/*`. Upgrade automatically to uncapped `/v1/status/*` endpoints (full 50-incident cross-vendor feeds, 10-vendor stack blast-radius alerts, 50-alert Georgia Tech IODA feeds & complete redirect trace diagnostics) via:

```bash
# Option A: Free 25-Call Cross-Gateway Trial Key (instant, no credit card, all 13 gateways / 118 APIs)
python status_radar.py --trial-key
export WEBIN_API_KEY="WEBIN_TRIAL_..."
python status_radar.py incidents --limit 50

# Option B: Polar $19/mo All-Access Pro Key (unlocks ALL 118 Webin Studio APIs across all 13 gateways)
export WEBIN_API_KEY="WEBIN_API_..."
python status_radar.py failover

# Option C: RapidAPI subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python status_radar.py vendor openai
```

### Billing, Live Playground & MCP Integration Rails

| Rail | Pricing / Access | Link |
| :--- | :--- | :--- |
| **Live Browser Playground #15** | **`$0`** Zero Signup + 1-Click 25-Call Free Trial Key (AI Failover, 20 Vendors, Stack Health, Incidents, IODA Outages, Endpoint Probe) | [**Open Live Cloud & AI Outage Radar (`cloud-status-radar.html`) →**](https://webinstudio-plugins.github.io/webin-studio-products/cloud-status-radar.html) |
| **Instant Free 25-Call Trial Key** | **`$0`** (No Card · 24h · All **118 APIs across all 13 gateways**) | `POST https://webinstudio-cloud-status-api.thenthenthen.workers.dev/v1/trial-key` |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 118 APIs across all 13 edge gateways · 10,000 calls/mo**) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **Official MCP Registry (#15)** | `io.github.webinstudio-plugins/cloud-status-outage-mcp@1.0.0` | `POST https://webinstudio-cloud-status-api.thenthenthen.workers.dev/mcp` |
| **Unified `webin-mcp` PyPI Bridge (`v1.2.0`)** | `uvx webin-mcp` (All 13 Gateways · 118 APIs · `webin_cloud_status_radar`) | [**PyPI `webin-mcp` →**](https://pypi.org/project/webin-mcp/) |
| **x402 Autonomous Agent Rail** | **`$0.008–$0.015`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-cloud-status-api.thenthenthen.workers.dev/.well-known/x402) |
| **Webin Studio Product Portal** | 15 Live Playgrounds, 14 Starter Bots & 118 Paid APIs | [**Open Product Portal →**](https://webinstudio-plugins.github.io/webin-studio-products/) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```

---

## Publisher & Support

- **Publisher:** Webin Studio (`145-65-00656`)
- **Support:** support@webinstudio.co.kr
