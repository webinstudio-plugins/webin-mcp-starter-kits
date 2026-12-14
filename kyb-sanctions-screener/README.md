# Global Corporate KYB (GLEIF LEI Ownership) & US Treasury OFAC SDN Sanctions Screener CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's Global Corporate KYB & US Treasury OFAC SDN Sanctions API](https://webinstudio-kyb-sanctions-api.thenthenthen.workers.dev/)**.

Verify global legal entities via the official **GLEIF Global LEI (ISO 17442)** Level 1 & Level 2 parent/subsidiary ownership registry, screen counterparties against all **20,028 daily-synced US Treasury OFAC SDN & Consolidated Non-SDN entries** (plus **21,342 aliases**) and **1,063 sanctioned digital currency wallet addresses**, verify corporate DNS (`A`/`MX`/`SPF`/`DMARC`), generate tamper-evident **SHA-256 compliance audit receipts**, and automatically alert **Slack or Discord webhooks** on `BLOCK` / `REVIEW` verdicts.

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
python kyb_screener.py screen "Apple Inc" --country US --domain apple.com
python kyb_screener.py sanctions "Lazarus Group"
python kyb_screener.py wallet 0x098B716B8Aaf21512996dC57EB0615e2383E2f96
python kyb_screener.py lei "Apple Inc" --country US
python kyb_screener.py tree HWUPKR0MPOU8FGXBT394
python kyb_screener.py batch --names "Apple Inc,Lazarus Group,Sberbank" --wallets "0x098B716B8Aaf21512996dC57EB0615e2383E2f96"
```

Add `--json` to any subcommand for machine-readable JSON output, or `--webhook https://hooks.slack.com/...` (or a Discord webhook URL) to send automatic alerts whenever a `BLOCK` or `REVIEW` verdict is returned.

```bash
# Machine-readable JSON output + automatic Slack/Discord alert on BLOCK/REVIEW
python kyb_screener.py sanctions "Lazarus Group" --webhook "$SLACK_WEBHOOK_URL" --json
```

---

## Verified Live Terminal Output

### 1. All-in-One Corporate KYB Onboarding Verdict (`Apple Inc -> CLEAR`)

```bash
python kyb_screener.py screen "Apple Inc" --country US --domain apple.com
```

```text
=== All-in-One Corporate KYB & OFAC Compliance Verdict: Apple Inc. -> [CLEAR] ===
Verdict    : CLEAR | Risk Score: 0/100 | LEI: HWUPKR0MPOU8FGXBT394 (ACTIVE) | Country: US
OFAC Screen: CLEAR (topScore=0, matches=0)
Domain DNS : apple.com | Resolvable=True | A=True MX=True SPF=True DMARC=True (emailReadiness=HIGH)
SHA-256    : 15939a2612719f9cbcd68bc94100a208c95a7bf80413b40fa573e9b053a8d77a (screenedAt=2026-12-14T07:32:06.887Z, Treasury=2026-12-09)
+----------+---------------------------+--------------------------------------------------------------------------+
| Severity | Finding Code              | Details                                                                  |
+----------+---------------------------+--------------------------------------------------------------------------+
| INFO     | OFAC_SANCTIONS_CLEAR      | No US Treasury OFAC SDN/Consolidated matches found (4369 shard candid... |
| INFO     | GLEIF_LEI_VERIFIED_ACTIVE | Verified active GLEIF LEI HWUPKR0MPOU8FGXBT394 (Apple Inc., jurisdict... |
| INFO     | DOMAIN_DNS_VERIFIED       | Domain apple.com resolves live (A=true, MX=true, SPF=true, DMARC=true... |
+----------+---------------------------+--------------------------------------------------------------------------+
```

### 2. Full 20,028-Entry US Treasury OFAC SDN Sanctions Screening (`Lazarus Group -> BLOCK`)

```bash
python kyb_screener.py sanctions "Lazarus Group"
```

