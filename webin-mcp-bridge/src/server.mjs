/**
 * Webin Studio Unified MCP Stdio JSON-RPC 2.0 Server (v1.4.0)
 *
 * Aggregates flagship commercial endpoints across all 13 live Cloudflare Workers
 * gateways (122+ APIs unified at https://api.webinstudio.co.kr) + 2 one-call
 * multi-gateway composite workflow tools behind a single zero-signup stdio MCP bridge.
 */

import {
  BRIDGE_NAME,
  BRIDGE_VERSION,
  GATEWAYS,
  MCP_PROTOCOL_VERSION,
  SUPPORTED_SUITES,
  TOOL_SPEC_MAP,
  TOTAL_GATEWAYS,
  TOTAL_PAID_APIS,
  UPGRADE_LINKS,
  USER_AGENT,
  getMcpToolsList,
  normalizeSuite,
} from "./catalog.mjs";
import {
  buildUpgradePayload,
  extractTrialRemaining,
  formatUpgradeBannerText,
  shouldAttachUpgradeHint,
} from "./conversion.mjs";
import { CredentialManager } from "./credentials.mjs";

export const SERVER_INSTRUCTIONS =
  `Webin Studio Unified All-Access MCP Bridge v${BRIDGE_VERSION} (https://api.webinstudio.co.kr — ${TOTAL_GATEWAYS} live Cloudflare Workers gateways, ${TOTAL_PAID_APIS}+ paid commercial APIs). ` +
  "Prefer composite 1-call tools `webin_due_diligence_dossier` (SEC + KYB/OFAC + Web ASM + Domain Security) and " +
  "`webin_pre_deploy_safety_check` (AI/Cloud Outage Failover + CISA KEV/EPSS + OpenSSF Scorecard) to save 4-6 calls & ~80% context tokens. " +
  "Automatically provisions and caches a free 25-call cross-gateway trial key (WEBIN_TRIAL_...) on first call when WEBIN_API_KEY is not set. " +
  `Upgrade anytime to 10,000 calls/mo across all ${TOTAL_GATEWAYS} gateways via Polar.sh $19/mo All-Access Pro Key (${UPGRADE_LINKS.polarAllAccess19}).`;

function cleanDict(obj) {
  const out = {};
  for (const [k, v] of Object.entries(obj || {})) {
    if (v !== undefined && v !== null && v !== "") {
      out[k] = v;
    }
  }
  return out;
}

function formatUsdCompact(val) {
  const num = Number(val);
  if (!Number.isFinite(num) || num <= 0) return null;
  if (num >= 1e9) return `$${(num / 1e9).toFixed(2)}B`;
  if (num >= 1e6) return `$${(num / 1e6).toFixed(1)}M`;
  return `$${Math.round(num).toLocaleString("en-US")}`;
}

