# Domain Security, Email Deliverability (SPF/DMARC/DKIM/BIMI), ICANN RDAP & BGP/RPKI ASN Auditor CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's Domain Security, Email Deliverability (SPF/DMARC/DKIM/BIMI), ICANN RDAP WHOIS & RIPE Stat BGP/RPKI ASN Intelligence API](https://webinstudio-domain-bgp-intel-api.thenthenthen.workers.dev/)**.

Audit real-time **email authentication & deliverability** (MX, SPF RFC 7208 10-lookup check, DMARC `p/sp/pct/rua`, MTA-STS, BIMI/VMC, DKIM selectors), **official ICANN RDAP WHOIS** (domain age, expiry countdown, registrar IANA ID, EPP transfer locks & CAA), **RIPE Stat IP BGP origin ASN & RPKI ROA validation**, **ASN IPv4/IPv6 prefix profiles & abuse contacts**, **parallel DNSSEC/CAA/IPv6 security posture**, and **unified SOC / anti-phishing / KYB domain risk triage** — with built-in **1-command free 25-call cross-gateway trial key minting (`--trial-key`)** and automatic **Slack or Discord webhook alerts** on `HIGH_RISK_PHISHING`, `ELEVATED_RISK`, `RPKI invalid`, or email deliverability grades `D`/`F`.

