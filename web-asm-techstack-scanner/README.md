# Website Tech Stack (BuiltWith/Wappalyzer Alt), HTTP Security Headers Grader, TLS CT Subdomains & AI Crawler Policy CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's Website Tech Stack, HTTP Security Headers Grader, TLS CT Subdomains & AI Crawler Policy API](https://webinstudio-web-asm-techstack-api.thenthenthen.workers.dev/)** — our **11th Edge Gateway (`106` Paid Commercial APIs)**.

Fingerprint **75+ website technologies & enterprise SaaS DNS TXT verification signals** (BuiltWith / Wappalyzer alternative), grade **HTTPS security headers & Set-Cookie flags** (`0–100` score, `A+..F` grade, prioritized remediation), discover **TLS Certificate Transparency subdomains** (wildcard certs, CA issuers, 30-day expiry countdowns & critical attack-surface prefixes like `admin`/`staging`/`vpn`/`internal`), audit **12 AI crawlers in `robots.txt` alongside `llms.txt` & RFC 9116 `security.txt`**, trace **SSRF-guarded 8-hop HTTP redirect chains & IDN homograph risk**, and synthesize **unified single-call ASM Site Dossiers** — with built-in **1-command free 25-call cross-gateway trial key minting (`--trial-key`)** and automatic **Slack or Discord webhook alerts**.

