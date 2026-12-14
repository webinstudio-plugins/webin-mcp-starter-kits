# US FDA Drug Approvals, Safety (FAERS), Recalls & Biotech Catalyst Tracker CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's US FDA & ClinicalTrials.gov v2 Biotech Catalyst API](https://webinstudio-fda-clinical-api.thenthenthen.workers.dev/)**.

Track upcoming **ClinicalTrials.gov v2 Phase 2/3 industry trial readouts**, **Drugs@FDA NDA/BLA/ANDA approvals**, **FAERS pharmacovigilance adverse event ratios**, **Class I/II/III ongoing drug recalls**, and **FDA SPL black-box warnings** straight from your terminal or agent pipeline.

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
python fda_tracker.py catalysts --months 6 --phase PHASE3
python fda_tracker.py trials --condition obesity --sponsor "Eli Lilly" --phase PHASE3
python fda_tracker.py approvals ozempic
python fda_tracker.py adverse semaglutide --serious-only
python fda_tracker.py recalls --classification "Class I" --status Ongoing
python fda_tracker.py label Ozempic
```

Add `--json` to any subcommand for machine-readable output (ideal for cron jobs, Discord/Slack alerts, or AI agent tool pipelines).

---

## Verified Live Terminal Output

### 1. Upcoming Phase 3 Biotech Readout Catalyst Calendar (`catalysts`)

```text
=== US Biotech Phase 2/3 Catalyst Calendar (2026-12-14 -> 2027-06-14, 6m) ===
Matching Catalysts: 487 | Returned: 3 | Imminent <=30d: 3 | Near-Term <=90d: 0 | Mid-Term: 0
+------------+---------+--------------+-------------+-----------------+--------+--------------------------+----------------------------+--------+
| Readout    | T-Minus | Urgency      | NCT ID      | Sponsor         | Phase  | Drug / Biologic          | Condition                  | Enroll |
+------------+---------+--------------+-------------+-----------------+--------+--------------------------+----------------------------+--------+
| 2026-12-14 | 0d      | IMMINENT_30D | NCT06430866 | Amgen           | PHASE3 | ABP 234, Pembrolizumab   | Early-stage Non-squamou... | 163    |
| 2026-12-14 | 0d      | IMMINENT_30D | NCT06806137 | GlaxoSmithKline | PHASE3 | Investigational varic... | Chickenpox                 | 600    |
| 2026-12-15 | 1d      | IMMINENT_30D | NCT05678673 | Exelixis        | PHASE3 | XL092, Nivolumab, Sun... | Non-Clear Cell Renal Ce... | 317    |
+------------+---------+--------------+-------------+-----------------+--------+--------------------------+----------------------------+--------+
```

### 2. FAERS Serious Adverse Event Signals (`adverse semaglutide --serious-only`)

```text
=== US FDA FAERS Adverse Event Safety Signal: semaglutide (seriousOnly=True) ===
Total Reports: 86,031 | Serious: 45,165 (52.50%) | Non-Serious: 40,866 | Risk Tier: MODERATE_SERIOUS_RATIO
+---------------------+---------+---------+
| Top MedDRA Reaction | Reports | Share % |
+---------------------+---------+---------+
| NAUSEA              | 5,919   | 13.11%  |
| VOMITING            | 5,231   | 11.58%  |
| OFF LABEL USE       | 4,480   | 9.92%   |
+---------------------+---------+---------+
Patient Outcomes: Unknown: 26,036 (41.98%) | Recovered / Resolved: 14,945 (24.10%) | Not Recovered / Not Resolved: 13,920 (22.44%) | Recovering / Resolving: 5,228 (8.43%)
```

### 3. FDA SPL Label & Black Box Warning Check (`label Ozempic`)

```text
=== US FDA SPL Drug Label: OZEMPIC (ORAL SEMAGLUTIDE) | NDA213051 ===
Manufacturer: Novo Nordisk Pharmaceutical Industries, LP | Effective: 2026-01-30 | Route: ORAL | Boxed Warning: YES [BLACK BOX WARNING]
Pharm Class : GLP-1 Receptor Agonist [EPC]
Boxed Warn  : WARNING: RISK OF THYROID C-CELL TUMORS • In rodents, semaglutide causes dose-dependent and treatment-duration-dependent thyroid C-cell tumors at clinically relevant exposures.
```

---

## Unlock Full Uncapped Datasets (Auto-Detected via Environment Variables)

Without an API key, `fda_tracker.py` runs in free `--preview` mode (top 3 rows / trimmed SPL label). Set **either** environment variable below to switch automatically to full `/v1/fda/*` endpoints (up to 50 rows per query, full submission histories, and complete SPL text):

```bash
# Option A: Polar $19/mo All-Access Pro Key (unlocks ALL 58 Webin Studio APIs: FDA + SEC EDGAR + KRX + Arb + Guardrails)
export WEBIN_API_KEY="WEBIN_API_..."
python fda_tracker.py catalysts --months 12 --phase PHASE2,PHASE3 --limit 50

# Option B: RapidAPI Hub #7 subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python fda_tracker.py approvals "Eli Lilly" --limit 25
```

Pass `--preview` anytime to force free zero-signup preview mode even when keys are configured.

### Billing & MCP Integration Rails

| Rail | Pricing | Link |
| :--- | :--- | :--- |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 58 APIs** across FDA + SEC EDGAR + x402 Gateway) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **RapidAPI Hub #7 (US FDA & ClinicalTrials)** | **`$0` Free → Paid Tiers** (Credit Card) | [**Subscribe on RapidAPI →**](https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default/api/us-fda-drug-approvals-safety-clinicaltrials-api) |
| **MCPize 1-Click MCP Server** | Claude Desktop / Cursor / VS Code (Stripe + Base USDC) | [**Install on MCPize →**](https://mcpize.com/mcp/us-fda-clinical-trials-biotech-mcp) |
| **Official MCP Registry** | `io.github.webinstudio-plugins/fda-clinical-mcp@1.0.0` | `POST https://webinstudio-fda-clinical-api.thenthenthen.workers.dev/mcp` |
| **x402 Autonomous Agent Rail** | **`$0.01–$0.02`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-fda-clinical-api.thenthenthen.workers.dev/.well-known/x402.json) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```
