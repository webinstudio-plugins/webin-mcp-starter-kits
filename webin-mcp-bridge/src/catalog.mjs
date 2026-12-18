/**
 * Webin Studio Unified MCP Bridge — 13 Gateways / 122 Paid APIs Catalog & Tool Definitions
 * Zero external dependencies (Node.js 20+ stdlib only).
 */

export const BRIDGE_NAME = "webin-mcp";
export const BRIDGE_VERSION = "1.4.0";
export const MCP_PROTOCOL_VERSION = "2025-03-26";
export const USER_AGENT = `webin-mcp/${BRIDGE_VERSION} (+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)`;

export const API_BASE_URL = "https://api.webinstudio.co.kr";
export const TRIAL_PROVISION_URL = `${API_BASE_URL}/v1/trial-key`;
export const KEY_VALIDATE_URL = `${API_BASE_URL}/v1/status/ai-failover`;

export const SUPPORTED_SUITES = ["all", "devsecops", "fintech"];
export const SUITE_TOOLS = {
  devsecops: [
    "webin_pre_deploy_safety_check",
    "webin_security_headers_compat",
    "webin_security_headers_batch",
    "webin_cve_kev_triage",
    "webin_oss_supplychain_audit",
    "webin_cloud_status_radar",
    "webin_web_asm_techstack",
    "webin_domain_bgp_security",
  ],
  fintech: [
    "webin_due_diligence_dossier",
    "webin_sec_13f_qoq_diff",
    "webin_sec_form4_insider_buys",
    "webin_sec_edgar_intel",
    "webin_kyb_ofac_screen",
    "webin_fed_macro_liquidity",
    "webin_fda_biotech_catalysts",
    "webin_govcon_contracts",
  ],
};

export const UPGRADE_LINKS = {
  apiBaseUrl: API_BASE_URL,
  polarAllAccess19:
    "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K",
  rapidApiHub: "https://rapidapi.com/organization/webinstudio-plugins",
  mcpize: "https://mcpize.com/mcp/webin-intelligence-security-suite",
  x402Manifest: `${API_BASE_URL}/.well-known/x402.json`,
  x402Network: "eip155:8453 (Base Mainnet USDC)",
  portal: "https://webinstudio-plugins.github.io/webin-studio-products/",
  support: "support@webinstudio.co.kr",
};

