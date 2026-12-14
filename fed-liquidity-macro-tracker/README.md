# US Fed Liquidity (TGA/ON RRP/SOFR), Treasury Debt, ECB FX & Global Macro CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's US Fed Liquidity (TGA/ON RRP/SOFR), Treasury Debt, ECB FX & Global Macro Intelligence API](https://webinstudio-macro-liquidity-api.thenthenthen.workers.dev/)**.

Track real-time **US Dollar Net Liquidity (`SOMA − TGA − ON RRP`)**, **NY Fed overnight repo & policy rates (`SOFR`, `EFFR`, `OBFR`, `TGCR`, `BGCR` + FOMC target range + SOFR-EFFR bps funding stress)**, **US Sovereign Debt to the Penny (`$40.8T`) & Treasury Average Interest Rates**, **official European Central Bank (ECB) FX cross-rates & realized volatility**, **World Bank v2 sovereign macro fundamentals**, and a **single-call Institutional Macro Regime Dashboard** — with automatic **Slack or Discord webhook alerts** whenever **`DRAINING`** liquidity or **`ELEVATED`/`STRESSED`** SOFR-EFFR funding spreads are detected.

> **Try it in your browser (zero signup):** [Live US Fed Liquidity, Treasury Debt, ECB FX & Macro Playground (`macro-liquidity.html`) →](https://webinstudio-plugins.github.io/webin-studio-products/macro-liquidity.html)

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
python macro_tracker.py liquidity
python macro_tracker.py rates
python macro_tracker.py debt
python macro_tracker.py fx --base USD --symbols EUR,KRW,JPY,GBP,CNY
python macro_tracker.py country --countries USA,KOR,JPN,DEU
python macro_tracker.py dashboard
```

Add `--json` to any subcommand for machine-readable quant/CI JSON output, or `--webhook https://hooks.slack.com/...` (or a Discord webhook URL) to fire instant alerts whenever **`DRAINING`** liquidity or **`ELEVATED`/`STRESSED`** SOFR-EFFR funding spreads appear:

```bash
# Machine-readable JSON + automatic Slack/Discord alert on DRAINING liquidity or ELEVATED/STRESSED funding spreads
python macro_tracker.py dashboard --webhook "$SLACK_WEBHOOK_URL" --json
```

---

## Verified Live Terminal Outputs

### 1. US Fed Dollar Net Liquidity Pulse (`Net Liquidity $5,559B`, `EXPANSIONARY`)

```bash
python macro_tracker.py liquidity
```

```text
=== US Fed Dollar Net Liquidity Pulse (As Of 2026-12-11) ===
Net Liquidity : $5,559.12B ($5.5591T) | Regime: EXPANSIONARY
Components    : SOMA $6,365.04B - TGA $805.54B - ON RRP $0.376B (Award 4.00%, 2 counterparties)
Deltas        : Window +$234.87B (+4.41%) | 5-Session: +$71.57B
Drivers       : SOMA +$8.78B | TGA Liq Impact +$226.22B | ON RRP Liq Impact -$0.13B
SOMA Mix      : Notes/Bonds $3,595.9B | MBS $1,862.3B | Bills $594.7B | TIPS $279.6B
+------------+------------+----------+-------------+--------------------+
| Date       | SOMA ($B)  | TGA ($B) | ON RRP ($B) | Net Liquidity ($B) |
+------------+------------+----------+-------------+--------------------+
| 2026-12-11 | $6,365.04B | $805.54B | $0.376B     | $5,559.12B         |
| 2026-12-10 | $6,365.04B | $805.54B | $2.645B     | $5,556.85B         |
| 2026-12-09 | $6,365.04B | $823.02B | $0.281B     | $5,541.73B         |
| 2026-12-08 | $6,359.77B | $860.60B | $0.481B     | $5,498.69B         |
| 2026-12-07 | $6,359.77B | $885.75B | $0.686B     | $5,473.34B         |
+------------+------------+----------+-------------+--------------------+
```

### 2. NY Fed Policy & Overnight Repo Rates (`SOFR 4.15%`, `EFFR 4.14%`, `SOFR-EFFR +1 bps`, `NORMAL`)

```bash
python macro_tracker.py rates
```

```text
=== NY Fed Policy & Overnight Repo Reference Rates (As Of 2026-12-10) ===
FOMC Target   : 4.00% - 4.25% (Mid 4.125%) | SOFR-EFFR Spread: +1 bps | Funding Stress: NORMAL
Spreads (bps) : Avg SOFR-EFFR +1.8 bps | SOFR-UpperTarget -10 bps | SOFR-OBFR +2 bps | SOFR-TGCR +2 bps
+-----------+-------+-----------+-----------------+------------+----------------+
| Benchmark | Rate  | Daily Vol | 1st-99th Pctile | Dispersion | Effective Date |
+-----------+-------+-----------+-----------------+------------+----------------+
| SOFR      | 4.15% | $3,303B   | 3.95% - 4.23%   | 28 bps     | 2026-12-10     |
| EFFR      | 4.14% | $103B     | 4.11% - 4.20%   | 9 bps      | 2026-12-10     |
| OBFR      | 4.13% | $207B     | 4.03% - 4.20%   | 17 bps     | 2026-12-10     |
| TGCR      | 4.13% | $1,305B   | 3.92% - 4.16%   | 24 bps     | 2026-12-10     |
| BGCR      | 4.13% | $1,341B   | 3.92% - 4.19%   | 27 bps     | 2026-12-10     |
+-----------+-------+-----------+-----------------+------------+----------------+
```

### 3. US Sovereign Debt (`$40.8T`) & Official ECB FX Cross-Rates (`USD/KRW 1,325.50`)

```bash
python macro_tracker.py debt
python macro_tracker.py fx --base USD --symbols EUR,KRW,JPY,GBP,CNY
```

```text
=== US Sovereign Debt to the Penny & Treasury Rates (As Of 2026-12-10) ===
Total Public Debt : $40.8068T ($40,806.77B) | Public Share: 80.97%
Composition       : Held by Public $33.0410T | Intragovernmental $7.7658T
Fiscal Velocity   : Period Change -$16.11B (-0.039%) | Daily Run-Rate -$1.24B | Est. Annual Interest $1,480.06B
Avg Treasury Rate : Total Interest-Bearing 3.627% (As Of 2026-11-30) | Bills 4.101% | Notes 3.451% | Bonds 3.495% | TIPS 1.243% | Bills-Notes +65 bps

=== Official European Central Bank (ECB) FX Cross-Rates (Base: USD | As Of 2026-12-11) ===
Symbols: EUR, KRW, JPY | Window: 7 ECB trading sessions
+---------+-----------+------------+------------+-------------+-------------------+
| Pair    | Spot Rate | Period Chg | Period Low | Period High | Ann. Realized Vol |
+---------+-----------+------------+------------+-------------+-------------------+
| USD/EUR | 0.9242    | +0.065%    | 0.9191     | 0.9258      | 5.91%             |
| USD/KRW | 1,325.50  | +0.302%    | 1,312.32   | 1,325.50    | 5.89%             |
| USD/JPY | 161.20    | +0.532%    | 160.35     | 161.20      | 4.61%             |
+---------+-----------+------------+------------+-------------+-------------------+
```

---

## Unlock Full 180-Day Macro Series, 15-Currency FX & 10-Country Comparisons

Without an API key, `macro_tracker.py` runs in free `--preview` mode calling `/v1/preview/macro/*` (capped to short windows, 3 FX pairs, and 2 countries). Export **either** environment variable below to upgrade automatically to uncapped `/v1/macro/*` endpoints (up to 180-day liquidity/debt series, 90-day repo rate history, 15 ECB FX currencies, and 10 World Bank countries per call):

```bash
# Option A: Polar $19/mo All-Access Pro Key (unlocks ALL 82 Webin Studio APIs across all 7 gateways)
export WEBIN_API_KEY="WEBIN_API_..."
python macro_tracker.py liquidity --days 180
python macro_tracker.py fx --base USD --symbols EUR,KRW,JPY,GBP,CHF,CNY,CAD,AUD,SGD --days 60
python macro_tracker.py country --countries USA,KOR,JPN,DEU,GBR,CHN,IND,FRA

# Option B: RapidAPI #11 subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python macro_tracker.py dashboard --base USD --country USA
```

Pass `--preview` anytime to force free zero-signup preview mode even when keys are configured.

### Billing, Live Playground & MCP Integration Rails

| Rail | Pricing / Access | Link |
| :--- | :--- | :--- |
| **Live Browser Playground** | **`$0`** Zero Signup (Fed Net Liquidity, NY Fed SOFR/EFFR, US Debt `$40.8T`, ECB FX Matrix, World Bank Comparator) | [**Open Live Macro Playground (`macro-liquidity.html`) →**](https://webinstudio-plugins.github.io/webin-studio-products/macro-liquidity.html) |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 82 APIs across all 7 edge gateways**) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **RapidAPI #11 Storefront** | **`$0` Free → Paid Tiers** (Credit Card) | [**US Fed Liquidity, Treasury, FX & Global Macro API →**](https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default/api/us-fed-liquidity-treasury-fx-global-macro-api) |
| **MCPize #7 Managed MCP** | Claude Desktop / Cursor / VS Code (Stripe + Base USDC) | [**US Fed Liquidity & Treasury Macro MCP →**](https://mcpize.com/mcp/us-fed-liquidity-treasury-macro-mcp) |
| **Official MCP Registry (#8)** | `io.github.webinstudio-plugins/macro-liquidity-mcp@1.0.0` | `POST https://webinstudio-macro-liquidity-api.thenthenthen.workers.dev/mcp` |
| **x402 Autonomous Agent Rail** | **`$0.008–$0.02`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-macro-liquidity-api.thenthenthen.workers.dev/.well-known/x402) |
| **Webin Studio Product Portal** | 9 Live Playgrounds, 8 Starter Bots & OpenAPI Specs | [**Open Product Portal →**](https://webinstudio-plugins.github.io/webin-studio-products/) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```

---

## Publisher & Support

- **Publisher:** Webin Studio (`145-65-00656`)
- **Support:** support@webinstudio.co.kr