> **Try it in your browser (zero signup + 1-Click Free 25-Call Trial Key):** [Live Website Tech Stack, Security Headers, CT Subdomains & AI Policy Playground #13 (`web-asm-scanner.html`) →](https://webinstudio-plugins.github.io/webin-studio-products/web-asm-scanner.html)

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
# 1. Fingerprint 75+ website technologies & SaaS DNS TXT signals (BuiltWith/Wappalyzer Alt)
python asm_scanner.py tech stripe.com

# 2. Grade HTTPS security headers & Set-Cookie flags (0-100 score, A+..F)
python asm_scanner.py headers stripe.com

# 3. Discover TLS Certificate Transparency subdomains & critical attack-surface prefixes
python asm_scanner.py subdomains stripe.com

# 4. Audit 12 AI crawlers in robots.txt, llms.txt & RFC 9116 security.txt
python asm_scanner.py ai-policy stripe.com
python asm_scanner.py ai-policy nytimes.com

# 5. SSRF-guarded manual HTTP redirect chain tracer & IDN homograph audit
python asm_scanner.py redirects http://stripe.com

# 6. Unified single-call ASM Site Dossier (all 5 probes in parallel)
python asm_scanner.py dossier stripe.com
```

Need uncapped full payloads right away? Mint a **free 25-call / 24-hour cross-gateway trial key** (works across **all 11 Webin Studio gateways / 106 paid APIs**, no credit card required) in one command:

```bash
# Mint and print your free 25-call cross-gateway WEBIN_TRIAL_... key
python asm_scanner.py --trial-key

# Or auto-mint a free trial key and immediately execute a full uncapped paid scan!
python asm_scanner.py dossier stripe.com --trial-key --json
```

Add `--json` to any subcommand for machine-readable AppSec/ASM CI pipelines, or `--webhook https://hooks.slack.com/...` (or a Discord webhook URL) to fire instant alerts on **`SECURITY_HEADERS_LOW_GRADE`**, **`CRITICAL_ATTACK_SURFACE_SUBDOMAIN`**, **`TLS_CERT_EXPIRING_30D`**, **`HTTPS_NOT_ENFORCED`**, **`IDN_HOMOGRAPH_RISK`**, **`SECURITY_TXT_EXPIRED`**, **`AI_CRAWLERS_BLOCKED_ALL`**, or **`HIGH_RISK_ASM_POSTURE`**:

```bash
# Machine-readable JSON + automatic Slack/Discord ASM posture alert
python asm_scanner.py dossier stripe.com --webhook "$SLACK_WEBHOOK_URL" --json
```

---

## Verified Live Terminal Outputs

### 1. Tech Stack Fingerprinter & HTTP Security Headers Grader

```bash
python asm_scanner.py tech stripe.com
python asm_scanner.py headers stripe.com
```

```text
=== Website Tech Stack & Enterprise SaaS Signals: stripe.com ===
Final URL      : https://stripe.com/en-us (HTTP 200) | HTML Inspected: 204,800 B
Detected       : 7 technologies (catalog 76) | SaaS DNS TXT Signals: 13 | SPF: YES

=== HTTP Security Headers & Set-Cookie Grader: stripe.com ===
Security Score : 84/100 | Grade: A- | HTTP 200 (https://stripe.com/en-us)
HSTS           : YES (max-age=63,072,000, subdomains=YES, preload=YES)
CSP            : YES (18 directives, unsafe-inline=NO, unsafe-eval=NO)
```

### 2. Unified ASM Site Dossier (All 5 Probes in Parallel)

```bash
python asm_scanner.py dossier stripe.com
```

```text
=== Unified Attack Surface Management (ASM) Site Dossier: stripe.com ===
Posture Score  : 85/100 | Grade: A- | Attack Surface Risk Tier: MODERATE
Probes Active  : tech-stack, security-headers, ai-crawler-policy, redirect-chain, ct-subdomains
```

---

## Unlock Full Uncapped ASM Scans (Instant Free Trial, Polar `$19/mo` All-106, RapidAPI, MCPize)

Without an API key, `asm_scanner.py` runs in free `--preview` mode calling `/v1/preview/asm/*` (trimmed tech lists, top 10 CT subdomains, top 5 AI crawlers). Upgrade automatically to uncapped `/v1/asm/*` endpoints (up to 200 CT subdomains, full 76-signature tech stacks, all 12 AI crawlers & complete Set-Cookie/remediation audits) using **any** of these 3 rails:

```bash
# Option A: Free 25-Call Cross-Gateway Trial Key (instant, no credit card, works across all 11 gateways / 106 APIs)
python asm_scanner.py --trial-key
export WEBIN_API_KEY="WEBIN_TRIAL_..."
python asm_scanner.py subdomains stripe.com --limit 200

# Option B: Polar $19/mo All-Access Pro Key (unlocks ALL 106 Webin Studio APIs across all 11 gateways)
export WEBIN_API_KEY="WEBIN_API_..."
python asm_scanner.py dossier stripe.com

# Option C: RapidAPI subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python asm_scanner.py tech stripe.com
```

Pass `--preview` anytime to force free zero-signup preview mode even when keys are configured.

### Billing, Live Playground & MCP Integration Rails

| Rail | Pricing / Access | Link |
| :--- | :--- | :--- |
| **Live Browser Playground #13** | **`$0`** Zero Signup + 1-Click 25-Call Free Trial Key (Tech Stack, Security Headers, CT Subdomains, AI Crawler Policy, Redirects, ASM Dossier) | [**Open Live Web ASM & Tech Stack Scanner (`web-asm-scanner.html`) →**](https://webinstudio-plugins.github.io/webin-studio-products/web-asm-scanner.html) |
| **Instant Free 25-Call Trial Key** | **`$0`** (No Card · 24h · All **106 APIs across all 11 gateways**) | `POST https://webinstudio-web-asm-techstack-api.thenthenthen.workers.dev/v1/trial-key` |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 106 APIs across all 11 edge gateways**) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **Official MCP Registry (#12)** | `io.github.webinstudio-plugins/web-asm-techstack-mcp@1.0.0` | `POST https://webinstudio-web-asm-techstack-api.thenthenthen.workers.dev/mcp` |
| **RapidAPI Hub (15 Storefronts)** | **`$0` Free → Paid Tiers** (Credit Card) | [**Webin Studio RapidAPI Organization →**](https://rapidapi.com/organization/webinstudio-plugins) |
| **MCPize Managed MCP (11 Servers)** | Claude Desktop / Cursor / VS Code (Stripe + Base USDC) | [**MCPize Marketplace →**](https://mcpize.com/marketplace) |
| **x402 Autonomous Agent Rail** | **`$0.008–$0.02`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-web-asm-techstack-api.thenthenthen.workers.dev/.well-known/x402) |
| **Webin Studio Product Portal** | 13 Live Playgrounds, 12 Starter Bots & 106 Paid APIs | [**Open Product Portal →**](https://webinstudio-plugins.github.io/webin-studio-products/) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```

---

## Publisher & Support

- **Publisher:** Webin Studio (`145-65-00656`)
- **Support:** support@webinstudio.co.kr