```text
=== US Treasury OFAC SDN & Consolidated Screening: Lazarus Group -> [BLOCK] ===
Verdict: BLOCK | Top Score: 100/100 | Total Matches: 2 | Index: 20,028 entries / 1,063 wallets (Treasury 2026-12-09)
+---------+--------------------------------+--------+------+----------------+-------------+---------+
| OFAC ID | Matched Name                   | Type   | List | Programs       | Score       | Wallets |
+---------+--------------------------------+--------+------+----------------+-------------+---------+
| 27307   | LAZARUS GROUP                  | entity | SDN  | DPRK3          | 100 (EXACT) | 8       |
| 47496   | LIMITED LIABILITY COMPANY A... | entity | SDN  | RUSSIA-EO14024 | 75 (FUZZY)  | 0       |
+---------+--------------------------------+--------+------+----------------+-------------+---------+
```

### 3. OFAC Sanctioned Crypto Wallet Lookup (`0x098B716B... -> BLOCK`)

```bash
python kyb_screener.py wallet 0x098B716B8Aaf21512996dC57EB0615e2383E2f96
```

```text
=== US Treasury OFAC Sanctioned Crypto Wallet Check -> [BLOCK] ===
Address   : 0x098B716B8Aaf21512996dC57EB0615e2383E2f96 | Sanctioned: True | Risk Score: 100/100
Chain Hint: EVM (ETH/ERC-20/BSC/Polygon) | Currency Tag: ETH | Indexed Wallets: 1,063 (Treasury 2026-12-09)
+---------+-------------------+--------+------+----------+
| OFAC ID | Owning SDN Entity | Type   | List | Programs |
+---------+-------------------+--------+------+----------+
| 27307   | LAZARUS GROUP     | entity | SDN  | DPRK3    |
+---------+-------------------+--------+------+----------+
```

---

## Unlock Full Uncapped Screening (Auto-Detected via Environment Variables)

Without an API key, `kyb_screener.py` runs in free `--preview` mode calling `/v1/preview/kyb/*` (capped at top 3 rows). Export **either** environment variable below to upgrade automatically to uncapped `/v1/kyb/*` endpoints (up to 50 LEI/OFAC matches, up to 20 Level 2 subsidiaries, and 25-item batch throughput):

```bash
# Option A: Polar $19/mo All-Access Pro Key (unlocks ALL 64 Webin Studio APIs: KYB/OFAC + FDA + SEC EDGAR + KRX + Arb + Guardrails)
export WEBIN_API_KEY="WEBIN_API_..."
python kyb_screener.py batch --names "Apple Inc,Siemens,Stripe,Lazarus Group,Sberbank" --wallets "0x098B716B8Aaf21512996dC57EB0615e2383E2f96"

# Option B: RapidAPI Hub subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python kyb_screener.py tree HWUPKR0MPOU8FGXBT394
```

Pass `--preview` anytime to force free zero-signup preview mode even when keys are configured.

### Billing & MCP Integration Rails

| Rail | Pricing / Access | Link |
| :--- | :--- | :--- |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 64 APIs** across KYB/OFAC + FDA + SEC EDGAR + x402 Gateway) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **RapidAPI Hub (Webin Studio)** | **`$0` Free → Paid Tiers** (Credit Card) | [**Browse RapidAPI Hub →**](https://rapidapi.com/organization/webinstudioplugins) |
| **MCPize Managed MCP Storefronts** | Claude Desktop / Cursor / VS Code (Stripe + Base USDC) | [**View on MCPize →**](https://mcpize.com/mcp/webin-intelligence-security-suite) |
| **Official MCP Registry** | `io.github.webinstudio-plugins/kyb-sanctions-mcp@1.0.0` | `POST https://webinstudio-kyb-sanctions-api.thenthenthen.workers.dev/mcp` |
| **x402 Autonomous Agent Rail** | **`$0.01–$0.025`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-kyb-sanctions-api.thenthenthen.workers.dev/.well-known/x402.json) |
| **Webin Studio Product Portal** | Live playgrounds, OpenAPI specs & commercial catalog | [**Open Product Portal →**](https://webinstudio-plugins.github.io/webin-studio-products/) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```

---

## Publisher & Support

- **Publisher:** Webin Studio (`145-65-00656`)
- **Support:** support@webinstudio.co.kr
