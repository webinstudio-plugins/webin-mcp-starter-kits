# AI Citation Hallucination Verifier, OpenAlex 250M+ Papers, NCBI PubMed & arXiv Research CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's AI Citation Hallucination Verifier, OpenAlex 250M+ Papers, NCBI PubMed & arXiv Research Intelligence API](https://webinstudio-sci-citation-api.thenthenthen.workers.dev/)** — our historic **100th Paid Commercial API Milestone across 10 Edge Gateways**.

Detect **LLM-hallucinated fake citations & retracted papers** across CrossRef + OpenAlex (250M+ scholarly works), search **250M+ academic papers** with citation/year/Open Access filters, disambiguate **researcher ORCID, h-index & i10-index profiles**, query **live NCBI PubMed biomedical & clinical literature**, monitor the **newest arXiv preprints**, and synthesize **unified 3-repository R&D topic frontier briefings** — with built-in **1-command free 25-call cross-gateway trial key minting (`--trial-key`)** and automatic **Slack or Discord webhook alerts** on `LIKELY_HALLUCINATED_FAKE`, `RETRACTED_PAPER_WARNING`, or `PARTIAL_MISMATCH`.

> **Try it in your browser (zero signup + 1-Click Free 25-Call Trial Key):** [Live AI Citation Hallucination Verifier & OpenAlex/PubMed/arXiv Playground (`citation-verifier.html`) →](https://webinstudio-plugins.github.io/webin-studio-products/citation-verifier.html)

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
# 1. Verify an exact DOI (LeCun/Bengio/Hinton 2015 Nature -> VERIFIED_EXACT)
python citation_verifier.py verify 10.1038/nature14539

# 2. Catch a retracted paper (Wakefield 1998 Lancet -> RETRACTED_PAPER_WARNING)
python citation_verifier.py verify "10.1016/S0140-6736(97)11096-0"

# 3. Catch an LLM-hallucinated fake citation (-> LIKELY_HALLUCINATED_FAKE)
python citation_verifier.py verify --title "Quantum Hyperdimensional Blockchain Neurology 2099" --author "FakeAuthor" --year 2025

# 4. Search 250M+ OpenAlex scholarly works
python citation_verifier.py search "attention is all you need"

# 5. Disambiguate researcher h-index, i10-index & ORCID
python citation_verifier.py author "Yoshua Bengio"

# 6. Live NCBI PubMed clinical literature & newest arXiv preprint radar
python citation_verifier.py pubmed semaglutide
python citation_verifier.py arxiv cs.AI

# 7. Unified R&D Topic Frontier Briefing (OpenAlex + arXiv + PubMed in parallel)
python citation_verifier.py frontier "GLP-1 receptor agonist"
```

Need uncapped full payloads right away? Mint a **free 25-call / 24-hour cross-gateway trial key** (works across **all 10 Webin Studio gateways / 100 paid APIs**, no credit card required) in one command:

```bash
# Mint and print your free 25-call cross-gateway WEBIN_TRIAL_... key
python citation_verifier.py --trial-key

# Or auto-mint a free trial key and immediately execute a full uncapped paid query!
python citation_verifier.py verify 10.1038/nature14539 --trial-key --json
```

Add `--json` to any subcommand for machine-readable RAG/agent CI output, or `--webhook https://hooks.slack.com/...` (or a Discord webhook URL) to fire instant alerts whenever **`LIKELY_HALLUCINATED_FAKE`**, **`RETRACTED_PAPER_WARNING`**, or **`PARTIAL_MISMATCH`** is detected:

```bash
# Machine-readable JSON + automatic Slack/Discord alert on fake or retracted citations
python citation_verifier.py verify --title "Fabricated AI Paper 2099" --webhook "$SLACK_WEBHOOK_URL" --json
```

---

## Verified Live Terminal Outputs

### 1. Citation Verification: Exact Match (`VERIFIED_EXACT`) vs Retracted (`RETRACTED_PAPER_WARNING`) vs Fake (`LIKELY_HALLUCINATED_FAKE`)

```bash
python citation_verifier.py verify 10.1038/nature14539
python citation_verifier.py verify "10.1016/S0140-6736(97)11096-0"
```

```text
=== AI Citation Hallucination & Retraction Verifier: 10.1038/nature14539 ===
Verdict        : VERIFIED_EXACT | Confidence: 100/100 | Retracted: NO
Similarity     : Title 100.0% | Token Jaccard 100.0% | Candidates Checked: 2
Canonical Work : Deep learning (2015)
DOI & Venue    : 10.1038/nature14539 | Venue: Nature | Citations: 113,971
Authors        : Yann LeCun, Yoshua Bengio, Geoffrey E. Hinton
Open Access PDF: https://hal.science/hal-04206682v1/file/Lecun2015.pdf

=== AI Citation Hallucination & Retraction Verifier: 10.1016/S0140-6736(97)11096-0 ===
Verdict        : RETRACTED_PAPER_WARNING | Confidence: 100/100 | Retracted: YES (WARNING!)
Canonical Work : RETRACTED: Ileal-lymphoid-nodular hyperplasia, non-specific colitis... (1998)
DOI & Venue    : 10.1016/s0140-6736(97)11096-0 | Venue: The Lancet
Retraction Info: Notice DOI=10.1016/s0140-6736(10)60175-4 | Date=2010-02-06
```

### 2. Researcher Bibliometrics, Live PubMed Clinical & Unified Topic Frontier

```bash
python citation_verifier.py author "Yoshua Bengio"
python citation_verifier.py pubmed semaglutide
python citation_verifier.py frontier "GLP-1 receptor agonist"
```

```text
=== OpenAlex Researcher Disambiguation & Bibliometrics: "Yoshua Bengio" ===
Top Match      : Yoshua Bengio | h-index: 241 | i10-index: 869 | 2yr Mean Cited: 33.78
Totals         : Works 1,382 | Citations 774,060 | ORCID: https://orcid.org/0000-0002-9322-3515
Institutions   : Canadian Institute for Advanced Research, Mila - Quebec Artificial Intelligence Institute

=== Unified R&D Topic Frontier Briefing: "GLP-1 receptor agonist" ===
Signals        : 710,455 total | Maturity: ESTABLISHED_FRONTIER | Domain: BIOMEDICAL_CLINICAL
Repositories   : OpenAlex 689,095 | arXiv 10 | PubMed 21,350 | Active: openalex, arxiv, pubmed
```

---

## Unlock Full Uncapped Research Audits (Instant Free Trial, Polar `$19/mo` All-100, RapidAPI, MCPize)

Without an API key, `citation_verifier.py` runs in free `--preview` mode calling `/v1/preview/sci/*` (top 2–3 records per repository). Upgrade automatically to uncapped `/v1/sci/*` endpoints (up to 25 papers/articles/preprints per call & full verification metadata) using **any** of these 3 rails:

```bash
# Option A: Free 25-Call Cross-Gateway Trial Key (instant, no credit card, works across all 10 gateways / 100 APIs)
python citation_verifier.py --trial-key
export WEBIN_API_KEY="WEBIN_TRIAL_..."
python citation_verifier.py search "attention is all you need" --limit 25

# Option B: Polar $19/mo All-Access Pro Key (unlocks ALL 100 Webin Studio APIs across all 10 gateways)
export WEBIN_API_KEY="WEBIN_API_..."
python citation_verifier.py frontier "GLP-1 receptor agonist" --limit 10

# Option C: RapidAPI subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python citation_verifier.py pubmed semaglutide --limit 25
```

Pass `--preview` anytime to force free zero-signup preview mode even when keys are configured.

### Billing, Live Playground & MCP Integration Rails

| Rail | Pricing / Access | Link |
| :--- | :--- | :--- |
| **Live Browser Playground #12** | **`$0`** Zero Signup + 1-Click 25-Call Free Trial Key (Citation Verifier, OpenAlex Search, Author h-index, PubMed, arXiv, Topic Frontier) | [**Open Live Citation Verifier Playground (`citation-verifier.html`) →**](https://webinstudio-plugins.github.io/webin-studio-products/citation-verifier.html) |
| **Instant Free 25-Call Trial Key** | **`$0`** (No Card · 24h · All **100 APIs across all 10 gateways**) | `POST https://webinstudio-sci-citation-api.thenthenthen.workers.dev/v1/trial-key` |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 100 APIs across all 10 edge gateways**) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **Official MCP Registry (#11)** | `io.github.webinstudio-plugins/sci-citation-intel-mcp@1.0.0` | `POST https://webinstudio-sci-citation-api.thenthenthen.workers.dev/mcp` |
| **RapidAPI Hub (14 Storefronts)** | **`$0` Free → Paid Tiers** (Credit Card) | [**Webin Studio RapidAPI Organization →**](https://rapidapi.com/organization/webinstudio-plugins) |
| **MCPize Managed MCP (10 Servers)** | Claude Desktop / Cursor / VS Code (Stripe + Base USDC) | [**MCPize Marketplace →**](https://mcpize.com/marketplace) |
| **x402 Autonomous Agent Rail** | **`$0.008–$0.02`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-sci-citation-api.thenthenthen.workers.dev/.well-known/x402) |
| **Webin Studio Product Portal** | 12 Live Playgrounds, 11 Starter Bots & 100 Paid APIs | [**Open Product Portal →**](https://webinstudio-plugins.github.io/webin-studio-products/) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```

---

## Publisher & Support

- **Publisher:** Webin Studio (`145-65-00656`)
- **Support:** support@webinstudio.co.kr