> **Try it in your browser (zero signup + 1-Click Free 25-Call Trial Key):** [Live Domain Security, Email Auth, RDAP & BGP/RPKI Playground (`domain-audit.html`) →](https://webinstudio-plugins.github.io/webin-studio-products/domain-audit.html)

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
python domain_auditor.py email stripe.com
python domain_auditor.py email cloudflare.com
python domain_auditor.py whois stripe.com
python domain_auditor.py ip 1.1.1.1
python domain_auditor.py asn AS13335
python domain_auditor.py dns stripe.com
python domain_auditor.py triage stripe.com
```

Need uncapped full payloads right away? Mint a **free 25-call / 24-hour cross-gateway trial key** (works across **all 8 Webin Studio gateways / 88 paid APIs**, no credit card required) in one command:

```bash
# Mint and print your free 25-call cross-gateway WEBIN_TRIAL_... key
python domain_auditor.py --trial-key

# Or auto-mint a free trial key and immediately execute a full uncapped paid query!
python domain_auditor.py triage stripe.com --trial-key --json
```

Add `--json` to any subcommand for machine-readable SIEM/SOAR/CI JSON output, or `--webhook https://hooks.slack.com/...` (or a Discord webhook URL) to fire instant alerts whenever **`HIGH_RISK_PHISHING`**, **`ELEVATED_RISK`**, **`RPKI invalid`**, or **email grade `D`/`F`** is detected:

```bash
# Machine-readable JSON + automatic Slack/Discord alert on phishing / RPKI invalid / email grade D or F
python domain_auditor.py triage suspicious-domain.example --webhook "$SLACK_WEBHOOK_URL" --json
```

---

## Verified Live Terminal Outputs

### 1. Email Deliverability & Auth Audit (`stripe.com` `92/A` · `cloudflare.com` `100/A+`)

```bash
python domain_auditor.py email stripe.com
python domain_auditor.py email cloudflare.com
```

```text
=== Email Deliverability & Auth Audit: stripe.com ===
Deliverability : 92/100 (Grade A) | Mail Provider: Google Workspace
MX Records     : 5 host(s) | Primary: aspmx.l.google.com
SPF (RFC 7208) : PRESENT | Policy: SOFT_FAIL | Lookups: 3/10 (OK)
DMARC Policy   : PRESENT | p=reject | sp=reject | pct=100% | RUA: YES
MTA-STS / BIMI : MTA-STS MISSING | BIMI MISSING (VMC: NO) | DKIM Selectors: google
+----------+-------------------------+--------+
| Priority | MX Host                 | TTL    |
+----------+-------------------------+--------+
| 10       | aspmx.l.google.com      | 86,400 |
| 20       | alt1.aspmx.l.google.com | 86,400 |
| 20       | alt2.aspmx.l.google.com | 86,400 |
+----------+-------------------------+--------+
Remediation Actions:
  - Tighten SPF all mechanism on stripe.com from ~all (softfail) to -all (hardfail) once all legitimate senders are audited.
  - Publish MTA-STS record at _mta-sts.stripe.com and policy file to prevent SMTP downgrade attacks.

=== Email Deliverability & Auth Audit: cloudflare.com ===
Deliverability : 100/100 (Grade A+) | Mail Provider: Custom
MX Records     : 4 host(s) | Primary: mxa-canary.global.inbound.cf-emailsecurity.net
SPF (RFC 7208) : PRESENT | Policy: HARD_FAIL | Lookups: 6/10 (OK)
DMARC Policy   : PRESENT | p=reject | sp=reject | pct=100% | RUA: YES
MTA-STS / BIMI : MTA-STS PRESENT | BIMI PRESENT (VMC: YES) | DKIM Selectors: -
```

### 2. ICANN RDAP Domain WHOIS (`stripe.com` `11,416d` · `SafeNames Ltd.` · Transfer Lock Active)

```bash
python domain_auditor.py whois stripe.com
```

```text
=== ICANN RDAP Domain WHOIS & Registration Intel: stripe.com ===
Registrar      : SafeNames Ltd. (IANA ID: 447) | RDAP: AVAILABLE
Domain Age     : 11,416 days (31.26 yrs) | Registered: 1995-09-12T04:00:00Z
Expiration     : 2027-09-11T04:00:00Z (270 days remaining) | Newly Registered (<30d): NO
Security Locks : Transfer Lock ACTIVE | Delete Lock ACTIVE | DNSSEC: UNSIGNED (DS=0)
DNS & CAA      : NS Provider: AWS Route 53 | CAA Issuers: amazon.com, digicert.com, visa.com
```

### 3. RIPE Stat IP BGP & RPKI Validation (`1.1.1.1` `AS13335` · `RPKI VALID`) & ASN Profile

```bash
python domain_auditor.py ip 1.1.1.1
python domain_auditor.py asn AS13335
```

```text
=== RIPE Stat IP BGP Origin ASN & RPKI Intel: 1.1.1.1 (IPv4) ===
Origin ASN     : AS13335 — CLOUDFLARENET - Cloudflare, Inc. | Prefix: 1.1.1.0/24
RPKI ROA State : VALID | Announced: YES | Hosting Class: CDN_EDGE_WAF
Geo & Registry : Country AU | RIR: APNIC | Abuse: helpdesk@apnic.net
RDAP Block     : APNIC-LABS (1.1.1.0 - 1.1.1.255) | Org: APNICRANDNET Infrastructure Contact
+------------+------------+------------+----------+
| ROA Origin | Prefix     | Max Length | Validity |
+------------+------------+------------+----------+
| AS13335    | 1.1.1.0/24 | 24         | VALID    |
+------------+------------+------------+----------+

=== RIPE Stat ASN Routing Profile: AS13335 ===
AS Holder      : CLOUDFLARENET - Cloudflare, Inc. | Announced: YES | RIR: ARIN
Classification : CDN_EDGE_WAF | Scale: TIER1_OR_HYPERSCALE | Cloud/Hosting: YES
Prefix Counts  : Total 5,931 (IPv4 2,737 | IPv6 3,194 | IPv6 Share 53.85%)
Abuse / IANA   : Abuse abuse@cloudflare.com | IANA Block: 13312-15359 (Assigned by ARIN)
```

### 4. Unified SOC / Phishing / KYB Domain Risk Triage (`stripe.com` `ESTABLISHED_TRUSTED` · `0/100`)

```bash
python domain_auditor.py triage stripe.com
```

```text
=== Unified SOC / Phishing / KYB Domain Risk Triage: stripe.com ===
Trust Verdict  : ESTABLISHED_TRUSTED | Risk Score: 0/100
RDAP & Locks   : Registrar SafeNames Ltd. | Age 11,416d (31.26y) | Expiry 270d | Transfer Lock: ACTIVE
Email & DNS    : Email 87/100 (A, Google Workspace, DMARC p=reject) | DNS 58/100 (D)
Primary IP/BGP : 198.137.150.41 | AS16509 (AMAZON-02 - Amazon.com, Inc.) | Prefix 198.137.150.0/24 | RPKI: VALID
+----------+--------+-------------------------+------------------------------------------------------------+
| Severity | Impact | Signal Factor           | Detail                                                     |
+----------+--------+-------------------------+------------------------------------------------------------+
| POSITIVE | -15    | ESTABLISHED_DOMAIN_AGE  | Well-established domain registered 11416 days (31.26 ye... |
| POSITIVE | -5     | REGISTRAR_TRANSFER_LOCK | Registrar transfer prohibition lock is active.             |
| POSITIVE | -6     | DMARC_ENFORCED          | Enforced DMARC policy active (p=reject, pct=100%).         |
+----------+--------+-------------------------+------------------------------------------------------------+
```

---

## Unlock Full Uncapped Audits (Instant Free Trial, Polar `$19/mo` All-88, RapidAPI #12, MCPize #8)

Without an API key, `domain_auditor.py` runs in free `--preview` mode calling `/v1/preview/net/*` (trimmed MX/SPF/RDAP/BGP arrays). Upgrade automatically to uncapped `/v1/net/*` endpoints using **any** of these 3 rails:

```bash
# Option A: Free 25-Call Cross-Gateway Trial Key (instant, no credit card, works across all 8 gateways / 88 APIs)
python domain_auditor.py --trial-key
export WEBIN_API_KEY="WEBIN_TRIAL_..."
python domain_auditor.py email stripe.com --dkim-selector google

# Option B: Polar $19/mo All-Access Pro Key (unlocks ALL 88 Webin Studio APIs across all 8 gateways)
export WEBIN_API_KEY="WEBIN_API_..."
python domain_auditor.py triage stripe.com

# Option C: RapidAPI #12 subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python domain_auditor.py ip 1.1.1.1
```

Pass `--preview` anytime to force free zero-signup preview mode even when keys are configured.

### Billing, Live Playground & MCP Integration Rails

| Rail | Pricing / Access | Link |
| :--- | :--- | :--- |
| **Live Browser Playground #10** | **`$0`** Zero Signup + 1-Click 25-Call Free Trial Key (Email Grader, RDAP WHOIS, IP BGP/RPKI, ASN Profile, SOC Risk Triage) | [**Open Live Domain & BGP Playground (`domain-audit.html`) →**](https://webinstudio-plugins.github.io/webin-studio-products/domain-audit.html) |
| **Instant Free 25-Call Trial Key** | **`$0`** (No Card · 24h · All **88 APIs across all 8 gateways**) | `POST https://webinstudio-domain-bgp-intel-api.thenthenthen.workers.dev/v1/trial-key` |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 88 APIs across all 8 edge gateways**) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **RapidAPI #12 Storefront** | **`$0` Free → Paid Tiers** (Credit Card) | [**Domain Security, Email Auth, RDAP & BGP/RPKI API →**](https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default/api/domain-security-email-auth-rdap-bgp-rpki-api) |
| **MCPize #8 Managed MCP** | Claude Desktop / Cursor / VS Code (Stripe + Base USDC) | [**Domain Email Auth, RDAP & BGP/RPKI MCP →**](https://mcpize.com/mcp/domain-email-auth-rdap-bgp-mcp) |
| **Official MCP Registry (#9)** | `io.github.webinstudio-plugins/domain-bgp-intel-mcp@1.0.0` | `POST https://webinstudio-domain-bgp-intel-api.thenthenthen.workers.dev/mcp` |
| **x402 Autonomous Agent Rail** | **`$0.01–$0.02`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-domain-bgp-intel-api.thenthenthen.workers.dev/.well-known/x402) |
| **Webin Studio Product Portal** | 10 Live Playgrounds, 9 Starter Bots & OpenAPI Specs | [**Open Product Portal →**](https://webinstudio-plugins.github.io/webin-studio-products/) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```

---

## Publisher & Support

- **Publisher:** Webin Studio (`145-65-00656`)
- **Support:** support@webinstudio.co.kr
