# Open-Source Supply Chain, OpenSSF Scorecard, Google deps.dev & SPDX License Gatekeeper CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's Open-Source Supply Chain, OpenSSF Scorecard, Google deps.dev License/Dependency Tree & Package Health Intelligence API](https://webinstudio-oss-supplychain-api.thenthenthen.workers.dev/)**.

Audit real-time **Google deps.dev v3 multi-ecosystem package health** (`npm`, `PyPI`, `Cargo`, `Go`, `Maven`, `NuGet`), **resolved transitive dependency trees & BFS blast radius**, **OpenSSF Security Scorecard 18-check posture grades (`A`–`F`)**, **batch SPDX license & copyleft contagion compliance** (up to 15 packages/call), **live npm/PyPI/crates.io download velocity & typosquatting risk**, and **unified AI-coding-agent pre-install gatekeeper triage (`ALLOW` / `ALLOW_WITH_WARNING` / `BLOCK_REVIEW`)** — with built-in **1-command free 25-call cross-gateway trial key minting (`--trial-key`)** and automatic **Slack or Discord webhook alerts** on `BLOCK_REVIEW`, `COPYLEFT_BLOCKED`, `OUTDATED_OR_RISKY`, or `typosquatRiskFlag`.

> **Try it in your browser (zero signup + 1-Click Free 25-Call Trial Key):** [Live Open-Source Supply Chain, OpenSSF Scorecard & deps.dev Playground (`oss-supplychain.html`) →](https://webinstudio-plugins.github.io/webin-studio-products/oss-supplychain.html)

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
python oss_gatekeeper.py health npm lodash
python oss_gatekeeper.py health pypi requests
python oss_gatekeeper.py health cargo serde
python oss_gatekeeper.py tree npm express
python oss_gatekeeper.py scorecard github.com/expressjs/express
python oss_gatekeeper.py license npm:lodash@4.17.21,pypi:requests,cargo:serde
python oss_gatekeeper.py downloads pypi requests
python oss_gatekeeper.py triage npm express
```

Need uncapped full payloads right away? Mint a **free 25-call / 24-hour cross-gateway trial key** (works across **all 9 Webin Studio gateways / 94 paid APIs**, no credit card required) in one command:

```bash
# Mint and print your free 25-call cross-gateway WEBIN_TRIAL_... key
python oss_gatekeeper.py --trial-key

# Or auto-mint a free trial key and immediately execute a full uncapped paid audit!
python oss_gatekeeper.py triage npm express --trial-key --json
```

Add `--json` to any subcommand for machine-readable CI/AppSec/AI-agent JSON output, or `--webhook https://hooks.slack.com/...` (or a Discord webhook URL) to fire instant alerts whenever **`BLOCK_REVIEW`**, **`COPYLEFT_BLOCKED`**, **`OUTDATED_OR_RISKY`**, or **`typosquatRiskFlag`** is detected:

```bash
# Machine-readable JSON + automatic Slack/Discord alert on BLOCK_REVIEW / COPYLEFT_BLOCKED / OUTDATED_OR_RISKY / typosquatRiskFlag
python oss_gatekeeper.py triage npm suspicious-pkg --webhook "$SLACK_WEBHOOK_URL" --json
```

---

## Verified Live Terminal Outputs

### 1. Package Health & Multi-Ecosystem Adoption (`lodash@4.18.1` `876M/mo MIT` · `requests@2.34.2` `1.46B/mo Apache-2.0` · `serde@1.0.230`)

```bash
python oss_gatekeeper.py health npm lodash
python oss_gatekeeper.py health pypi requests
python oss_gatekeeper.py health cargo serde
```

```text
=== Open-Source Package Health Audit: npm:lodash@4.18.1 ===
Verdict        : INSTALL_SAFE | Health Score: 100/100 | Latest: 4.18.1 (UP-TO-DATE)
License & Vulns: MIT (PERMISSIVE) | Advisories: 0 | Deprecated: NO
Adoption & Age : Downloads 876,377,817/mo (876.4M) | Published: 2026-04-01 (256d ago)
Provenance     : Source Repo github.com/lodash/lodash | SLSA/Attestation: NO
Health Signals:
  - CLEAN: Zero known vulnerability advisories for resolved version

=== Open-Source Package Health Audit: pypi:requests@2.34.2 ===
Verdict        : INSTALL_SAFE | Health Score: 100/100 | Latest: 2.34.2 (UP-TO-DATE)
License & Vulns: Apache-2.0 (PERMISSIVE) | Advisories: 0 | Deprecated: NO
Adoption & Age : Downloads 1,458,597,111/mo (1.46B) | Published: 2026-05-14 (213d ago)
Provenance     : Source Repo github.com/psf/requests | SLSA/Attestation: YES
Health Signals:
  - CLEAN: Zero known vulnerability advisories for resolved version
  - PROVENANCE: Verified SLSA/registry publish attestation detected

=== Open-Source Package Health Audit: cargo:serde@1.0.230 ===
Verdict        : INSTALL_SAFE | Health Score: 100/100 | Latest: 1.0.230 (UP-TO-DATE)
License & Vulns: Apache-2.0 OR MIT (PERMISSIVE) | Advisories: 0 | Deprecated: NO
Adoption & Age : Downloads 175,335,484/mo (175.3M) | Published: 2026-12-08 (5d ago)
Provenance     : Source Repo github.com/serde-rs/serde | SLSA/Attestation: NO
```

### 2. Google deps.dev Transitive Dependency Tree & OpenSSF Scorecard (`express@5.3.0` `68 nodes` · `OpenSSF 8.9/10 Grade A`)

```bash
python oss_gatekeeper.py tree npm express
python oss_gatekeeper.py scorecard github.com/expressjs/express
```

```text
=== Google deps.dev Transitive Dependency Tree: npm:express@5.3.0 ===
Blast Radius   : LARGE | Total Nodes: 68 (Direct: 28 | Transitive: 39)
Graph Metrics  : Edges 127 | BFS Max Depth: 6 | Cycles: NO
+---------------------+------------------+-------------+-----------+
| Direct Dependency   | Resolved Version | Requirement | Ecosystem |
+---------------------+------------------+-------------+-----------+
| accepts             | 2.0.0            | ^2.0.0      | npm       |
| body-parser         | 2.4.0            | ^2.3.0      | npm       |
| content-disposition | 2.0.1            | ^2.0.1      | npm       |
| content-type        | 2.1.0            | ^2.0.0      | npm       |
| cookie              | 0.7.2            | ^0.7.1      | npm       |
+---------------------+------------------+-------------+-----------+

=== OpenSSF Security Scorecard Audit: github.com/expressjs/express ===
Overall Score  : 8.9/10 (Grade A) | Scorecard: v5.6.0 | Date: 2026-12-07
Checks Summary : 18 total (16 scored) | Weaknesses (<5): 2 | Strengths (>=8): 13
Commit SHA     : 43fca52d28a422c8be48fd489cbd4f2d6152bab6
+----------------------+-------+----------------------------------------------------------------+
| Check (Lowest First) | Score | Reason                                                         |
+----------------------+-------+----------------------------------------------------------------+
| CII-Best-Practices   | 0/10  | no effort to earn an OpenSSF best practices badge detected     |
| Fuzzing              | 0/10  | project is not fuzzed                                          |
| Pinned-Dependencies  | 6/10  | dependency not pinned by hash detected -- score normalized ... |
| Binary-Artifacts     | 10/10 | no binaries found in the repo                                  |
| CI-Tests             | 10/10 | 30 out of 30 merged PRs checked by a CI test -- score norma... |
+----------------------+-------+----------------------------------------------------------------+
```

### 3. Batch SPDX License Compliance & Live Download Velocity (`AUTO_APPROVED` · `requests 1.46B/mo`)

```bash
python oss_gatekeeper.py license npm:lodash@4.17.21,pypi:requests,cargo:serde
python oss_gatekeeper.py downloads pypi requests
```

```text
=== Batch SPDX License & Copyleft Compliance Scan (3 pkgs) ===
Legal Status   : AUTO_APPROVED | Permissive: 3 | Weak Copyleft: 0 | Strong Copyleft: 0 | Unknown: 0
+---------------+---------+-------------------+----------------+------------+
| Package       | Version | SPDX Licenses     | Classification | Advisories |
+---------------+---------+-------------------+----------------+------------+
| npm:lodash    | 4.17.21 | MIT               | PERMISSIVE     | 2          |
| pypi:requests | 2.34.2  | Apache-2.0        | PERMISSIVE     | 0          |
| cargo:serde   | 1.0.230 | Apache-2.0 OR MIT | PERMISSIVE     | 0          |
+---------------+---------+-------------------+----------------+------------+

=== Live Download Velocity & Typosquatting Guard: pypi:requests ===
Monthly Volume : 1,458,597,111 (1.46B/mo) | Daily Avg: 35,262,823 | Weekly: 351,720,952
Adoption Tier  : ECOSYSTEM_STANDARD | Typosquat Flag: CLEAN | Lookalike Target: -
Data Source    : PyPIStats Official API (pypistats.org)
```

### 4. Unified AI-Agent Pre-Install Supply-Chain Gatekeeper (`express@5.3.0` `68 nodes` · `OpenSSF 8.9/10` · `ALLOW 93/100`)

```bash
python oss_gatekeeper.py triage npm express
```

```text
=== AI-Agent Pre-Install Supply-Chain Gatekeeper: npm:express@5.3.0 ===
Decision       : ALLOW | Trust Score: 93/100 | Latest: 5.3.0
Package Health : INSTALL_SAFE (100/100) | Advisories: 0 | Deprecated: NO
Dependency Tree: 68 nodes (direct=28, transitive=39, depth=6, LARGE)
OpenSSF & SPDX : Scorecard 8.9/10 (Grade A) | SPDX MIT (PERMISSIVE / AUTO_APPROVED)
Adoption Guard : 887.9M/mo (ECOSYSTEM_STANDARD) | Typosquat Flag: CLEAN
+-------------------------+-------+
| Gatekeeper Dimension    | Score |
+-------------------------+-------+
| Security & Health       | 30/30 |
| OpenSSF Scorecard       | 22/25 |
| Adoption & Typosquat    | 20/20 |
| SPDX License Safety     | 15/15 |
| Dependency Blast Radius | 6/10  |
+-------------------------+-------+
Decision Reasons:
  - Strong OpenSSF Scorecard posture (8.9/10, Grade A)
  - Ecosystem-standard adoption velocity
  - Permissive SPDX license (MIT)
```

---

## Unlock Full Uncapped Audits (Instant Free Trial, Polar `$19/mo` All-94, RapidAPI #13, MCPize #9)

Without an API key, `oss_gatekeeper.py` runs in free `--preview` mode calling `/v1/preview/oss/*` (top 5 direct dependencies, 5/18 OpenSSF checks, 3-package SPDX batch cap). Upgrade automatically to uncapped `/v1/oss/*` endpoints (full 15-package SPDX scans, 20-dep trees, all 18 OpenSSF checks) using **any** of these 3 rails:

```bash
# Option A: Free 25-Call Cross-Gateway Trial Key (instant, no credit card, works across all 9 gateways / 94 APIs)
python oss_gatekeeper.py --trial-key
export WEBIN_API_KEY="WEBIN_TRIAL_..."
python oss_gatekeeper.py scorecard github.com/expressjs/express

# Option B: Polar $19/mo All-Access Pro Key (unlocks ALL 94 Webin Studio APIs across all 9 gateways)
export WEBIN_API_KEY="WEBIN_API_..."
python oss_gatekeeper.py triage npm express

# Option C: RapidAPI #13 subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python oss_gatekeeper.py license npm:lodash@4.17.21,pypi:requests,cargo:serde
```

Pass `--preview` anytime to force free zero-signup preview mode even when keys are configured.

### Billing, Live Playground & MCP Integration Rails

| Rail | Pricing / Access | Link |
| :--- | :--- | :--- |
| **Live Browser Playground #11** | **`$0`** Zero Signup + 1-Click 25-Call Free Trial Key (Package Health, deps.dev Tree, OpenSSF Scorecard, SPDX Compliance, Pre-Install Gatekeeper) | [**Open Live OSS Supply Chain Playground (`oss-supplychain.html`) →**](https://webinstudio-plugins.github.io/webin-studio-products/oss-supplychain.html) |
| **Instant Free 25-Call Trial Key** | **`$0`** (No Card · 24h · All **94 APIs across all 9 gateways**) | `POST https://webinstudio-oss-supplychain-api.thenthenthen.workers.dev/v1/trial-key` |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 94 APIs across all 9 edge gateways**) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **RapidAPI #13 Storefront** | **`$0` Free → Paid Tiers** (Credit Card) | [**Open-Source Supply Chain, OpenSSF & deps.dev API →**](https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default/api/open-source-supply-chain-openssf-deps-dev-api) |
| **MCPize #9 Managed MCP** | Claude Desktop / Cursor / VS Code (Stripe + Base USDC) | [**OSS Supply Chain, OpenSSF & deps.dev MCP →**](https://mcpize.com/mcp/oss-supplychain-openssf-deps-mcp) |
| **Official MCP Registry (#10)** | `io.github.webinstudio-plugins/oss-supplychain-mcp@1.0.0` | `POST https://webinstudio-oss-supplychain-api.thenthenthen.workers.dev/mcp` |
| **x402 Autonomous Agent Rail** | **`$0.008–$0.02`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-oss-supplychain-api.thenthenthen.workers.dev/.well-known/x402) |
| **Webin Studio Product Portal** | 11 Live Playgrounds, 10 Starter Bots & OpenAPI Specs | [**Open Product Portal →**](https://webinstudio-plugins.github.io/webin-studio-products/) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```

---

## Publisher & Support

- **Publisher:** Webin Studio (`145-65-00656`)
- **Support:** support@webinstudio.co.kr