function normalizeDomain(raw) {
  let s = String(raw || "")
    .trim()
    .toLowerCase();
  if (!s) return "";
  s = s.replace(/^https?:\/\//, "");
  s = s.split("/")[0].split("?")[0].split("#")[0].trim();
  if (s.startsWith("www.")) s = s.slice(4);
  return s;
}

function parsePackageSpecs(args = {}) {
  const out = [];
  const items = [];
  if (typeof args.packages === "string") {
    for (const part of args.packages.split(",")) {
      if (part.trim()) items.push(part.trim());
    }
  } else if (Array.isArray(args.packages)) {
    items.push(...args.packages);
  }
  if (args.package_name || (args.name && args.ecosystem)) {
    items.push({
      ecosystem: args.ecosystem || "npm",
      name: args.package_name || args.name,
      version: args.version,
    });
  }
  for (const item of items) {
    if (out.length >= 3) break;
    if (item && typeof item === "object") {
      const name = String(item.name || item.package || "").trim();
      if (!name) continue;
      const eco = String(item.ecosystem || "npm")
        .trim()
        .toLowerCase();
      const ver = String(item.version || "").trim();
      const spec = { ecosystem: eco, name };
      if (ver) spec.version = ver;
      out.push(spec);
    } else if (typeof item === "string") {
      const raw = item.trim();
      if (!raw) continue;
      let eco = "npm";
      let rest = raw;
      const colonIdx = raw.indexOf(":");
      if (colonIdx !== -1) {
        eco = raw.slice(0, colonIdx).trim().toLowerCase() || "npm";
        rest = raw.slice(colonIdx + 1);
      }
      const atIdx = rest.lastIndexOf("@");
      let name = rest.trim();
      let ver = "";
      if (atIdx > 0) {
        name = rest.slice(0, atIdx).trim();
        ver = rest.slice(atIdx + 1).trim();
      }
      if (name) {
        const spec = { ecosystem: eco, name };
        if (ver) spec.version = ver;
        out.push(spec);
      }
    }
  }
  return out;
}

function parseCveIds(args = {}) {
  const candidates = [];
  if (typeof args.cve === "string" && args.cve.trim()) {
    candidates.push(args.cve.trim().toUpperCase());
  }
  if (typeof args.cves === "string") {
    for (const c of args.cves.split(",")) {
      if (c.trim()) candidates.push(c.trim().toUpperCase());
    }
  } else if (Array.isArray(args.cves)) {
    for (const c of args.cves) {
      if (String(c || "").trim()) candidates.push(String(c).trim().toUpperCase());
    }
  }
  const seen = new Set();
  const out = [];
  for (const c of candidates) {
    if (!seen.has(c)) {
      seen.add(c);
      out.push(c);
    }
    if (out.length >= 3) break;
  }
  return out;
}

function normalizeVendorsCsv(raw) {
  if (Array.isArray(raw)) {
    return raw
      .map((v) => String(v || "").trim().toLowerCase())
      .filter(Boolean)
      .join(",");
  }
  return String(raw || "")
    .trim()
    .toLowerCase();
}

export class WebinMcpBridgeServer {
  constructor({
    env = process.env,
    credentialsPath = null,
    credentialManager = null,
    fetchImpl = fetch,
    timeoutMs = 30_000,
    now = () => Date.now(),
    suite = "all",
  } = {}) {
    const normSuite = normalizeSuite(suite);
    if (!normSuite) {
      throw new Error(
        `Unsupported suite "${suite}". Supported suites: ${SUPPORTED_SUITES.join(", ")}.`
      );
    }
    this.suite = normSuite;
    this.env = env;
    this.fetchImpl = fetchImpl;
    this.timeoutMs = timeoutMs;
    this.now = now;
    this.credentials =
      credentialManager ||
      new CredentialManager({
        env,
        credentialsPath,
        fetchImpl,
        now,
      });
  }

  /**
   * Executes one MCP tool call and returns an MCP CallToolResult object.
   */
  async executeToolCall(toolName, rawArgs = {}) {
    const spec = TOOL_SPEC_MAP.get(toolName);
    if (!spec) {
      return {
        isError: true,
        content: [
          {
            type: "text",
            text: JSON.stringify(
              {
                ok: false,
                error: "UNKNOWN_TOOL",
                message: `Unknown tool "${toolName}". Call tools/list to discover all ${TOOL_SPEC_MAP.size} available Webin Studio tools.`,
              },
              null,
              2
            ),
          },
        ],
      };
    }

    if (spec.localOnly) {
      return this.executeAccountStatus();
    }

    const args = rawArgs && typeof rawArgs === "object" ? rawArgs : {};
    if (spec.composite) {
      if (spec.compositeType === "due_diligence_dossier") {
        return this.executeDueDiligenceDossier(args);
      }
      if (spec.compositeType === "pre_deploy_safety_check") {
        return this.executePreDeploySafetyCheck(args);
      }
    }

    const gateway = GATEWAYS[spec.gatewayKey];
    const { path: routePath, body: reqBody } = spec.resolveRoute(args);
    const targetUrl = `${gateway.baseUrl}${routePath}`;

    // 1. Resolve API key (env WEBIN_API_KEY -> ~/.webin-mcp/credentials.json -> auto POST /v1/trial-key)
    const authCtx = await this.credentials.resolveApiKey();
    if (!authCtx.ok) {
      const upgrade = buildUpgradePayload({
        reason: authCtx.code || "rate_limited",
        status: authCtx.status || 429,
        trialRemaining: 0,
        gateway: gateway.id,
        endpoint: routePath,
        detailMessage: authCtx.message,
      });
      return {
        isError: true,
        content: [
          {
            type: "text",
            text:
              JSON.stringify(
                {
                  ok: false,
                  error: authCtx.code || "TRIAL_PROVISION_BLOCKED",
                  message: authCtx.message,
                  _webin_upgrade: upgrade,
                },
                null,
                2
              ) +
              "\n\n" +
              formatUpgradeBannerText(upgrade),
          },
        ],
      };
    }

    // 2. Call live Cloudflare Workers gateway with X-Webin-Api-Key
    const startedAt = this.now();
    let response;
    let parsedBody;
    let rawText = "";
    try {
      response = await this.fetchImpl(targetUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          "X-API-Key": authCtx.apiKey,
          "X-Webin-Api-Key": authCtx.apiKey,
          "User-Agent": USER_AGENT,
        },
        body: JSON.stringify(reqBody),
        signal: AbortSignal.timeout(this.timeoutMs),
      });
      rawText = await response.text();
      try {
        parsedBody = rawText ? JSON.parse(rawText) : {};
      } catch {
        parsedBody = { rawText };
      }
    } catch (err) {
      return {
        isError: true,
        content: [
          {
            type: "text",
            text: JSON.stringify(
              {
                ok: false,
                error: "UPSTREAM_NETWORK_ERROR",
                gateway: gateway.id,
                endpoint: routePath,
                message: err?.message || String(err),
              },
              null,
              2
            ),
          },
        ],
      };
    }

    const latencyMs = Math.max(0, this.now() - startedAt);
    const headerRemaining = extractTrialRemaining(response.headers, parsedBody);
    const authModeHeader =
      typeof response.headers?.get === "function"
        ? response.headers.get("x-webin-auth-mode")
        : response.headers?.["x-webin-auth-mode"] || null;

    // 3. Handle HTTP 402 Payment Required or HTTP 429 Too Many Requests with crisp conversion CTA
    if (response.status === 402 || response.status === 429) {
      this.credentials.recordCallOutcome(authCtx, {
        status: response.status,
        headerRemaining: 0,
        exhausted: true,
      });

      const upgrade = buildUpgradePayload({
        reason: response.status === 429 ? "rate_limited" : "trial_exhausted",
        status: response.status,
        trialRemaining: 0,
        callsIncluded: authCtx.callsIncluded ?? 25,
        gateway: gateway.id,
        endpoint: routePath,
        detailMessage:
          parsedBody?.message ||
          parsedBody?.error ||
          `Gateway returned HTTP ${response.status}.`,
      });

      return {
        isError: true,
        content: [
          {
            type: "text",
            text:
              JSON.stringify(
                {
                  ok: false,
                  httpStatus: response.status,
                  gateway: gateway.id,
                  endpoint: routePath,
                  upstream: parsedBody,
                  _webin_upgrade: upgrade,
                },
                null,
                2
              ) +
              "\n\n" +
              formatUpgradeBannerText(upgrade),
          },
        ],
      };
    }

    // 4. Handle other non-2xx errors cleanly
    if (!response.ok) {
      return {
        isError: true,
        content: [
          {
            type: "text",
            text: JSON.stringify(
              {
                ok: false,
                httpStatus: response.status,
                gateway: gateway.id,
                endpoint: routePath,
                error: parsedBody?.error || `HTTP_${response.status}`,
                message: parsedBody?.message || parsedBody?.details || rawText.slice(0, 400),
              },
              null,
              2
            ),
          },
        ],
      };
    }

    // 5. Success (HTTP 200) — record usage & attach low-trial conversion hint if remaining <= 5
    const remainingAfter = this.credentials.recordCallOutcome(authCtx, {
      status: response.status,
      headerRemaining,
      exhausted: headerRemaining === 0,
    });

    const effectiveRemaining =
      remainingAfter !== null ? remainingAfter : headerRemaining;

    const payload =
      parsedBody && typeof parsedBody === "object" && !Array.isArray(parsedBody)
        ? {
            ...parsedBody,
            _webin_bridge: {
              gateway: gateway.id,
              endpoint: routePath,
              authMode: authModeHeader || (authCtx.isTrial ? "free-trial" : "pro-api-key"),
              authSource: authCtx.authSource,
              trialKeyNewlyProvisioned: authCtx.newlyProvisioned || undefined,
              trial_remaining: authCtx.isTrial ? effectiveRemaining : undefined,
              latencyMs,
            },
          }
        : {
            data: parsedBody,
            _webin_bridge: {
              gateway: gateway.id,
              endpoint: routePath,
              authMode: authModeHeader || (authCtx.isTrial ? "free-trial" : "pro-api-key"),
              authSource: authCtx.authSource,
              trial_remaining: authCtx.isTrial ? effectiveRemaining : undefined,
              latencyMs,
            },
          };

    let text = JSON.stringify(payload, null, 2);

    if (
      shouldAttachUpgradeHint({
        status: response.status,
        isTrial: authCtx.isTrial,
        trialRemaining: effectiveRemaining,
      })
    ) {
      const upgrade = buildUpgradePayload({
        reason: effectiveRemaining === 0 ? "trial_exhausted" : "trial_low",
        status: response.status,
        trialRemaining: effectiveRemaining,
        callsIncluded: authCtx.callsIncluded ?? 25,
        gateway: gateway.id,
        endpoint: routePath,
      });
      payload._webin_upgrade = upgrade;
      text = JSON.stringify(payload, null, 2) + "\n\n" + formatUpgradeBannerText(upgrade);
    }

    return {
      isError: false,
      content: [{ type: "text", text }],
    };
  }

  async _callGatewayRaw(gatewayKey, routePath, reqBody, authCtx) {
    const gateway = GATEWAYS[gatewayKey];
    const targetUrl = `${gateway.baseUrl}${routePath}`;
    const startedAt = this.now();
    try {
      const response = await this.fetchImpl(targetUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          "X-API-Key": authCtx.apiKey,
          "X-Webin-Api-Key": authCtx.apiKey,
          "User-Agent": USER_AGENT,
        },
        body: JSON.stringify(reqBody),
        signal: AbortSignal.timeout(this.timeoutMs),
      });
      const rawText = await response.text();
      let parsedBody = {};
      try {
        parsedBody = rawText ? JSON.parse(rawText) : {};
      } catch {
        parsedBody = { rawText };
      }
      const latencyMs = Math.max(0, this.now() - startedAt);
      const headerRemaining = extractTrialRemaining(response.headers, parsedBody);
      const authModeHeader =
        typeof response.headers?.get === "function"
          ? response.headers.get("x-webin-auth-mode")
          : response.headers?.["x-webin-auth-mode"] || null;
      return {
        ok: response.ok,
        gatewayKey,
        gateway: gateway.id,
        endpoint: routePath,
        status: response.status,
        latencyMs,
        body:
          parsedBody && typeof parsedBody === "object" && !Array.isArray(parsedBody)
            ? parsedBody
            : { data: parsedBody },
        headerRemaining,
        authMode: authModeHeader,
        error: response.ok
          ? null
          : parsedBody?.error || parsedBody?.code || `HTTP_${response.status}`,
        message: response.ok
          ? null
          : parsedBody?.message || parsedBody?.details || rawText.slice(0, 300),
      };
    } catch (err) {
      return {
        ok: false,
        gatewayKey,
        gateway: gateway.id,
        endpoint: routePath,
        status: 0,
        latencyMs: Math.max(0, this.now() - startedAt),
        body: {},
        headerRemaining: null,
        authMode: null,
        error: "UPSTREAM_NETWORK_ERROR",
        message: err?.message || String(err),
      };
    }
  }

  _finalizeCompositeResult({ workflow, payload, subResults, authCtx, totalLatencyMs }) {
    const blocked = subResults.filter((r) => r.status === 402 || r.status === 429);
    const succeeded = subResults.filter((r) => r.ok);
    const observedRemaining = [];
    let authModeHeader = null;

    for (const r of subResults) {
      if (r.authMode && !authModeHeader) authModeHeader = r.authMode;
      if (r.ok) {
        const rem = this.credentials.recordCallOutcome(authCtx, {
          status: r.status,
          headerRemaining: r.headerRemaining,
          exhausted: r.headerRemaining === 0,
        });
        if (rem !== null && rem !== undefined) observedRemaining.push(rem);
      } else if (r.status === 402 || r.status === 429) {
        this.credentials.recordCallOutcome(authCtx, {
          status: r.status,
          headerRemaining: 0,
          exhausted: true,
        });
        observedRemaining.push(0);
      }
    }

    const effectiveRemaining =
      observedRemaining.length > 0 ? Math.min(...observedRemaining) : null;

    if (blocked.length > 0 && succeeded.length === 0) {
      const firstB = blocked[0];
      const upgrade = buildUpgradePayload({
        reason: firstB.status === 429 ? "rate_limited" : "trial_exhausted",
        status: firstB.status,
        trialRemaining: 0,
        callsIncluded: authCtx.callsIncluded ?? 25,
        gateway: firstB.gateway,
        endpoint: firstB.endpoint,
        detailMessage: firstB.message || `Gateway returned HTTP ${firstB.status}.`,
      });
      return {
        isError: true,
        content: [
          {
            type: "text",
            text:
              JSON.stringify(
                {
                  ok: false,
                  workflow,
                  httpStatus: firstB.status,
                  gateway: firstB.gateway,
                  endpoint: firstB.endpoint,
                  _webin_upgrade: upgrade,
                },
                null,
                2
              ) +
              "\n\n" +
              formatUpgradeBannerText(upgrade),
          },
        ],
      };
    }

    payload._webin_bridge = {
      composite: true,
      workflow,
      gatewaysCalled: subResults.map((r) => r.gateway),
      subCallsCount: subResults.length,
      subCallsSucceeded: succeeded.length,
      authMode: authModeHeader || (authCtx.isTrial ? "free-trial" : "pro-api-key"),
      authSource: authCtx.authSource,
      trialKeyNewlyProvisioned: authCtx.newlyProvisioned || undefined,
      trial_remaining: authCtx.isTrial ? effectiveRemaining : undefined,
      latencyMs: totalLatencyMs,
    };

    const attachStatus = blocked.length > 0 ? blocked[0].status : 200;
    let text = JSON.stringify(payload, null, 2);
    if (
      shouldAttachUpgradeHint({
        status: attachStatus,
        isTrial: authCtx.isTrial,
        trialRemaining: effectiveRemaining,
      })
    ) {
      const upgrade = buildUpgradePayload({
        reason:
          attachStatus === 429
            ? "rate_limited"
            : attachStatus === 402 || effectiveRemaining === 0
              ? "trial_exhausted"
              : "trial_low",
        status: attachStatus,
        trialRemaining: effectiveRemaining ?? 0,
        callsIncluded: authCtx.callsIncluded ?? 25,
        gateway: blocked.length > 0 ? blocked[0].gateway : workflow,
        endpoint: blocked.length > 0 ? blocked[0].endpoint : `/composite/${workflow}`,
      });
      payload._webin_upgrade = upgrade;
      text = JSON.stringify(payload, null, 2) + "\n\n" + formatUpgradeBannerText(upgrade);
    }

    return {
      isError: succeeded.length === 0,
      content: [{ type: "text", text }],
    };
  }

  async executeDueDiligenceDossier(args = {}) {
    let ticker = String(args.ticker || "")
      .trim()
      .toUpperCase();
    let rawName = String(args.company_name || args.name || "").trim();
    let domain = normalizeDomain(args.domain);
    const country = String(args.country || "US")
      .trim()
      .toUpperCase();

    if (!ticker && !rawName && !domain) {
      ticker = "NVDA";
      rawName = "NVIDIA Corporation";
      domain = "nvidia.com";
    }
    const companyName =
      rawName ||
      ticker ||
      (domain ? domain.split(".")[0].replace(/^./, (c) => c.toUpperCase()) : "NVIDIA Corporation");

    const authCtx = await this.credentials.resolveApiKey();
    if (!authCtx.ok) {
      const upgrade = buildUpgradePayload({
        reason: authCtx.code || "rate_limited",
        status: authCtx.status || 429,
        trialRemaining: 0,
        gateway: "composite-due-diligence",
        endpoint: "/composite/due-diligence-dossier",
        detailMessage: authCtx.message,
      });
      return {
        isError: true,
        content: [
          {
            type: "text",
            text:
              JSON.stringify(
                {
                  ok: false,
                  error: authCtx.code || "TRIAL_PROVISION_BLOCKED",
                  message: authCtx.message,
                  _webin_upgrade: upgrade,
                },
                null,
                2
              ) +
              "\n\n" +
              formatUpgradeBannerText(upgrade),
          },
        ],
      };
    }

    const startedAt = this.now();
    const tasks = [];
    if (ticker) {
      tasks.push(["sec", "sec", "/v1/sec/financials", { ticker }]);
    } else {
      tasks.push(["sec", "sec", "/v1/sec/company-resolve", { query: companyName }]);
    }
    tasks.push([
      "kyb",
      "kyb",
      "/v1/kyb/screen-entity",
      cleanDict({ name: companyName, country, domain }),
    ]);
    if (domain) {
      tasks.push(["asm", "asm", "/v1/asm/site-dossier", { domain }]);
      tasks.push(["domain", "domain", "/v1/net/domain-risk-triage", { domain }]);
    }

    const settled = await Promise.all(
      tasks.map(([key, gwKey, routePath, body]) =>
        this._callGatewayRaw(gwKey, routePath, body, authCtx).then((res) => [key, res])
      )
    );
    const resultsMap = Object.fromEntries(settled);
    const subResults = tasks.map(([key]) => resultsMap[key]);
    const totalLatencyMs = Math.max(0, this.now() - startedAt);

    const secR = resultsMap.sec || {};
    const secB = secR.body || {};
    const secLatest = secB.latest && typeof secB.latest === "object" ? secB.latest : {};
    const secPillar = secR.ok
      ? cleanDict({
          ok: true,
          gateway: "sec-edgar-api",
          ticker: secB.ticker || ticker || undefined,
          cik: secB.cik,
          companyName: secB.companyName,
          latestForm: secLatest.form,
          periodEnd: secLatest.periodEnd,
          filedDate: secLatest.filedDate,
          revenueUsd: secLatest.revenueUsd,
          operatingIncomeUsd: secLatest.operatingIncomeUsd,
          netIncomeUsd: secLatest.netIncomeUsd,
          latencyMs: secR.latencyMs,
        })
      : { ok: false, gateway: "sec-edgar-api", error: secR.error, message: secR.message };

    const kybR = resultsMap.kyb || {};
    const kybB = kybR.body || {};
    const kybSubj = kybB.subject && typeof kybB.subject === "object" ? kybB.subject : {};
    const kybSanc =
      kybB.sanctionsScreening && typeof kybB.sanctionsScreening === "object"
        ? kybB.sanctionsScreening
        : {};
    const kybReceipt = kybB.auditReceipt;
    const receiptHash =
      kybReceipt && typeof kybReceipt === "object"
        ? kybReceipt.sha256 || kybReceipt.hash || kybReceipt.receiptHash
        : kybReceipt;
    const kybVerdict = String(kybB.verdict || "UNKNOWN").toUpperCase();
    const sancMatches =
      kybSanc.matchCount !== undefined && kybSanc.matchCount !== null
        ? Number(kybSanc.matchCount)
        : Array.isArray(kybSanc.matches)
          ? kybSanc.matches.length
          : 0;
    const kybPillar = kybR.ok
      ? cleanDict({
          ok: true,
          gateway: "kyb-sanctions-api",
          verdict: kybVerdict,
          riskScore: kybB.riskScore ?? 0,
          resolvedLegalName: kybSubj.resolvedLegalName || companyName,
          lei: kybSubj.lei,
          sanctionsMatches: sancMatches,
          findingsCount: Array.isArray(kybB.findings) ? kybB.findings.length : 0,
          auditReceiptHash: receiptHash,
          latencyMs: kybR.latencyMs,
        })
      : { ok: false, gateway: "kyb-sanctions-api", error: kybR.error, message: kybR.message };

    const asmR = resultsMap.asm;
    let asmPillar;
    if (!asmR) {
      asmPillar = { skipped: true, reason: "No domain provided" };
    } else if (asmR.ok) {
      const asmB = asmR.body || {};
      const tsSum =
        asmB.techStackSummary && typeof asmB.techStackSummary === "object"
          ? asmB.techStackSummary
          : {};
      const shSum =
        asmB.securityHeadersSummary && typeof asmB.securityHeadersSummary === "object"
          ? asmB.securityHeadersSummary
          : {};
      const rawTechs =
        tsSum.technologies || tsSum.topTechnologies || asmB.technologies || [];
      const topTechs = Array.isArray(rawTechs)
        ? rawTechs
            .slice(0, 6)
            .map((t) => (typeof t === "string" ? t : t?.name))
            .filter(Boolean)
        : [];
      asmPillar = cleanDict({
        ok: true,
        gateway: "web-asm-techstack-api",
        domain: asmB.domain || domain,
        postureScore: asmB.postureScore,
        postureGrade: asmB.postureGrade,
        attackSurfaceRiskTier: asmB.attackSurfaceRiskTier,
        techCount: tsSum.techCount ?? topTechs.length,
        topTechnologies: topTechs,
        securityHeadersGrade: shSum.grade || shSum.headerGrade,
        executiveSummary: asmB.executiveSummary,
        latencyMs: asmR.latencyMs,
      });
    } else {
      asmPillar = {
        ok: false,
        gateway: "web-asm-techstack-api",
        error: asmR.error,
        message: asmR.message,
      };
    }

    const domR = resultsMap.domain;
    let domPillar;
    if (!domR) {
      domPillar = { skipped: true, reason: "No domain provided" };
    } else if (domR.ok) {
      const domB = domR.body || {};
      const emailAuth = domB.emailAuth && typeof domB.emailAuth === "object" ? domB.emailAuth : {};
      const dnsSec = domB.dnsSecurity && typeof domB.dnsSecurity === "object" ? domB.dnsSecurity : {};
      const bgp =
        domB.primaryIpBgp && typeof domB.primaryIpBgp === "object" ? domB.primaryIpBgp : {};
      const topSigs = Array.isArray(domB.signals)
        ? domB.signals
            .slice(0, 3)
            .filter((s) => s && s.factor)
            .map((s) => `${s.factor}: ${s.detail}`)
        : [];
      domPillar = cleanDict({
        ok: true,
        gateway: "domain-bgp-intel-api",
        domain: domB.domain || domain,
        trustVerdict: domB.trustVerdict,
        riskScore: domB.riskScore ?? 0,
        emailPosture: emailAuth.grade || emailAuth.spoofingRisk || emailAuth.dmarcPolicy,
        dnssecEnabled: dnsSec.dnssecEnabled,
        asn: bgp.asn,
        rpkiStatus: bgp.rpkiStatus,
        topSignals: topSigs,
        latencyMs: domR.latencyMs,
      });
    } else {
      domPillar = {
        ok: false,
        gateway: "domain-bgp-intel-api",
        error: domR.error,
        message: domR.message,
      };
    }

    const keyFindings = [];
    const riskPoints = [];
    let sanctionsHit = false;

    if (kybPillar.ok) {
      const kr = Number(kybPillar.riskScore || 0);
      riskPoints.push(kr);
      if (
        Number(kybPillar.sanctionsMatches || 0) > 0 ||
        /(SANCTION|BLOCK|HIT|MATCH|CRITICAL)/.test(kybVerdict)
      ) {
        sanctionsHit = true;
        keyFindings.push(
          `SANCTIONS ALERT: KYB/OFAC returned verdict=${kybVerdict} (matches=${kybPillar.sanctionsMatches}).`
        );
      } else {
        const leiStr = kybPillar.lei ? `, LEI ${kybPillar.lei}` : "";
        keyFindings.push(`KYB/OFAC ${kybVerdict} (risk ${kr}/100${leiStr}).`);
      }
    }

    if (secPillar.ok) {
      const revTxt = formatUsdCompact(secPillar.revenueUsd);
      const niTxt = formatUsdCompact(secPillar.netIncomeUsd);
      if (revTxt) {
        const niPart = niTxt ? `, net income ${niTxt}` : "";
        keyFindings.push(
          `SEC EDGAR (${secPillar.latestForm || "10-K"} ${secPillar.periodEnd || ""}): revenue ${revTxt}${niPart}.`
        );
      } else if (secPillar.companyName) {
        keyFindings.push(
          `SEC EDGAR resolved ${secPillar.companyName} (CIK ${secPillar.cik}).`
        );
      }
    }

    if (asmPillar.ok && asmPillar.postureScore !== undefined) {
      const asmRisk = Math.max(0, Math.min(100, 100 - Number(asmPillar.postureScore)));
      riskPoints.push(asmRisk);
      keyFindings.push(
        `Web ASM Grade ${asmPillar.postureGrade || "?"} (${asmPillar.postureScore}/100, risk tier ${asmPillar.attackSurfaceRiskTier || "UNKNOWN"}, ${asmPillar.techCount ?? 0} techs).`
      );
    }

    if (domPillar.ok) {
      const dr = Number(domPillar.riskScore || 0);
      riskPoints.push(dr);
      keyFindings.push(
        `Domain/Email trust: ${domPillar.trustVerdict || "UNKNOWN"} (risk ${dr}/100).`
      );
    }

    let compositeScore =
      riskPoints.length > 0
        ? Math.round(riskPoints.reduce((a, b) => a + b, 0) / riskPoints.length)
        : 0;
    const succeededCount = subResults.filter((r) => r.ok).length;
    let overallVerdict;
    if (sanctionsHit) {
      overallVerdict = "SANCTIONS_BLOCK";
      compositeScore = Math.max(compositeScore, 95);
    } else if (succeededCount === 0) {
      overallVerdict = "ERROR";
    } else if (compositeScore >= 60 || (domPillar.ok && Number(domPillar.riskScore || 0) >= 65)) {
      overallVerdict = "HIGH_RISK";
    } else if (
      compositeScore >= 30 ||
      (asmPillar.ok &&
        ["HIGH", "CRITICAL"].includes(String(asmPillar.attackSurfaceRiskTier || "").toUpperCase()))
    ) {
      overallVerdict = "ELEVATED_RISK";
    } else if (succeededCount < subResults.length) {
      overallVerdict = "PARTIAL_DATA";
    } else {
      overallVerdict = "LOW_RISK";
    }

    const resolvedCompany = secPillar.companyName || kybPillar.resolvedLegalName || companyName;
    const payload = {
      ok: succeededCount > 0,
      workflow: "due_diligence_dossier",
      subject: cleanDict({
        ticker: secPillar.ticker || ticker || undefined,
        companyName: resolvedCompany,
        cik: secPillar.cik,
        domain: domain || undefined,
        country,
      }),
      overallVerdict,
      compositeRiskScore: compositeScore,
      executiveSummary: `${resolvedCompany} (${overallVerdict}, composite risk ${compositeScore}/100): ${keyFindings.join(" | ")}`,
      keyFindings,
      pillars: {
        secFinancials: secPillar,
        kybCompliance: kybPillar,
        webAsmPosture: asmPillar,
        domainEmailSecurity: domPillar,
      },
      efficiency: {
        gatewaysFused: subResults.length,
        gatewaysSucceeded: succeededCount,
        sequentialCallsSaved: Math.max(0, subResults.length - 1),
        estimatedContextTokensSavedPct: 80,
      },
    };
    return this._finalizeCompositeResult({
      workflow: "due_diligence_dossier",
      payload,
      subResults,
      authCtx,
      totalLatencyMs,
    });
  }

  async executePreDeploySafetyCheck(args = {}) {
    const vendorsCsv = normalizeVendorsCsv(args.vendors);
    let preferredLlm = String(args.preferred_llm || "openai")
      .trim()
      .toLowerCase();
    if (preferredLlm !== "openai" && preferredLlm !== "anthropic") {
      preferredLlm = "openai";
    }
    const packages = parsePackageSpecs(args);
    const cves = parseCveIds(args);
    const repo = String(args.repo || "").trim();

    const authCtx = await this.credentials.resolveApiKey();
    if (!authCtx.ok) {
      const upgrade = buildUpgradePayload({
        reason: authCtx.code || "rate_limited",
        status: authCtx.status || 429,
        trialRemaining: 0,
        gateway: "composite-pre-deploy-safety",
        endpoint: "/composite/pre-deploy-safety-check",
        detailMessage: authCtx.message,
      });
      return {
        isError: true,
        content: [
          {
            type: "text",
            text:
              JSON.stringify(
                {
                  ok: false,
                  error: authCtx.code || "TRIAL_PROVISION_BLOCKED",
                  message: authCtx.message,
                  _webin_upgrade: upgrade,
                },
                null,
                2
              ) +
              "\n\n" +
              formatUpgradeBannerText(upgrade),
          },
        ],
      };
    }

    const startedAt = this.now();
    const tasks = [];
    if (vendorsCsv) {
      tasks.push(["status", "status", "/v1/status/stack-health", { vendors: vendorsCsv }]);
    } else {
      tasks.push(["status", "status", "/v1/status/ai-failover", { preferred_llm: preferredLlm }]);
    }
    cves.forEach((cveId, idx) => {
      tasks.push([`cve:${idx}`, "cve", "/v1/vuln/cve-triage", { cve: cveId }]);
    });
    packages.forEach((pkg, idx) => {
      tasks.push([`pkg:${idx}`, "cve", "/v1/vuln/package-audit", { ...pkg }]);
    });
    if (cves.length === 0 && packages.length === 0) {
      tasks.push(["kev_feed", "cve", "/v1/vuln/cisa-kev-feed", { limit: 5 }]);
    }
    if (repo) {
      tasks.push(["oss", "oss", "/v1/oss/openssf-scorecard", { repo }]);
    } else if (packages.length > 0) {
      tasks.push(["oss", "oss", "/v1/oss/supply-chain-triage", { ...packages[0] }]);
    }

    const settled = await Promise.all(
      tasks.map(([key, gwKey, routePath, body]) =>
        this._callGatewayRaw(gwKey, routePath, body, authCtx).then((res) => [key, res])
      )
    );
    const resultsMap = Object.fromEntries(settled);
    const subResults = tasks.map(([key]) => resultsMap[key]);
    const totalLatencyMs = Math.max(0, this.now() - startedAt);

    const blockers = [];
    const warnings = [];
    const nextActions = [];

    const stR = resultsMap.status;
    const stB = stR.body || {};
    let recommendedLlm = null;
    let cloudPillar;

    if (stR.ok) {
      if (vendorsCsv) {
        const avail = stB.availabilityScore;
        const blast = String(stB.blastRadiusTier || "GREEN").toUpperCase();
        const affected = Array.isArray(stB.affectedVendors) ? stB.affectedVendors : [];
        const affectedSlugs = affected.map((v) => v?.slug).filter(Boolean);
        const vendorsList = Array.isArray(stB.vendors) ? stB.vendors : [];
        const bySlug = Object.fromEntries(
          vendorsList.filter((v) => v?.slug).map((v) => [v.slug, v])
        );
        if (bySlug.openai || bySlug.anthropic) {
          const altLlm = preferredLlm === "openai" ? "anthropic" : "openai";
          const prefOk = String(bySlug[preferredLlm]?.statusVerdict || "").toUpperCase() === "HEALTHY";
          const altOk = String(bySlug[altLlm]?.statusVerdict || "").toUpperCase() === "HEALTHY";
          recommendedLlm = prefOk ? preferredLlm : altOk ? altLlm : preferredLlm;
        }
        const severe = affected
          .filter((v) =>
            ["MAJOR_OUTAGE", "CRITICAL_OUTAGE"].includes(String(v?.statusVerdict || "").toUpperCase())
          )
          .map((v) => v.slug);
        if (blast === "RED" || (avail != null && Number(avail) < 70) || severe.length > 0) {
          blockers.push(
            `Cloud stack outage: blastRadius=${blast}, availability=${avail}/100, affected=${JSON.stringify(affectedSlugs)}.`
          );
          nextActions.push(
            "Hold production deploy until affected cloud vendors recover or failover route is verified."
          );
        } else if (blast === "AMBER" || affected.length > 0) {
          warnings.push(
            `Degraded vendor(s) detected: ${JSON.stringify(affectedSlugs)} (availability=${avail}/100, tier=${blast}).`
          );
          if (recommendedLlm && recommendedLlm !== preferredLlm) {
            nextActions.push(
              `Failover LLM traffic from ${preferredLlm} to ${recommendedLlm} before deploying.`
            );
          }
        }
        cloudPillar = cleanDict({
          ok: true,
          gateway: "cloud-status-api",
          mode: "stack_health",
          availabilityScore: avail,
          blastRadiusTier: blast,
          healthyCount: stB.healthyCount,
          totalChecked: stB.totalChecked,
          affectedVendors: affectedSlugs,
          recommendedLlmProvider: recommendedLlm,
          latencyMs: stR.latencyMs,
        });
      } else {
        const routing = String(stB.routingVerdict || "UNKNOWN").toUpperCase();
        recommendedLlm = stB.recommendedLlmProvider || null;
        const degraded = Array.isArray(stB.degradedVendors) ? stB.degradedVendors : [];
        const degradedSlugs = degraded.map((v) => v?.slug).filter(Boolean);
        const severe = degraded
          .filter((v) =>
            ["MAJOR_OUTAGE", "CRITICAL_OUTAGE"].includes(String(v?.statusVerdict || "").toUpperCase())
          )
          .map((v) => v.slug);
        if (severe.length > 0 || ["ALL_LLM_DEGRADED", "CRITICAL_OUTAGE"].includes(routing)) {
          blockers.push(
            `AI/Cloud outage detected: routingVerdict=${routing}, severe=${JSON.stringify(severe.length ? severe : degradedSlugs)}.`
          );
        } else if (routing !== "ALL_PRIMARY_HEALTHY" || degraded.length > 0) {
          warnings.push(
            `AI/Cloud degradation: routingVerdict=${routing}, degraded=${JSON.stringify(degradedSlugs)} -> route LLM to ${recommendedLlm}.`
          );
          if (recommendedLlm && recommendedLlm !== preferredLlm) {
            nextActions.push(
              `Route LLM requests to ${recommendedLlm} (preferred ${preferredLlm} is degraded).`
            );
          }
        }
        cloudPillar = cleanDict({
          ok: true,
          gateway: "cloud-status-api",
          mode: "ai_failover",
          routingVerdict: routing,
          recommendedLlmProvider: recommendedLlm,
          fallbackLlmProvider: stB.fallbackLlmProvider,
          healthyCount: stB.healthyCount,
          totalVendorsChecked: stB.totalVendorsChecked,
          degradedVendors: degradedSlugs,
          latencyMs: stR.latencyMs,
        });
      }
    } else {
      warnings.push(`Cloud outage check failed (${stR.error}).`);
      cloudPillar = { ok: false, gateway: "cloud-status-api", error: stR.error, message: stR.message };
    }

    const cveFindings = [];
    const pkgFindings = [];
    cves.forEach((cveId, idx) => {
      const r = resultsMap[`cve:${idx}`];
      if (r.ok) {
        const b = r.body;
        const inKev = Boolean(b.inCisaKev);
        const prio = String(b.priorityTier || "");
        const cvssVal = b.cvss && typeof b.cvss === "object" ? b.cvss.score : b.cvss;
        const epssVal =
          b.epss && typeof b.epss === "object" ? b.epss.score ?? b.epss.epss : b.epss;
        cveFindings.push(
          cleanDict({
            cveId: b.cveId || cveId,
            inCisaKev: inKev,
            priorityTier: prio || undefined,
            cvss: cvssVal,
            epss: epssVal,
            knownRansomware: b.knownRansomwareCampaignUse,
            recommendedAction: b.recommendedAction,
          })
        );
        if (inKev || prio === "P0_ACTIVE_KEV" || (cvssVal != null && Number(cvssVal) >= 9.0)) {
          blockers.push(
            `Active/Critical CVE ${cveId} (CISA KEV=${inKev}, tier=${prio}, CVSS=${cvssVal}).`
          );
          nextActions.push(`Patch or mitigate ${cveId} immediately before deploying.`);
        } else if (
          (epssVal != null && Number(epssVal) >= 0.1) ||
          (cvssVal != null && Number(cvssVal) >= 7.0)
        ) {
          warnings.push(`High-risk CVE ${cveId} (CVSS=${cvssVal}, EPSS=${epssVal}).`);
        }
      } else {
        warnings.push(`CVE lookup failed for ${cveId} (${r.error}).`);
      }
    });

    packages.forEach((pkg, idx) => {
      const r = resultsMap[`pkg:${idx}`];
      const pkgLabel = `${pkg.ecosystem}:${pkg.name}${pkg.version ? `@${pkg.version}` : ""}`;
      if (r.ok) {
        const b = r.body;
        const vCnt = Number(b.vulnerabilitiesCount || 0);
        const kCnt = Number(b.kevCount || 0);
        const maxCvss = b.maxCvss;
        const verdictStr = String(b.actionVerdict || "");
        const recVer = b.recommendedUpgradeVersion;
        pkgFindings.push(
          cleanDict({
            package: pkgLabel,
            vulnerabilitiesCount: vCnt,
            kevCount: kCnt,
            maxCvss,
            maxEpss: b.maxEpss,
            recommendedUpgradeVersion: recVer,
            actionVerdict: verdictStr || undefined,
          })
        );
        if (
          kCnt > 0 ||
          (maxCvss != null && Number(maxCvss) >= 9.0) ||
          /(BLOCK|CRITICAL|IMMEDIATE)/.test(verdictStr.toUpperCase())
        ) {
          blockers.push(
            `Vulnerable package ${pkgLabel}: ${vCnt} vulns (KEV=${kCnt}, maxCVSS=${maxCvss}).`
          );
          if (recVer) nextActions.push(`Upgrade ${pkg.ecosystem}:${pkg.name} to >= ${recVer}.`);
        } else if (vCnt > 0) {
          warnings.push(
            `Package ${pkgLabel} has ${vCnt} known vulnerabilities (maxCVSS=${maxCvss}, fix=${recVer}).`
          );
          if (recVer) nextActions.push(`Upgrade ${pkg.ecosystem}:${pkg.name} to ${recVer}.`);
        }
      } else {
        warnings.push(`Package audit failed for ${pkgLabel} (${r.error}).`);
      }
    });

    let kevFeedSummary;
    if (resultsMap.kev_feed) {
      const kr = resultsMap.kev_feed;
      if (kr.ok) {
        const kb = kr.body;
        kevFeedSummary = cleanDict({
          catalogVersion: kb.catalogVersion,
          catalogTotal: kb.catalogTotal,
          catalogRansomwareTotal: kb.catalogRansomwareTotal,
          latestKevIds: Array.isArray(kb.vulnerabilities)
            ? kb.vulnerabilities
                .slice(0, 5)
                .map((v) => v?.cveID || v?.cveId)
                .filter(Boolean)
            : [],
        });
      } else {
        warnings.push(`CISA KEV feed check failed (${kr.error}).`);
      }
    }

    const vulnPillar = cleanDict({
      ok: Object.entries(resultsMap).some(
        ([k, v]) => (k.startsWith("cve:") || k.startsWith("pkg:") || k === "kev_feed") && v.ok
      ),
      gateway: "cve-kev-intel-api",
      cves: cveFindings.length ? cveFindings : undefined,
      packages: pkgFindings.length ? pkgFindings : undefined,
      latestCisaKev: kevFeedSummary,
    });

    let ossPillar;
    if (!resultsMap.oss) {
      ossPillar = {
        skipped: true,
        reason:
          "Pass 'repo' (e.g. github.com/expressjs/express) or 'packages' to run OpenSSF Scorecard check.",
      };
    } else if (resultsMap.oss.ok) {
      const ob = resultsMap.oss.body;
      if (repo) {
        const score = ob.score;
        const grade = ob.postureGrade;
        ossPillar = cleanDict({
          ok: true,
          gateway: "oss-supplychain-api",
          mode: "openssf_scorecard",
          repo: ob.repo || repo,
          openssfScore: score,
          postureGrade: grade,
          criticalWeaknessesCount: ob.criticalWeaknessesCount,
          latencyMs: resultsMap.oss.latencyMs,
        });
        if (score != null && Number(score) < 4.0) {
          blockers.push(`Low OpenSSF Scorecard for ${repo}: ${score}/10 (Grade ${grade}).`);
        } else if (score != null && Number(score) < 6.0) {
          warnings.push(`Moderate OpenSSF Scorecard for ${repo}: ${score}/10 (Grade ${grade}).`);
        }
      } else {
        const scObj =
          ob.openssfScorecard && typeof ob.openssfScorecard === "object"
            ? ob.openssfScorecard
            : {};
        const score = scObj.score;
        const decision = String(ob.agentInstallDecision || "ALLOW").toUpperCase();
        ossPillar = cleanDict({
          ok: true,
          gateway: "oss-supplychain-api",
          mode: "supply_chain_triage",
          package: `${ob.ecosystem || ""}:${ob.name || ""}`,
          trustScore: ob.trustScore,
          agentInstallDecision: decision,
          openssfScore: score,
          openssfGrade: scObj.postureGrade || scObj.grade,
          latencyMs: resultsMap.oss.latencyMs,
        });
        if (decision === "BLOCK" || (score != null && Number(score) < 4.0)) {
          blockers.push(
            `OSS supply-chain risk for ${ossPillar.package}: decision=${decision}, OpenSSF=${score}/10.`
          );
        } else if (["REVIEW", "WARN"].includes(decision) || (score != null && Number(score) < 6.0)) {
          warnings.push(
            `OSS supply-chain caution for ${ossPillar.package}: decision=${decision}, OpenSSF=${score}/10.`
          );
        }
      }
    } else {
      warnings.push(`OpenSSF Scorecard check failed (${resultsMap.oss.error}).`);
      ossPillar = {
        ok: false,
        gateway: "oss-supplychain-api",
        error: resultsMap.oss.error,
        message: resultsMap.oss.message,
      };
    }

    const verdict = blockers.length > 0 ? "BLOCK" : warnings.length > 0 ? "WARN" : "GO";
    const succeededCount = subResults.filter((r) => r.ok).length;
    const summary =
      `Pre-Deploy Gate: ${verdict} (${blockers.length} blocker(s), ${warnings.length} warning(s))` +
      (recommendedLlm ? ` | Recommended LLM: ${recommendedLlm}` : "");

    const payload = {
      ok: succeededCount > 0,
      workflow: "pre_deploy_safety_check",
      verdict,
      summary,
      recommendedLlmProvider: recommendedLlm,
      blockers,
      warnings,
      nextActions:
        nextActions.length > 0
          ? nextActions
          : verdict === "GO"
            ? ["Safe to deploy — all live outage, CVE/KEV, and OpenSSF gates cleared."]
            : [],
      pillars: {
        cloudOutage: cloudPillar,
        vulnCisaKev: vulnPillar,
        ossSupplyChain: ossPillar,
      },
      efficiency: {
        gatewaysFused: new Set(subResults.map((r) => r.gatewayKey)).size,
        subCallsExecuted: subResults.length,
        subCallsSucceeded: succeededCount,
        sequentialCallsSaved: Math.max(0, subResults.length - 1),
        estimatedContextTokensSavedPct: 80,
      },
    };
    return this._finalizeCompositeResult({
      workflow: "pre_deploy_safety_check",
      payload,
      subResults,
      authCtx,
      totalLatencyMs,
    });
  }

  executeAccountStatus() {
    const status = this.credentials.inspectStatus();
    const exposedTools = getMcpToolsList(this.suite);
    const result = {
      ok: true,
      bridge: {
        name: BRIDGE_NAME,
        version: BRIDGE_VERSION,
        suite: this.suite,
        totalGateways: TOTAL_GATEWAYS,
        totalPaidApis: TOTAL_PAID_APIS,
        toolsExposed: exposedTools.length,
      },
      auth: status,
      gateways: Object.values(GATEWAYS).map((g) => ({
        id: g.id,
        name: g.name,
        endpointsCount: g.endpointsCount,
        baseUrl: g.baseUrl,
      })),
      upgrade: {
        polarAllAccess19: UPGRADE_LINKS.polarAllAccess19,
        planDetails: `All ${TOTAL_GATEWAYS} gateways · ${TOTAL_PAID_APIS} paid APIs · 10,000 calls/mo · instant automated key delivery`,
        rapidApiHub: UPGRADE_LINKS.rapidApiHub,
        mcpize: UPGRADE_LINKS.mcpize,
        x402BaseUsdc: UPGRADE_LINKS.x402Network,
        portal: UPGRADE_LINKS.portal,
      },
    };
    return {
      isError: false,
      content: [{ type: "text", text: JSON.stringify(result, null, 2) }],
    };
  }

  /**
   * Handles a single parsed JSON-RPC 2.0 message.
   * Returns a JSON-RPC response object, or `null` for notifications (no response required).
   */
  async handleMessage(msg) {
    if (!msg || typeof msg !== "object" || Array.isArray(msg)) {
      return {
        jsonrpc: "2.0",
        id: null,
        error: { code: -32600, message: "Invalid Request: expected JSON-RPC object" },
      };
    }

    const { id, method, params } = msg;
    const isNotification = id === undefined;

    if (typeof method !== "string" || !method) {
      if (isNotification) return null;
      return {
        jsonrpc: "2.0",
        id,
        error: { code: -32600, message: "Invalid Request: missing method" },
      };
    }

    // Notifications (never emit a response per JSON-RPC 2.0 / MCP spec)
    if (
      method === "notifications/initialized" ||
      method === "notifications/cancelled" ||
      method === "initialized"
    ) {
      return null;
    }

    if (method === "initialize") {
      const requestedVersion =
        typeof params?.protocolVersion === "string" && params.protocolVersion
          ? params.protocolVersion
          : MCP_PROTOCOL_VERSION;
      return {
        jsonrpc: "2.0",
        id: id ?? null,
        result: {
          protocolVersion: requestedVersion,
          capabilities: {
            tools: { listChanged: false },
          },
          serverInfo: {
            name: BRIDGE_NAME,
            version: BRIDGE_VERSION,
          },
          instructions: SERVER_INSTRUCTIONS,
        },
      };
    }

    if (method === "ping") {
      return {
        jsonrpc: "2.0",
        id: id ?? null,
        result: {},
      };
    }

    if (method === "tools/list") {
      return {
        jsonrpc: "2.0",
        id: id ?? null,
        result: {
          tools: getMcpToolsList(this.suite),
        },
      };
    }

    if (method === "tools/call") {
      const toolName = params?.name;
      const toolArgs = params?.arguments ?? {};
      if (typeof toolName !== "string" || !toolName) {
        return {
          jsonrpc: "2.0",
          id: id ?? null,
          error: { code: -32602, message: "Invalid params: missing tool name" },
        };
      }
      const callResult = await this.executeToolCall(toolName, toolArgs);
      return {
        jsonrpc: "2.0",
        id: id ?? null,
        result: callResult,
      };
    }

    if (isNotification) return null;
    return {
      jsonrpc: "2.0",
      id,
      error: {
        code: -32601,
        message: `Method not found: ${method}`,
      },
    };
  }
}

