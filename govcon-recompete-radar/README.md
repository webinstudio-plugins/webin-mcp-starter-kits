# US Federal Contracts, Defense Awards & GovCon Recompete Radar CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's US Federal Contracts, Defense Awards, Recompete Radar & Federal Register Intelligence API](https://webinstudio-govcon-intel-api.thenthenthen.workers.dev/)**.

Track official **USASpending.gov API v2** defense & federal prime contracts, monitor soonest-expiring GovCon recompete pipelines (`IMMINENT_30D` / `NEAR_TERM_90D` / `PIPELINE_180D`), pull 360-degree prime contractor obligation profiles (`Palantir $1.97B`, `SpaceX`, `Lockheed Martin`, `Booz Allen`), benchmark NAICS prime market share, audit FY cabinet agency budgets (`$14.14T` total federal authority), track live **US Federal Register API v1** rules & open comment deadlines, and automatically alert **Slack or Discord webhooks** on `IMMINENT_30D` expirations or `MEGA_100M` (`$100M+`) defense awards.

> **Try it in your browser (zero signup):** [Live GovCon Recompete & Defense Awards Radar (`govcon-radar.html`) →](https://webinstudio-plugins.github.io/webin-studio-products/govcon-radar.html)

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
python govcon_radar.py contractor Palantir
python govcon_radar.py expiring 541511 --agency "Department of Defense"
python govcon_radar.py awards Palantir --agency DoD
python govcon_radar.py top "Department of Defense" --naics 541511
python govcon_radar.py agencies Defense
python govcon_radar.py regulations "artificial intelligence"
```

Add `--json` to any subcommand for machine-readable JSON output, or `--webhook https://hooks.slack.com/...` (or a Discord webhook URL) to trigger instant alerts whenever an **`IMMINENT_30D`** recompete expiration or **`MEGA_100M`** (`$100M+`) contract is detected:

```bash
# Machine-readable JSON + automatic Slack/Discord alert on IMMINENT_30D or MEGA_100M contracts
python govcon_radar.py expiring 541511 --webhook "$SLACK_WEBHOOK_URL" --json
```

---

## Verified Live Terminal Outputs

### 1. Prime Contractor 360 Profile (`Palantir — $1.97B` Trailing 12M Obligations)

```bash
python govcon_radar.py contractor Palantir
```

```text
=== Federal Prime Contractor 360 Profile: Palantir (2025-12-14 -> 2026-12-14) ===
Total Recent Obligations: $1.97B | Award Count: 107 | Matched Legal Entities: 5
Top Awarding Agencies   : DOD (67.72%), DHS (10.87%), USDA (6.84%)
Primary NAICS Codes     : 541511 (59.21%), 513210 (33.37%), 511210 (5.73%)
+-------------------+--------------------------+--------------------------+-----------+-----------+------------+--------+------------------------------------+
| Award ID          | Entity                   | Sub-Agency               | Obligated | Tier      | End Date   | NAICS  | Description                        |
+-------------------+--------------------------+--------------------------+-----------+-----------+------------+--------+------------------------------------+
| W9128Z26FA001     | PALANTIR USG INC         | Department of the Army   | $742.96M  | MEGA_100M | 2029-05-31 | 541511 | CDAO MSS TASK ORDER OFF OF CONT... |
| 70CTD022FR0000170 | PALANTIR TECHNOLOGIES... | U.S. Immigration and ... | $170.77M  | MEGA_100M | 2027-09-25 | 511210 | INVESTIGATIVE CASE MANAGEMENT (... |
| W519TC26F0012     | PALANTIR USG INC         | Department of the Army   | $145.03M  | MEGA_100M | 2026-12-15 | 541511 | ARMY VANTAGE DATA ANALYTICS PLA... |
+-------------------+--------------------------+--------------------------+-----------+-----------+------------+--------+------------------------------------+
```

### 2. GovCon Recompete Radar (`DoD NAICS 541511` — `30` Expiring Contracts, `$915.6M` Full Pipeline / `$214.24M` Top-3 Preview)

```bash
python govcon_radar.py expiring 541511
```

```text
=== GovCon Recompete Radar: Expiring Federal Prime Contracts (2026-12-14 -> 2027-06-14, 6mo) ===
Agency: Department of Defense | NAICS: 541511 | Scanned Active: 200 | Matching Expiring: 30 | Shown Value: $214.24M
Urgency: IMMINENT_30D=3 | NEAR_TERM_90D=0 | PIPELINE_180D=0 | EXTENDED=0
+---------------+------------------+------------------------+-----------+-----------+------------+------+--------------+--------+--------------------------------+
| Award ID      | Incumbent        | Sub-Agency             | Obligated | Tier      | Expires    | Left | Urgency      | NAICS  | Description                    |
+---------------+------------------+------------------------+-----------+-----------+------------+------+--------------+--------+--------------------------------+
| FA873022F0004 | RAFT LLC         | Department of the A... | $35.27M   | LARGE_10M | 2026-12-14 | 0d   | IMMINENT_30D | 541511 | ENTERPRISE DEVELOPER/DESIGN... |
| FA873022F0001 | OMNI FED LLC     | Department of the A... | $33.94M   | LARGE_10M | 2026-12-14 | 0d   | IMMINENT_30D | 541511 | ENTERPRISE DEVELOPER/DESIGN... |
| W519TC26F0012 | PALANTIR USG INC | Department of the Army | $145.03M  | MEGA_100M | 2026-12-15 | 1d   | IMMINENT_30D | 541511 | ARMY VANTAGE DATA ANALYTICS... |
+---------------+------------------+------------------------+-----------+-----------+------------+------+--------------+--------+--------------------------------+
```

### 3. Live US Federal Register AI Rules & Open Comment Windows (`677` Matches)

```bash
python govcon_radar.py regulations "artificial intelligence"
```

```text
=== US Federal Register Regulatory Intelligence: artificial intelligence ===
Types: RULE,PRORULE,PRESDOCU | Agency: ALL | Total Matches: 677 | Returned: 3 | Open for Comment: 1
+------------+---------------+------------+----------------+--------------------------------+--------------------------------------------------+
| Doc #      | Type          | Published  | Comments       | Agencies                       | Title                                            |
+------------+---------------+------------+----------------+--------------------------------+--------------------------------------------------+
| 2026-25395 | Proposed Rule | 2026-12-14 | OPEN (60d)     | Securities and Exchange Com... | Off-Channel Communications Safe Harbor for In... |
| 2026-25225 | Rule          | 2026-12-11 | NOT_APPLICABLE | Labor Department, Employmen... | Improving Wage Protections for the Temporary ... |
| 2026-25172 | Rule          | 2026-12-11 | NOT_APPLICABLE | Health and Human Services D... | Reducing Federal Burden for Head Start Programs  |
+------------+---------------+------------+----------------+--------------------------------+--------------------------------------------------+
```

---

## Unlock Full Uncapped GovCon Feeds (Auto-Detected via Environment Variables)

Without an API key, `govcon_radar.py` runs in free `--preview` mode calling `/v1/preview/govcon/*` (capped at top 3 records). Export **either** environment variable below to upgrade automatically to uncapped `/v1/govcon/*` endpoints (up to 50 awards/recompetes/contractors/rules per call and all 111 federal agencies):

```bash
# Option A: Polar $19/mo All-Access Pro Key (unlocks ALL 70 Webin Studio APIs across all 5 gateways: GovCon + KYB/OFAC + FDA + SEC EDGAR + x402 Gateway)
export WEBIN_API_KEY="WEBIN_API_..."
python govcon_radar.py expiring 541511 --months 12 --limit 50

# Option B: RapidAPI #9 subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python govcon_radar.py contractor "Lockheed Martin" --limit 25
```

Pass `--preview` anytime to force free zero-signup preview mode even when keys are configured.

### Billing, Live Playground & MCP Integration Rails

| Rail | Pricing / Access | Link |
| :--- | :--- | :--- |
| **Live Browser Playground** | **`$0`** Zero Signup (Recompete Radar, Contractor 360, Top Primes, Agency Budgets, Federal Register) | [**Open Live GovCon Radar (`govcon-radar.html`) →**](https://webinstudio-plugins.github.io/webin-studio-products/govcon-radar.html) |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 70 APIs across all 5 edge gateways**) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **RapidAPI #9 Storefront** | **`$0` Free → Paid Tiers** (Credit Card) | [**US Federal Contracts, Defense Awards & GovCon API →**](https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default/api/us-federal-contracts-defense-awards-govcon-api) |
| **MCPize #5 Managed MCP** | Claude Desktop / Cursor / VS Code (Stripe + Base USDC) | [**US Federal Contracts & GovCon MCP →**](https://mcpize.com/mcp/us-federal-contracts-govcon-mcp) |
| **Official MCP Registry (#6)** | `io.github.webinstudio-plugins/govcon-intel-mcp@1.0.0` | `POST https://webinstudio-govcon-intel-api.thenthenthen.workers.dev/mcp` |
| **x402 Autonomous Agent Rail** | **`$0.01–$0.02`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-govcon-intel-api.thenthenthen.workers.dev/.well-known/x402) |
| **Webin Studio Product Portal** | 7 Live Playgrounds, 6 Starter Bots & OpenAPI Specs | [**Open Product Portal →**](https://webinstudio-plugins.github.io/webin-studio-products/) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```

---

## Publisher & Support

- **Publisher:** Webin Studio (`145-65-00656`)
- **Support:** support@webinstudio.co.kr