export const GATEWAYS = {
  sec: {
    id: "sec-edgar-api",
    name: "SEC EDGAR Form 4, 13F QoQ Diff & GAAP Financials",
    baseUrl: API_BASE_URL,
    endpointsCount: 8,
  },
  fda: {
    id: "fda-clinical-api",
    name: "US FDA Drug Approvals, Safety & ClinicalTrials.gov v2",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  kyb: {
    id: "kyb-sanctions-api",
    name: "Global Corporate KYB, GLEIF LEI & OFAC SDN Sanctions",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  govcon: {
    id: "govcon-intel-api",
    name: "US Federal Contracts, Defense Awards & GovCon Recompete",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  cve: {
    id: "cve-kev-intel-api",
    name: "Real-Time CVE Triage, CISA KEV, FIRST EPSS & OSV SBOM",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  macro: {
    id: "macro-liquidity-api",
    name: "US Fed Liquidity (TGA/ON RRP/SOFR), Treasury Debt & ECB FX",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  domain: {
    id: "domain-bgp-intel-api",
    name: "Domain Security, Email Auth (SPF/DMARC/BIMI), RDAP & BGP/RPKI",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  oss: {
    id: "oss-supplychain-api",
    name: "Open-Source Supply Chain, OpenSSF Scorecard & Google deps.dev",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  sci: {
    id: "sci-citation-api",
    name: "AI Citation Hallucination Verifier, OpenAlex, PubMed & arXiv",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  asm: {
    id: "web-asm-techstack-api",
    name: "Website Tech Stack, SecurityHeaders Drop-In, CT Subdomains & AI Policy",
    baseUrl: API_BASE_URL,
    endpointsCount: 8,
  },
  georisk: {
    id: "georisk-weather-api",
    name: "Global Supply-Chain Weather, USGS/NASA Hazards, Marine, AQI & Space",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  status: {
    id: "cloud-status-api",
    name: "Cloud, AI & SaaS Outage Radar, LLM Failover & Global IODA Disruptions",
    baseUrl: API_BASE_URL,
    endpointsCount: 6,
  },
  x402: {
    id: "x402-mcp-gateway",
    name: "SaaS Pricing, 450+ AI Model Intel, <2ms Guardrails, Arb & Korea KRX",
    baseUrl: API_BASE_URL,
    endpointsCount: 46,
  },
};

export const TOTAL_GATEWAYS = Object.keys(GATEWAYS).length; // 13
export const TOTAL_PAID_APIS = Object.values(GATEWAYS).reduce(
  (sum, g) => sum + g.endpointsCount,
  0
); // 122

const READ_ONLY_ANNOTATIONS = {
  readOnlyHint: true,
  destructiveHint: false,
  idempotentHint: true,
  openWorldHint: true,
};

function cleanObj(obj) {
  const out = {};
  for (const [k, v] of Object.entries(obj || {})) {
    if (v !== undefined && v !== null && v !== "") {
      out[k] = v;
    }
  }
  return out;
}

/**
 * 2 Multi-Gateway Composite Workflow Tools + 4 Flagship v1.1.0 High-WTP Tools + 13 Vertical Gateway Tools + 1 Local Status Tool (20 total)
 */
export const TOOL_SPECS = [
  {
    name: "webin_due_diligence_dossier",
    gatewayKey: null,
    composite: true,
    compositeType: "due_diligence_dossier",
    gatewayKeys: ["sec", "kyb", "asm", "domain"],
    title: "One-Call Company Due Diligence Dossier (SEC + KYB/OFAC + Web ASM + Domain)",
    description:
      "KILLER COMPOSITE TOOL (1 call saves 4-6 sequential calls & ~80% context tokens): Given a public company ticker/name + domain (e.g. ticker='NVDA', domain='nvidia.com'), fuses #1 SEC EDGAR GAAP financials, #8 KYB/GLEIF LEI & OFAC SDN sanctions screening, #15 Web ASM tech stack & security headers, and #12 Domain/Email (SPF/DMARC/BIMI) & BGP/RPKI trust triage in parallel into a single executive JSON dossier with deterministic risk verdict.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "One-Call Company Due Diligence Dossier (4 Gateways)",
    },
    inputSchema: {
      type: "object",
      properties: {
        ticker: {
          type: "string",
          description: "Public stock ticker or SEC CIK (e.g. NVDA, AAPL, MSFT, TSLA).",
        },
        company_name: {
          type: "string",
          description:
            "Corporate legal name for KYB/OFAC screening (e.g. 'NVIDIA Corporation'). Auto-inferred from ticker if omitted.",
        },
        name: {
          type: "string",
          description: "Alias for company_name.",
        },
        domain: {
          type: "string",
          description: "Corporate public domain (e.g. nvidia.com, apple.com, stripe.com).",
        },
        country: {
          type: "string",
          description: "Optional 2-letter ISO-3166 country code (default US).",
        },
      },
    },
  },
  {
    name: "webin_pre_deploy_safety_check",
    gatewayKey: null,
    composite: true,
    compositeType: "pre_deploy_safety_check",
    gatewayKeys: ["status", "cve", "oss"],
    title: "One-Call Pre-Deploy Safety Gate (Outage Failover + CISA KEV + OpenSSF)",
    description:
      "KILLER COMPOSITE TOOL (1 call saves 3-5 sequential calls & ~80% context tokens): Fuses #17 AI/Cloud Outage & LLM Failover Radar, #10 CISA KEV/EPSS & Google OSV vulnerability audit, and #13 OpenSSF Scorecard & OSS supply-chain posture in parallel into a single deterministic GO / WARN / BLOCK pre-deploy verdict with blockers, warnings, and recommended LLM failover provider.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "One-Call Pre-Deploy Safety Gate (GO / WARN / BLOCK)",
    },
    inputSchema: {
      type: "object",
      properties: {
        vendors: {
          type: "string",
          description:
            "Comma-separated production vendors to check (e.g. 'openai,anthropic,cloudflare,github,stripe,vercel').",
        },
        preferred_llm: {
          type: "string",
          enum: ["anthropic", "openai"],
          description: "Primary LLM provider to validate for failover routing (default openai).",
        },
        packages: {
          type: "array",
          description:
            "Optional packages to audit (e.g. ['npm:lodash@4.17.20', 'pypi:requests'] or [{ecosystem, name, version}]).",
          items: {},
        },
        cves: {
          type: "array",
          description: "Optional CVE IDs to check against CISA KEV + FIRST EPSS (e.g. ['CVE-2021-44228']).",
          items: { type: "string" },
        },
        cve: {
          type: "string",
          description: "Optional single CVE ID shorthand (e.g. CVE-2021-44228).",
        },
        ecosystem: {
          type: "string",
          description: "Optional single-package ecosystem shorthand (npm, pypi, cargo, go, maven, nuget).",
        },
        package_name: {
          type: "string",
          description: "Optional single-package name shorthand (e.g. lodash, express).",
        },
        version: {
          type: "string",
          description: "Optional single-package version shorthand (e.g. 4.17.20).",
        },
        repo: {
          type: "string",
          description: "Optional GitHub/GitLab repository for OpenSSF Scorecard (e.g. github.com/expressjs/express).",
        },
      },
    },
  },
  {
    name: "webin_sec_13f_qoq_diff",
    gatewayKey: "sec",
    title: "SEC 13F-HR CUSIP-Deduped QoQ Institutional Portfolio Diff (D1-Cached)",
    description:
      "Compute CUSIP-deduplicated Form 13F-HR quarter-over-quarter institutional portfolio diffs (newPositions, exitedPositions, increasedPositions, decreasedPositions, sharesDelta, pctChange, valueDeltaUsd) for Berkshire Hathaway (0001067983), 30+ legendary managers, or any 10-digit SEC CIK.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "SEC 13F-HR QoQ Portfolio Diff (D1-Cached)",
    },
    inputSchema: {
      type: "object",
      properties: {
        cik: {
          type: "string",
          description: "10-digit SEC CIK (e.g. 0001067983) or manager slug.",
        },
        manager: {
          type: "string",
          description: "Alias for cik (e.g. berkshire, bridgewater, scion).",
        },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: 200,
        },
      },
    },
    resolveRoute(args = {}) {
      const body = cleanObj({
        cik: args.cik,
        manager: args.manager,
        limit: args.limit,
      });
      if (!body.cik && !body.manager) body.cik = "0001067983";
      return { path: "/v1/sec/13f-qoq-diff", body };
    },
  },
  {
    name: "webin_sec_form4_insider_buys",
    gatewayKey: "sec",
    title: "SEC Form 4 High-Signal C-Suite Open-Market Buys Feed (Code P >= $250k)",
    description:
      "Fetch zero-noise C-suite & Director SEC Form 4 open-market stock purchases strictly filtered to transactionCode=P >= $250,000 USD (eliminating RSU grants, option exercises & 10b5-1 noise), backed by daily-refreshed D1 storage and live SEC EDGAR Form 4 XML parsing.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "SEC Form 4 C-Suite Open-Market Buys (>= $250k)",
    },
    inputSchema: {
      type: "object",
      properties: {
        minUsd: {
          type: "number",
          minimum: 10000,
          description: "Min purchase USD (default 250000).",
        },
        ticker: {
          type: "string",
          description: "Optional US stock ticker filter.",
        },
        days: { type: "integer", minimum: 1, maximum: 730 },
        exclude10b51: { type: "boolean" },
        limit: { type: "integer", minimum: 1, maximum: 100 },
      },
    },
    resolveRoute(args = {}) {
      const body = cleanObj({
        minUsd: args.minUsd,
        ticker: args.ticker,
        days: args.days,
        exclude10b51: args.exclude10b51,
        limit: args.limit,
      });
      if (body.minUsd === undefined) body.minUsd = 250000;
      return { path: "/v1/sec/form4-insider-buys-feed", body };
    },
  },
  {
    name: "webin_security_headers_compat",
    gatewayKey: "asm",
    title: "SecurityHeaders.com Drop-In Replacement Grader & Framework Fixes (A+ to F)",
    description:
      "Drop-in REST replacement for SecurityHeaders.com (sunsetting April 2026). Grades all 6 canonical headers (HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy) plus Server/X-Powered-By/COOP leak checks with copy-paste Nginx, Cloudflare Workers, Vercel & Next.js fixes.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "SecurityHeaders.com Drop-In Grader & Fixes",
    },
    inputSchema: {
      type: "object",
      properties: {
        url: {
          type: "string",
          description: "Public HTTPS URL to grade (e.g. https://stripe.com).",
        },
        domain: {
          type: "string",
          description: "Optional bare domain alias (e.g. stripe.com).",
        },
      },
    },
    resolveRoute(args = {}) {
      const rawUrl = String(args.url || "").trim();
      const rawDomain = String(args.domain || "").trim();
      let target = "https://stripe.com";
      if (rawUrl) {
        target = /^https?:\/\//i.test(rawUrl) ? rawUrl : `https://${rawUrl}`;
      } else if (rawDomain) {
        target = /^https?:\/\//i.test(rawDomain) ? rawDomain : `https://${rawDomain}`;
      }
      return { path: "/v1/security-headers-compat", body: { url: target } };
    },
  },
  {
    name: "webin_security_headers_batch",
    gatewayKey: "asm",
    title: "CI/CD Batch Security Headers Gate (Up to 20 URLs · minGrade Pass/Fail)",
    description:
      "Audit up to 20 public URLs in parallel against all 6 canonical SecurityHeaders.com headers + info-leak checks in one call, returning per-URL A+..F grades and a deterministic ciPassed CI/CD gate.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "CI/CD 20-URL Batch Security Headers Gate",
    },
    inputSchema: {
      type: "object",
      properties: {
        urls: {
          type: "array",
          items: { type: "string" },
          minItems: 1,
          maxItems: 20,
          description: "1-20 public URLs to audit in parallel.",
        },
        minGrade: {
          type: "string",
          enum: ["A+", "A", "B", "C", "D", "E", "F"],
          description: "Min grade for ciPassed=true (default B).",
        },
      },
    },
    resolveRoute(args = {}) {
      let urls = [];
      if (Array.isArray(args.urls)) {
        urls = args.urls.map((u) => String(u || "").trim()).filter(Boolean).slice(0, 20);
      } else if (typeof args.urls === "string") {
        urls = args.urls.split(",").map((u) => u.trim()).filter(Boolean).slice(0, 20);
      }
      if (urls.length === 0) {
        urls = ["https://stripe.com", "https://github.com"];
      }
      const body = { urls };
      const minGrade = String(args.minGrade || "").trim().toUpperCase();
      if (minGrade) body.minGrade = minGrade;
      return { path: "/v1/security-headers-batch", body };
    },
  },
  {
    name: "webin_sec_edgar_intel",
    gatewayKey: "sec",
    title: "SEC EDGAR Form 4 Insiders, 13F Hedge Funds & GAAP Financials",
    description:
      "Query real-time US SEC EDGAR Form 4 insider buying/selling, 13F institutional hedge fund holdings & QoQ diffs (30+ managers like berkshire, bridgewater, citadel, or any CIK), multi-year GAAP XBRL financials, company ticker/CIK resolution, recent 10-K/10-Q/8-K filings, or XBRL screener.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "SEC EDGAR Form 4, 13F & GAAP Financials",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "insider_trades",
            "13f_holdings",
            "13f_qoq_diff",
            "form4_insider_buys_feed",
            "financials",
            "company_resolve",
            "recent_filings",
            "screener",
          ],
          description:
            "Operation mode. Auto-selects '13f_holdings' if manager is provided; otherwise defaults to 'insider_trades'.",
        },
        ticker: {
          type: "string",
          description: "US stock ticker or CIK (e.g. TSLA, NVDA, AAPL).",
        },
        cik: {
          type: "string",
          description: "10-digit SEC CIK (e.g. 0001067983).",
        },
        manager: {
          type: "string",
          description:
            "13F manager slug (berkshire, bridgewater, citadel, pershing, scion, ark, etc.) or 10-digit SEC CIK.",
        },
        query: {
          type: "string",
          description: "Company name or ticker for company_resolve.",
        },
        period: {
          type: "string",
          description:
            "Financial period ('annual' or 'quarterly' for financials, or e.g. 'CY2025' for screener).",
        },
        metric: {
          type: "string",
          description: "XBRL metric name for screener (e.g. Revenues, NetIncomeLoss).",
        },
        forms: {
          type: "string",
          description: "Comma-separated SEC form types (e.g. '10-K,10-Q,8-K,4').",
        },
        minUsd: { type: "number" },
        days: { type: "integer" },
        exclude10b51: { type: "boolean" },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: 50,
          description: "Max records to return.",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.manager ? "13f_holdings" : args.metric ? "screener" : "insider_trades");
      const map = {
        insider_trades: "/v1/sec/insider-trades",
        "13f_holdings": "/v1/sec/13f-holdings",
        "13f_qoq_diff": "/v1/sec/13f-qoq-diff",
        form4_insider_buys_feed: "/v1/sec/form4-insider-buys-feed",
        financials: "/v1/sec/financials",
        company_resolve: "/v1/sec/company-resolve",
        recent_filings: "/v1/sec/recent-filings",
        screener: "/v1/sec/screener",
      };
      const path = map[mode] || map.insider_trades;
      const body = cleanObj({
        ticker: args.ticker,
        cik: args.cik,
        manager: args.manager,
        query: args.query,
        period: args.period,
        metric: args.metric,
        forms: args.forms,
        minUsd: args.minUsd,
        days: args.days,
        exclude10b51: args.exclude10b51,
        limit: args.limit,
      });
      if (mode === "insider_trades" && !body.ticker) body.ticker = "TSLA";
      if (mode === "13f_holdings" && !body.manager) body.manager = "berkshire";
      if (mode === "13f_qoq_diff" && !body.cik && !body.manager) body.cik = "0001067983";
      if (mode === "form4_insider_buys_feed" && body.minUsd === undefined) body.minUsd = 250000;
      if (mode === "financials" && !body.ticker) body.ticker = "NVDA";
      if (mode === "company_resolve" && !body.query) body.query = body.ticker || "AAPL";
      if (mode === "recent_filings" && !body.ticker) body.ticker = "AAPL";
      if (mode === "screener" && !body.metric) body.metric = "Revenues";
      return { path, body };
    },
  },
  {
    name: "webin_fda_biotech_catalysts",
    gatewayKey: "fda",
    title: "US FDA Biotech Catalysts, Drug Labels & ClinicalTrials.gov v2",
    description:
      "Query upcoming Phase 2/3 biotech catalysts & ClinicalTrials.gov v2 readouts, official FDA drug labels & boxed warnings (e.g. Ozempic, Keytruda), FAERS adverse events, FDA drug approvals, and active recalls.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "US FDA Biotech Catalysts & Drug Safety",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "catalyst_calendar",
            "drug_label",
            "clinical_trials",
            "adverse_events",
            "drug_approvals",
            "drug_recalls",
          ],
          description:
            "Operation mode. Auto-selects 'drug_label' if drug is provided without mode; defaults to 'catalyst_calendar'.",
        },
        drug: {
          type: "string",
          description: "US brand or generic drug name (e.g. Ozempic, Keytruda, semaglutide).",
        },
        sponsor: {
          type: "string",
          description: "Biopharma sponsor filter (e.g. Eli Lilly, Vertex, Amgen).",
        },
        condition: {
          type: "string",
          description: "Disease or therapeutic area filter (e.g. oncology, obesity).",
        },
        phase: {
          type: "string",
          description: "Clinical phase filter (e.g. PHASE2, PHASE3, PHASE2,PHASE3).",
        },
        monthsAhead: {
          type: "integer",
          minimum: 1,
          maximum: 36,
          description: "Catalyst lookahead window in months (default 6).",
        },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: 50,
          description: "Max results to return.",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode = args.mode || (args.drug ? "drug_label" : "catalyst_calendar");
      const map = {
        catalyst_calendar: "/v1/fda/catalyst-calendar",
        drug_label: "/v1/fda/drug-label",
        clinical_trials: "/v1/fda/clinical-trials",
        adverse_events: "/v1/fda/adverse-events",
        drug_approvals: "/v1/fda/drug-approvals",
        drug_recalls: "/v1/fda/drug-recalls",
      };
      const path = map[mode] || map.catalyst_calendar;
      const body = cleanObj({
        drug: args.drug,
        sponsor: args.sponsor,
        condition: args.condition,
        phase: args.phase,
        monthsAhead: args.monthsAhead,
        limit: args.limit,
      });
      if (mode === "drug_label" && !body.drug) body.drug = "Ozempic";
      if (mode === "catalyst_calendar" && !body.monthsAhead) body.monthsAhead = 6;
      return { path, body };
    },
  },
  {
    name: "webin_kyb_ofac_screen",
    gatewayKey: "kyb",
    title: "Global Corporate KYB, GLEIF LEI Ownership & OFAC SDN Sanctions",
    description:
      "Screen companies, individuals, and crypto wallets against 20,000+ US Treasury OFAC SDN & Consolidated sanctions entries, verify GLEIF ISO 17442 LEI corporate identities & parent ownership trees, and generate SHA-256 compliance audit receipts.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "Global Corporate KYB & OFAC Sanctions Screener",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "screen_entity",
            "sanctions_screen",
            "wallet_sanctions",
            "lei_lookup",
            "ownership_tree",
          ],
          description:
            "Operation mode. Auto-selects 'wallet_sanctions' if address is provided without name; defaults to 'screen_entity'.",
        },
        name: {
          type: "string",
          description: "Corporate legal name or individual name (e.g. Apple Inc, Lazarus Group).",
        },
        address: {
          type: "string",
          description: "Crypto wallet address (EVM 0x..., BTC, TRX, SOL, etc.) for OFAC SDN check.",
        },
        lei: {
          type: "string",
          description: "20-character ISO 17442 LEI identifier.",
        },
        country: {
          type: "string",
          description: "2-letter ISO-3166 country code (e.g. US, GB, DE).",
        },
        domain: {
          type: "string",
          description: "Corporate domain for live DNS/SPF/DMARC verification (e.g. apple.com).",
        },
        query: {
          type: "string",
          description: "Search query for lei_lookup.",
        },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: 50,
          description: "Max matches to return.",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.address && !args.name
          ? "wallet_sanctions"
          : args.lei && !args.name
            ? "ownership_tree"
            : "screen_entity");
      const map = {
        screen_entity: "/v1/kyb/screen-entity",
        sanctions_screen: "/v1/kyb/sanctions-screen",
        wallet_sanctions: "/v1/kyb/wallet-sanctions",
        lei_lookup: "/v1/kyb/lei-lookup",
        ownership_tree: "/v1/kyb/ownership-tree",
      };
      const path = map[mode] || map.screen_entity;
      const body = cleanObj({
        name: args.name,
        address: args.address,
        wallet: args.address,
        lei: args.lei,
        country: args.country,
        domain: args.domain,
        query: args.query || args.name,
        limit: args.limit,
      });
      if (mode === "screen_entity" && !body.name) body.name = "Apple Inc";
      if (mode === "sanctions_screen" && !body.name) body.name = "Lazarus Group";
      return { path, body };
    },
  },
  {
    name: "webin_govcon_contracts",
    gatewayKey: "govcon",
    title: "US Federal Contracts, Defense Awards & GovCon Recompete Radar",
    description:
      "Search US federal contract awards (USAspending.gov), expiring recompete opportunities by NAICS code or agency, defense contractor profiles (e.g. Palantir, Anduril, Lockheed Martin), federal agency spending budgets, and Federal Register AI/defense regulations.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "US Federal Contracts & GovCon Recompete Radar",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "expiring_contracts",
            "contractor_profile",
            "awards_search",
            "agency_spending",
            "federal_regulations",
            "top_contractors",
          ],
          description:
            "Operation mode. Auto-selects 'contractor_profile' if name is provided; defaults to 'expiring_contracts'.",
        },
        naics: {
          type: "string",
          description: "NAICS industry code (e.g. 541511, 541512, 541330).",
        },
        name: {
          type: "string",
          description: "Federal contractor name (e.g. Palantir, SpaceX, Lockheed Martin).",
        },
        query: {
          type: "string",
          description: "Search query for awards, agency spending, or Federal Register regulations.",
        },
        agency: {
          type: "string",
          description: "Awarding federal agency filter (e.g. Defense, NASA, DHS).",
        },
        daysBack: {
          type: "integer",
          minimum: 30,
          maximum: 1825,
          description: "Lookback window in days (default 365).",
        },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: 25,
          description: "Max results to return.",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.name ? "contractor_profile" : args.query && !args.naics ? "awards_search" : "expiring_contracts");
      const map = {
        expiring_contracts: "/v1/govcon/expiring-contracts",
        contractor_profile: "/v1/govcon/contractor-profile",
        awards_search: "/v1/govcon/awards-search",
        agency_spending: "/v1/govcon/agency-spending",
        federal_regulations: "/v1/govcon/federal-regulations",
        top_contractors: "/v1/govcon/top-contractors",
      };
      const path = map[mode] || map.expiring_contracts;
      const body = cleanObj({
        naics: args.naics,
        name: args.name,
        query: args.query,
        agency: args.agency,
        daysBack: args.daysBack,
        limit: args.limit,
      });
      if (mode === "expiring_contracts" && !body.naics && !body.agency) body.naics = "541511";
      if (mode === "contractor_profile" && !body.name) body.name = "Palantir";
      if (mode === "agency_spending" && !body.query) body.query = body.agency || "Defense";
      if (mode === "federal_regulations" && !body.query) body.query = "artificial intelligence";
      return { path, body };
    },
  },
  {
    name: "webin_cve_kev_triage",
    gatewayKey: "cve",
    title: "Real-Time CVE Triage, CISA KEV Active Exploits, FIRST EPSS & Repo SBOM Audit",
    description:
      "Triage any CVE with live CISA KEV active-exploitation flags, FIRST EPSS exploit probability, CVSS severity, and remediation priority tiers (P0_ACTIVE_KEV to P3), audit single npm/PyPI/Go/Cargo/Maven packages, or run batch repo SBOM vulnerability audits (sbom_batch / repo_sbom_audit) against Google OSV.dev.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "CVE / CISA KEV / FIRST EPSS & Repo SBOM Audit",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "cve_triage",
            "package_audit",
            "sbom_batch",
            "repo_sbom_audit",
            "cisa_kev_feed",
            "epss_top",
            "vendor_advisories",
          ],
          description:
            "Operation mode. Auto-selects 'sbom_batch' if packages is provided, 'package_audit' if ecosystem/name are provided without cve; defaults to 'cve_triage'.",
        },
        cve: {
          type: "string",
          description: "Canonical CVE ID (e.g. CVE-2021-44228, CVE-2024-3400).",
        },
        ecosystem: {
          type: "string",
          description: "Package ecosystem (npm, PyPI, Go, Maven, crates.io, NuGet).",
        },
        name: {
          type: "string",
          description: "Package name to audit (e.g. lodash, requests, express).",
        },
        version: {
          type: "string",
          description: "Optional exact package version (e.g. 4.17.20).",
        },
        packages: {
          type: "array",
          items: { type: "string" },
          description:
            "Optional list of package specs for sbom_batch / repo_sbom_audit (e.g. ['npm:lodash@4.17.20', 'PyPI:urllib3@1.26.4']).",
        },
        vendor: {
          type: "string",
          description: "Vendor name for vendor_advisories (e.g. Microsoft, Cisco).",
        },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: 50,
          description: "Max results to return.",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.packages && !args.cve && !args.name
          ? "sbom_batch"
          : args.name && !args.cve
            ? "package_audit"
            : args.vendor && !args.cve
              ? "vendor_advisories"
              : "cve_triage");
      const map = {
        cve_triage: "/v1/vuln/cve-triage",
        package_audit: "/v1/vuln/package-audit",
        sbom_batch: "/v1/vuln/sbom-batch",
        repo_sbom_audit: "/v1/vuln/sbom-batch",
        cisa_kev_feed: "/v1/vuln/cisa-kev-feed",
        epss_top: "/v1/vuln/epss-top",
        vendor_advisories: "/v1/vuln/vendor-advisories",
      };
      const path = map[mode] || map.cve_triage;
      const body = cleanObj({
        cve: args.cve,
        ecosystem: args.ecosystem,
        name: args.name,
        version: args.version,
        packages: args.packages,
        vendor: args.vendor,
        limit: args.limit,
      });
      if (mode === "cve_triage" && !body.cve) body.cve = "CVE-2021-44228";
      if (mode === "package_audit") {
        if (!body.ecosystem) body.ecosystem = "npm";
        if (!body.name) body.name = "lodash";
      }
      if ((mode === "sbom_batch" || mode === "repo_sbom_audit") && !body.packages) {
        body.packages = ["npm:lodash@4.17.20", "PyPI:urllib3@1.26.4"];
      }
      return { path, body };
    },
  },
  {
    name: "webin_fed_macro_liquidity",
    gatewayKey: "macro",
    title: "US Fed Net Liquidity (TGA/ON RRP/SOFR), Treasury Debt & ECB FX Macro",
    description:
      "Retrieve live US Federal Reserve Net Liquidity (SOMA - TGA - ON RRP) and liquidity regime, NY Fed SOFR/EFFR funding stress, US Treasury public debt, ECB FX cross-rates (USD/EUR/KRW/JPY), World Bank country macro indicators, or the unified macro dashboard.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "US Fed Liquidity & Global Macro Terminal",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "macro_dashboard",
            "fed_liquidity",
            "policy_rates",
            "treasury_debt",
            "fx_rates",
            "country_macro",
          ],
          description: "Operation mode (defaults to 'macro_dashboard').",
        },
        days: {
          type: "integer",
          minimum: 2,
          maximum: 180,
          description: "Number of daily observations for fed_liquidity (default 30).",
        },
        base: {
          type: "string",
          description: "Base currency for FX rates (default USD).",
        },
        symbols: {
          type: "string",
          description: "Comma-separated quote currencies (e.g. 'EUR,KRW,JPY,GBP').",
        },
        countries: {
          type: "string",
          description: "Comma-separated ISO-3 country codes for country_macro (e.g. 'USA,KOR,JPN,DEU').",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode = args.mode || "macro_dashboard";
      const map = {
        macro_dashboard: "/v1/macro/macro-dashboard",
        fed_liquidity: "/v1/macro/fed-liquidity",
        policy_rates: "/v1/macro/policy-rates",
        treasury_debt: "/v1/macro/treasury-debt",
        fx_rates: "/v1/macro/fx-rates",
        country_macro: "/v1/macro/country-macro",
      };
      const path = map[mode] || map.macro_dashboard;
      const body = cleanObj({
        days: args.days,
        base: args.base,
        symbols: args.symbols,
        countries: args.countries,
      });
      return { path, body };
    },
  },
  {
    name: "webin_domain_bgp_security",
    gatewayKey: "domain",
    title: "Domain Risk Triage, Email Auth (SPF/DMARC/BIMI), RDAP & BGP/RPKI",
    description:
      "Audit domain trust & phishing risk combining ICANN RDAP WHOIS age/locks, email deliverability & spoofing posture (MX/SPF/DMARC/DKIM/MTA-STS/BIMI), DNSSEC/CAA DNS security, and RIPE BGP origin ASN + RPKI ROA validation for IPs and ASNs.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "Domain Security, Email Auth & BGP/RPKI Intel",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "domain_risk_triage",
            "email_deliverability",
            "domain_whois",
            "ip_bgp_intel",
            "asn_profile",
            "dns_security_audit",
          ],
          description:
            "Operation mode. Auto-selects 'ip_bgp_intel' if ip is given, 'asn_profile' if asn is given; defaults to 'domain_risk_triage'.",
        },
        domain: {
          type: "string",
          description: "Target public domain (e.g. stripe.com, cloudflare.com).",
        },
        ip: {
          type: "string",
          description: "Public IPv4 or IPv6 address (e.g. 1.1.1.1, 8.8.8.8).",
        },
        asn: {
          type: "string",
          description: "Autonomous System Number (e.g. AS13335).",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.ip && !args.domain
          ? "ip_bgp_intel"
          : args.asn && !args.domain
            ? "asn_profile"
            : "domain_risk_triage");
      const map = {
        domain_risk_triage: "/v1/net/domain-risk-triage",
        email_deliverability: "/v1/net/email-deliverability",
        domain_whois: "/v1/net/domain-whois",
        ip_bgp_intel: "/v1/net/ip-bgp-intel",
        asn_profile: "/v1/net/asn-profile",
        dns_security_audit: "/v1/net/dns-security-audit",
      };
      const path = map[mode] || map.domain_risk_triage;
      const body = cleanObj({
        domain: args.domain,
        ip: args.ip,
        asn: args.asn,
      });
      if (
        ["domain_risk_triage", "email_deliverability", "domain_whois", "dns_security_audit"].includes(
          mode
        ) &&
        !body.domain
      ) {
        body.domain = "stripe.com";
      }
      if (mode === "ip_bgp_intel" && !body.ip) body.ip = "1.1.1.1";
      if (mode === "asn_profile" && !body.asn) body.asn = "AS13335";
      return { path, body };
    },
  },
  {
    name: "webin_oss_supplychain_audit",
    gatewayKey: "oss",
    title: "OSS Supply Chain Gatekeeper, OpenSSF Scorecard & Google deps.dev",
    description:
      "Pre-install AI coding agent security gatekeeper combining OpenSSF Scorecard posture, Google deps.dev transitive dependency trees, SPDX license compliance, package health & download velocity across npm, PyPI, Cargo, Go, Maven, and NuGet.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "OSS Supply Chain, OpenSSF & deps.dev Gatekeeper",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "supply_chain_triage",
            "package_health",
            "dependency_tree",
            "openssf_scorecard",
            "license_compliance",
            "download_velocity",
          ],
          description:
            "Operation mode. Auto-selects 'openssf_scorecard' if repo is passed, 'license_compliance' if packages is passed; defaults to 'supply_chain_triage'.",
        },
        ecosystem: {
          type: "string",
          enum: ["npm", "pypi", "cargo", "go", "maven", "nuget"],
          description: "Package ecosystem (default npm).",
        },
        name: {
          type: "string",
          description: "Package name (e.g. express, lodash, requests, serde).",
        },
        version: {
          type: "string",
          description: "Optional exact package version.",
        },
        repo: {
          type: "string",
          description: "GitHub/GitLab repository for OpenSSF Scorecard (e.g. github.com/expressjs/express).",
        },
        packages: {
          type: "string",
          description:
            "Comma-separated package specs for batch SPDX license check (e.g. 'npm:lodash@4.17.21,pypi:requests').",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.repo && !args.name
          ? "openssf_scorecard"
          : args.packages && !args.name
            ? "license_compliance"
            : "supply_chain_triage");
      const map = {
        supply_chain_triage: "/v1/oss/supply-chain-triage",
        package_health: "/v1/oss/package-health",
        dependency_tree: "/v1/oss/dependency-tree",
        openssf_scorecard: "/v1/oss/openssf-scorecard",
        license_compliance: "/v1/oss/license-compliance",
        download_velocity: "/v1/oss/download-velocity",
      };
      const path = map[mode] || map.supply_chain_triage;
      const body = cleanObj({
        ecosystem: args.ecosystem,
        name: args.name,
        version: args.version,
        repo: args.repo,
        packages: args.packages,
      });
      if (mode === "openssf_scorecard") {
        if (!body.repo) body.repo = "github.com/expressjs/express";
      } else if (mode === "license_compliance") {
        if (!body.packages) body.packages = "npm:lodash@4.17.21,pypi:requests,cargo:serde";
      } else {
        if (!body.ecosystem) body.ecosystem = "npm";
        if (!body.name) body.name = "express";
      }
      return { path, body };
    },
  },
  {
    name: "webin_ai_citation_verifier",
    gatewayKey: "sci",
    title: "AI Citation Hallucination Verifier, OpenAlex 250M+, PubMed & arXiv",
    description:
      "Verify academic citations and detect LLM-hallucinated or retracted papers against CrossRef + OpenAlex 250M+ works (VERIFIED_EXACT / RETRACTED_PAPER_WARNING / LIKELY_HALLUCINATED_FAKE), or search OpenAlex papers, author profiles, NCBI PubMed clinical articles, arXiv preprints, and research frontiers.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "AI Citation Verifier, OpenAlex, PubMed & arXiv",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "verify_citation",
            "paper_search",
            "author_profile",
            "pubmed_clinical",
            "arxiv_radar",
            "topic_frontier",
          ],
          description:
            "Operation mode. Auto-selects 'arxiv_radar' if category is passed; defaults to 'verify_citation'.",
        },
        doi: {
          type: "string",
          description: "Canonical DOI to verify (e.g. 10.1038/nature14539).",
        },
        title: {
          type: "string",
          description: "Paper title to cross-check for hallucination detection.",
        },
        author: {
          type: "string",
          description: "Author name for verification or author_profile lookup.",
        },
        year: {
          type: "integer",
          description: "Expected publication year (e.g. 2015).",
        },
        query: {
          type: "string",
          description: "Search query for paper_search, pubmed_clinical, or topic_frontier.",
        },
        category: {
          type: "string",
          description: "arXiv category for arxiv_radar (e.g. cs.AI, cs.LG, q-fin.TR).",
        },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: 25,
          description: "Max records to return.",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.category && !args.doi && !args.title
          ? "arxiv_radar"
          : args.query && !args.doi && !args.title
            ? "paper_search"
            : "verify_citation");
      const map = {
        verify_citation: "/v1/sci/verify-citation",
        paper_search: "/v1/sci/paper-search",
        author_profile: "/v1/sci/author-profile",
        pubmed_clinical: "/v1/sci/pubmed-clinical",
        arxiv_radar: "/v1/sci/arxiv-radar",
        topic_frontier: "/v1/sci/topic-frontier",
      };
      const path = map[mode] || map.verify_citation;
      const body = cleanObj({
        doi: args.doi,
        title: args.title,
        author: args.author,
        year: args.year,
        query: args.query,
        category: args.category,
        limit: args.limit,
      });
      if (mode === "verify_citation" && !body.doi && !body.title) {
        body.doi = "10.1038/nature14539";
      }
      if (mode === "arxiv_radar" && !body.category) body.category = "cs.AI";
      if (mode === "pubmed_clinical" && !body.query) body.query = "semaglutide";
      if (mode === "paper_search" && !body.query) body.query = "attention is all you need";
      if (mode === "topic_frontier" && !body.query) body.query = "large language model";
      if (mode === "author_profile" && !body.query && !body.author) body.query = "Yoshua Bengio";
      return { path, body };
    },
  },
  {
    name: "webin_web_asm_techstack",
    gatewayKey: "asm",
    title: "Website Tech Stack (101+ BuiltWith Alt), HTTP Security Headers & ASM",
    description:
      "Run full external Attack Surface Management (ASM) dossiers or targeted scans: fingerprint 101+ website technologies/frameworks/CDNs/SaaS signals, grade HTTP security headers (HSTS/CSP/CORS), discover TLS Certificate Transparency subdomains, audit AI crawler policies (robots.txt/llms.txt/security.txt), and trace HTTP redirect chains.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "Website Tech Stack & Security ASM Scanner",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "site_dossier",
            "tech_stack",
            "security_headers",
            "security_headers_compat",
            "security_headers_batch",
            "ct_subdomains",
            "ai_crawler_policy",
            "redirect_chain",
          ],
          description:
            "Operation mode. Defaults to 'site_dossier' (unified parallel ASM synthesis), or 'redirect_chain' if url is provided.",
        },
        domain: {
          type: "string",
          description: "Public FQDN domain to scan (e.g. stripe.com, cloudflare.com, github.com).",
        },
        url: {
          type: "string",
          description: "Full public HTTP/HTTPS URL for redirect_chain or security_headers_compat (e.g. https://stripe.com).",
        },
        urls: {
          type: "array",
          items: { type: "string" },
          description: "1-20 public URLs for security_headers_batch.",
        },
        minGrade: {
          type: "string",
          description: "Minimum required grade for security_headers_batch (default B).",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.urls
          ? "security_headers_batch"
          : args.url && !args.domain
            ? "redirect_chain"
            : "site_dossier");
      const map = {
        site_dossier: "/v1/asm/site-dossier",
        tech_stack: "/v1/asm/tech-stack",
        security_headers: "/v1/asm/security-headers",
        security_headers_compat: "/v1/security-headers-compat",
        security_headers_batch: "/v1/security-headers-batch",
        ct_subdomains: "/v1/asm/ct-subdomains",
        ai_crawler_policy: "/v1/asm/ai-crawler-policy",
        redirect_chain: "/v1/asm/redirect-chain",
      };
      const path = map[mode] || map.site_dossier;
      if (mode === "security_headers_batch") {
        let urls = [];
        if (Array.isArray(args.urls)) {
          urls = args.urls.map((u) => String(u || "").trim()).filter(Boolean).slice(0, 20);
        } else if (typeof args.urls === "string") {
          urls = args.urls.split(",").map((u) => u.trim()).filter(Boolean).slice(0, 20);
        }
        if (urls.length === 0) urls = ["https://stripe.com", "https://github.com"];
        const body = { urls };
        const minGrade = String(args.minGrade || "").trim().toUpperCase();
        if (minGrade) body.minGrade = minGrade;
        return { path, body };
      }
      const body = cleanObj({
        domain: args.domain,
        url: args.url,
      });
      if (mode === "redirect_chain") {
        if (!body.url) body.url = body.domain ? `http://${body.domain}` : "http://stripe.com";
      } else if (mode === "security_headers_compat") {
        if (!body.url) body.url = body.domain ? `https://${body.domain}` : "https://stripe.com";
        delete body.domain;
      } else if (!body.domain) {
        body.domain = "stripe.com";
      }
      return { path, body };
    },
  },
  {
    name: "webin_georisk_supplychain",
    gatewayKey: "georisk",
    title: "Global Supply-Chain Weather, Natural Hazards, Marine, AQI & Space Risk",
    description:
      "Synthesize 6-source real-time supply-chain disruption risk for any port, city, or coordinates combining Open-Meteo operational weather (drone/aviation/road/crane suitability), CAMS US/EU Air Quality & WHO advisories, ECMWF WAM marine sea-state & Douglas Scale, USGS real-time earthquakes, NASA EONET hazards, and NOAA SWPC Kp geomagnetic storms.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "Global Supply-Chain GeoRisk & Weather Telemetry",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "supply_chain_risk",
            "weather_ops",
            "air_quality",
            "marine_sea_state",
            "earthquakes",
            "space_weather",
          ],
          description: "Operation mode (defaults to 'supply_chain_risk').",
        },
        city: {
          type: "string",
          description: "Target supply-chain hub, port, or city name (e.g. Busan, Tokyo, Rotterdam).",
        },
        lat: {
          type: "number",
          description: "WGS-84 latitude (-90 to 90), used if city is omitted.",
        },
        lon: {
          type: "number",
          description: "WGS-84 longitude (-180 to 180), used if city is omitted.",
        },
        radius_km: {
          type: "number",
          description: "Hazard radius in km for supply_chain_risk (50-2500, default 500).",
        },
        days: {
          type: "integer",
          minimum: 1,
          maximum: 30,
          description: "Seismic lookback window in days (1-30, default 7).",
        },
        min_magnitude: {
          type: "number",
          description: "Minimum earthquake magnitude for earthquakes mode (e.g. 4.5).",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode = args.mode || "supply_chain_risk";
      const map = {
        supply_chain_risk: "/v1/geo/supply-chain-risk",
        weather_ops: "/v1/geo/weather-ops",
        air_quality: "/v1/geo/air-quality",
        marine_sea_state: "/v1/geo/marine-sea-state",
        earthquakes: "/v1/geo/earthquakes",
        space_weather: "/v1/geo/space-weather",
      };
      const path = map[mode] || map.supply_chain_risk;
      const body = cleanObj({
        city: args.city,
        lat: args.lat,
        lon: args.lon,
        radius_km: args.radius_km,
        days: args.days,
        min_magnitude: args.min_magnitude,
      });
      if (
        ["supply_chain_risk", "weather_ops", "air_quality", "marine_sea_state"].includes(mode) &&
        !body.city &&
        body.lat === undefined
      ) {
        body.city = "Busan";
      }
      return { path, body };
    },
  },
  {
    name: "webin_cloud_status_radar",
    gatewayKey: "status",
    title: "Cloud, AI & SaaS Outage Radar, LLM Failover Health & IODA Disruptions",
    description:
      "Monitor real-time operational health across 28 tier-1 Cloud, AI, DevOps, Payment & Database vendors (OpenAI, Anthropic, Cloudflare, GitHub, Stripe, Vercel, Supabase, HashiCorp, etc.), run automated 6-LLM failover routing (OpenAI/Anthropic/GCP/AWS/Groq/Cohere), compute 1-10 vendor stack blast-radius scores (0-100 + Slack/PagerDuty summaries), stream cross-vendor incidents & Georgia Tech IODA API v2 global internet outages, and execute SSRF-hardened synthetic HTTPS endpoint probes.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "Cloud & AI Outage Radar, LLM Failover & IODA Telemetry",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "ai_failover",
            "vendor_status",
            "stack_health",
            "incidents_feed",
            "internet_outages",
            "endpoint_probe",
          ],
          description:
            "Operation mode. Auto-selects 'endpoint_probe' if url passed, 'stack_health' if vendors passed, 'vendor_status' if vendor passed, 'incidents_feed' if category passed, 'internet_outages' if hours/entity_type passed; defaults to 'ai_failover'.",
        },
        vendor: {
          type: "string",
          description:
            "Tier-1 vendor slug for vendor_status (e.g. openai, anthropic, cloudflare, github, stripe, vercel, supabase).",
        },
        preferred_llm: {
          type: "string",
          enum: ["anthropic", "openai"],
          description: "Tie-breaker LLM provider for ai_failover when both are healthy (default anthropic).",
        },
        vendors: {
          type: "string",
          description:
            "Comma-separated list of 1-10 vendor slugs for stack_health (e.g. 'openai,anthropic,stripe,github,cloudflare,vercel').",
        },
        category: {
          type: "string",
          enum: ["all", "ai", "cloud", "devtools", "payments", "databases"],
          description: "Vendor category filter for incidents_feed (default all).",
        },
        hours: {
          type: "integer",
          minimum: 1,
          maximum: 168,
          description: "Lookback window in hours for internet_outages (1-168, default 24).",
        },
        entity_type: {
          type: "string",
          enum: ["all", "country", "asn", "region"],
          description: "Entity filter for Georgia Tech IODA internet_outages (default all).",
        },
        url: {
          type: "string",
          description: "Public HTTP/HTTPS URL for SSRF-hardened endpoint_probe (e.g. https://stripe.com).",
        },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: 50,
          description: "Max active incidents or IODA outage alerts to return.",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.url
          ? "endpoint_probe"
          : args.vendors
            ? "stack_health"
            : args.vendor
              ? "vendor_status"
              : args.category
                ? "incidents_feed"
                : args.hours !== undefined || args.entity_type
                  ? "internet_outages"
                  : "ai_failover");
      const map = {
        ai_failover: "/v1/status/ai-failover",
        vendor_status: "/v1/status/vendor",
        stack_health: "/v1/status/stack-health",
        incidents_feed: "/v1/status/incidents-feed",
        internet_outages: "/v1/status/internet-outages",
        endpoint_probe: "/v1/status/endpoint-probe",
      };
      const path = map[mode] || map.ai_failover;
      const body = cleanObj({
        vendor: args.vendor,
        preferred_llm: args.preferred_llm,
        vendors: args.vendors,
        category: args.category,
        hours: args.hours,
        entity_type: args.entity_type,
        url: args.url,
        limit: args.limit,
      });
      if (mode === "vendor_status" && !body.vendor) body.vendor = "openai";
      if (mode === "ai_failover" && !body.preferred_llm) body.preferred_llm = "anthropic";
      if (mode === "stack_health" && !body.vendors) {
        body.vendors = "openai,anthropic,stripe,github,cloudflare,vercel";
      }
      if (mode === "incidents_feed" && !body.category) body.category = "all";
      if (mode === "internet_outages" && body.hours === undefined) body.hours = 24;
      if (mode === "endpoint_probe" && !body.url) body.url = "https://stripe.com";
      return { path, body };
    },
  },
  {
    name: "webin_saas_ai_market_intel",
    gatewayKey: "x402",
    title: "SaaS Pricing Drift, 450+ AI Model Intel, <2ms Guardrails & Market Arb",
    description:
      "Access Webin Studio's 46-route core x402 gateway: live 450+ AI model token pricing & MCP security intelligence (ai_mcp_intel), SaaS pricing & changelog drift extraction (saas_pricing), <2ms prompt-injection/Unicode/PII firewall (guardrail_batch), Polymarket x Kalshi live arbitrage (prediction_arb_live), South Korea KRX investor flow (kr_investor_flow), and SSRF-safe structured web extraction (structured_web_extract).",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      title: "SaaS Pricing, AI Model Intel, Guardrails & Market Arb",
    },
    inputSchema: {
      type: "object",
      properties: {
        mode: {
          type: "string",
          enum: [
            "ai_mcp_intel",
            "saas_pricing",
            "guardrail_batch",
            "prediction_arb_live",
            "kr_investor_flow",
            "structured_web_extract",
          ],
          description:
            "Operation mode. Auto-selects 'saas_pricing' if pricingUrl/targets passed, 'guardrail_batch' if text passed, 'structured_web_extract' if url passed; defaults to 'ai_mcp_intel'.",
        },
        providerFilter: {
          type: "array",
          items: { type: "string" },
          description: "Optional AI provider prefixes for ai_mcp_intel (e.g. ['openai', 'anthropic', 'google']).",
        },
        topModelsLimit: {
          type: "integer",
          minimum: 1,
          maximum: 50,
          description: "Max ranked models to return (default 10).",
        },
        vendor: {
          type: "string",
          description: "SaaS vendor display name for saas_pricing (e.g. Linear, GitHub).",
        },
        pricingUrl: {
          type: "string",
          description: "Public HTTPS URL of a SaaS pricing page (e.g. https://linear.app/pricing).",
        },
        changelogUrl: {
          type: "string",
          description: "Optional public HTTPS URL of the SaaS changelog or RSS feed.",
        },
        targets: {
          type: "array",
          description: "Optional array of { vendor, pricingUrl, changelogUrl? } objects for batch saas_pricing.",
          items: { type: "object" },
        },
        text: {
          type: "string",
          description: "Prompt or untrusted text to scan with <2ms guardrail_batch firewall.",
        },
        query: {
          type: "string",
          description: "Ticker/query for kr_investor_flow (e.g. 005930) or prediction_arb_live.",
        },
        url: {
          type: "string",
          description: "Public HTTPS URL for structured_web_extract.",
        },
      },
    },
    resolveRoute(args = {}) {
      const mode =
        args.mode ||
        (args.pricingUrl || (Array.isArray(args.targets) && args.targets.length > 0)
          ? "saas_pricing"
          : args.text
            ? "guardrail_batch"
            : args.url
              ? "structured_web_extract"
              : "ai_mcp_intel");
      const map = {
        ai_mcp_intel: "/v1/ai-mcp-intel",
        saas_pricing: "/v1/saas-pricing",
        guardrail_batch: "/v1/guardrail-batch",
        prediction_arb_live: "/v1/prediction-arb-live",
        kr_investor_flow: "/v1/kr/investor-flow",
        structured_web_extract: "/v1/structured-web-extract",
      };
      const path = map[mode] || map.ai_mcp_intel;
      let body = {};
      if (mode === "saas_pricing") {
        const targets =
          Array.isArray(args.targets) && args.targets.length > 0
            ? args.targets
            : [
                cleanObj({
                  vendor: args.vendor || "Linear",
                  pricingUrl: args.pricingUrl || "https://linear.app/pricing",
                  changelogUrl: args.changelogUrl,
                }),
              ];
        body = { targets };
      } else if (mode === "guardrail_batch") {
        body = cleanObj({ text: args.text || "Hello world" });
      } else if (mode === "kr_investor_flow") {
        body = cleanObj({ query: args.query || "005930" });
      } else if (mode === "structured_web_extract") {
        body = cleanObj({ url: args.url || "https://linear.app/pricing" });
      } else if (mode === "prediction_arb_live") {
        body = cleanObj({ query: args.query });
      } else {
        body = cleanObj({
          providerFilter: args.providerFilter,
          topModelsLimit: args.topModelsLimit || 10,
          includeMcpEcosystem: true,
          includeSecurityAudit: true,
        });
      }
      return { path, body };
    },
  },
  {
    name: "webin_account_status",
    gatewayKey: null,
    localOnly: true,
    title: "Webin Studio Auth Status, Trial Quota & 13-Gateway Catalog",
    description:
      "Inspect your active Webin Studio API key source (WEBIN_API_KEY env vs auto-provisioned ~/.webin-mcp/credentials.json trial key), remaining free trial calls, full 13-gateway / 122-API catalog, and instant Polar.sh $19/mo All-Access Pro upgrade links. Never exposes raw secrets and consumes 0 API calls.",
    annotations: {
      ...READ_ONLY_ANNOTATIONS,
      openWorldHint: false,
      title: "Webin Studio Account & 13-Gateway Status",
    },
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
];

export const TOOL_SPEC_MAP = new Map(TOOL_SPECS.map((t) => [t.name, t]));

export function normalizeSuite(rawSuite) {
  if (rawSuite === undefined || rawSuite === null) return "all";
  const key = String(rawSuite).trim().toLowerCase();
  return SUPPORTED_SUITES.includes(key) ? key : null;
}

export function getMcpToolsList(suite = "all") {
  const norm = normalizeSuite(suite);
  if (!norm) {
    throw new Error(
      `Unsupported suite "${suite}". Supported suites: ${SUPPORTED_SUITES.join(", ")}.`
    );
  }
  const selected =
    norm === "all"
      ? TOOL_SPECS
      : SUITE_TOOLS[norm].map((name) => TOOL_SPEC_MAP.get(name)).filter(Boolean);
  return selected.map((t) => ({
    name: t.name,
    title: t.title,
    description: t.description,
    inputSchema: t.inputSchema,
    annotations: t.annotations,
  }));
}