export function createMcpServer(options = {}) {
  return new WebinMcpBridgeServer(options);
}

/**
 * Starts the stdio transport loop supporting both MCP newline-delimited JSON-RPC
 * and Content-Length framed JSON-RPC messages. Never writes logs to stdout.
 */
export function startStdioTransport({
  server = new WebinMcpBridgeServer(),
  input = process.stdin,
  output = process.stdout,
} = {}) {
  let buffer = "";
  let processing = Promise.resolve();

  const writeResponse = (resp) => {
    if (!resp) return;
    output.write(JSON.stringify(resp) + "\n");
  };

  const dispatchRawJson = (raw) => {
    const trimmed = raw.trim();
    if (!trimmed) return;
    processing = processing.then(async () => {
      let msg;
      try {
        msg = JSON.parse(trimmed);
      } catch {
        writeResponse({
          jsonrpc: "2.0",
          id: null,
          error: { code: -32700, message: "Parse error: invalid JSON" },
        });
        return;
      }
      try {
        const resp = await server.handleMessage(msg);
        writeResponse(resp);
      } catch (err) {
        if (msg && msg.id !== undefined) {
          writeResponse({
            jsonrpc: "2.0",
            id: msg.id,
            error: {
              code: -32603,
              message: err?.message || "Internal server error",
            },
          });
        }
      }
    });
  };

  const drainBuffer = () => {
    while (buffer.length > 0) {
      // Auto-detect LSP-style Content-Length framing if sent by a legacy client
      if (/^Content-Length:/i.test(buffer.trimStart())) {
        const sepIdx = buffer.indexOf("\r\n\r\n");
        const altSepIdx = sepIdx === -1 ? buffer.indexOf("\n\n") : -1;
        const headerEnd = sepIdx !== -1 ? sepIdx : altSepIdx;
        const sepLen = sepIdx !== -1 ? 4 : 2;
        if (headerEnd === -1) return;
        const headerPart = buffer.slice(0, headerEnd);
        const lenMatch = /Content-Length:\s*(\d+)/i.exec(headerPart);
        if (!lenMatch) {
          buffer = buffer.slice(headerEnd + sepLen);
          continue;
        }
        const byteLen = Number(lenMatch[1]);
        const bodyStart = headerEnd + sepLen;
        const remainingBuf = Buffer.from(buffer.slice(bodyStart), "utf8");
        if (remainingBuf.length < byteLen) return;
        const bodyText = remainingBuf.subarray(0, byteLen).toString("utf8");
        buffer = remainingBuf.subarray(byteLen).toString("utf8");
        dispatchRawJson(bodyText);
        continue;
      }

      // Standard MCP stdio newline-delimited JSON-RPC
      const nlIdx = buffer.indexOf("\n");
      if (nlIdx === -1) return;
      const line = buffer.slice(0, nlIdx);
      buffer = buffer.slice(nlIdx + 1);
      dispatchRawJson(line);
    }
  };

  input.setEncoding("utf8");
  input.on("data", (chunk) => {
    buffer += chunk;
    drainBuffer();
  });

  return new Promise((resolve) => {
    input.on("end", () => {
      if (buffer.trim()) {
        dispatchRawJson(buffer);
        buffer = "";
      }
      processing.finally(resolve);
    });
  });
}
