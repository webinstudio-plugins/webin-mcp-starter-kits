/**
 * Webin Studio Live `--demo` Runner (v1.1.0)
 *
 * Fires 3 fast parallel live calls across 3 distinct Cloudflare Workers edge gateways:
 *   1. SEC EDGAR 13F Holdings (Berkshire Hathaway)
 *   2. Web ASM Tech Stack (stripe.com)
 *   3. GeoRisk Supply Chain (Busan)
 *
 * Uses auto-provisioned `WEBIN_TRIAL_...` key (or `WEBIN_API_KEY`) and gracefully
 * falls back to free `/v1/preview/...` endpoints if trial provisioning hits IP limits
 * or `--preview` is passed.
 */

import {
  BRIDGE_NAME,
  BRIDGE_VERSION,
  GATEWAYS,
  TOTAL_GATEWAYS,
  TOTAL_PAID_APIS,
  UPGRADE_LINKS,
  USER_AGENT,
} from "./catalog.mjs";
import { extractTrialRemaining } from "./conversion.mjs";
import { CredentialManager, maskApiKey } from "./credentials.mjs";

function formatUsdBillions(val) {
  const num = Number(val);
  if (!Number.isFinite(num) || num <= 0) return null;
  if (num >= 1e9) return `$${(num / 1e9).toFixed(2)}B`;
  if (num >= 1e6) return `$${(num / 1e6).toFixed(1)}M`;
  return `$${Math.round(num).toLocaleString("en-US")}`;
}

function unwrapPayload(raw) {
  if (raw && typeof raw === "object" && raw.data && typeof raw.data === "object") {
    return raw.data;
  }
  return raw && typeof raw === "object" ? raw : {};
}

export const DEMO_CALLS = [
  {
    id: "sec",
    label: "SEC EDGAR 13F Holdings",
    gatewayKey: "sec",
    paidPath: "/v1/sec/13f-holdings",
    paidBody: { manager: "berkshire", limit: 3 },
    previewPath: "/v1/preview/sec/13f-holdings?manager=berkshire&limit=3",
    summarize(raw) {
      const data = unwrapPayload(raw);
      const name = data.managerName || "BERKSHIRE HATHAWAY INC";
      const total = formatUsdBillions(data.totalPortfolioValueUsd);
      const positions = data.totalUniquePositions ?? data.holdings?.length;
      const top =
        Array.isArray(data.holdings) && data.holdings[0]
          ? data.holdings[0].issuer ||
            data.holdings[0].nameOfIssuer ||
            data.holdings[0].ticker ||
            data.holdings[0].name
          : null;
      const parts = [name];
      if (total) parts.push(`AUM ${total}`);
      if (positions != null) parts.push(`${positions} positions`);
      if (top) parts.push(`top: ${top}`);
      if (data.reportDate) parts.push(`as of ${data.reportDate}`);
      return parts.join(" · ");
    },
  },
  {
    id: "asm",
    label: "Web ASM Tech Stack",
    gatewayKey: "asm",
    paidPath: "/v1/asm/tech-stack",
    paidBody: { domain: "stripe.com" },
    previewPath: "/v1/preview/asm/tech-stack?domain=stripe.com",
    summarize(raw) {
      const data = unwrapPayload(raw);
      const domain = data.domain || "stripe.com";
      const techs = Array.isArray(data.technologies) ? data.technologies : [];
      const count = data.techCount ?? techs.length;
      const sampleNames = techs
        .slice(0, 4)
        .map((t) => (typeof t === "string" ? t : t?.name))
        .filter(Boolean);
      const parts = [domain, `${count} technologies detected`];
      if (sampleNames.length) parts.push(`[${sampleNames.join(", ")}]`);
      return parts.join(" · ");
    },
  },
  {
    id: "georisk",
    label: "GeoRisk Supply Chain",
    gatewayKey: "georisk",
    paidPath: "/v1/geo/supply-chain-risk",
    paidBody: { city: "Busan" },
    previewPath: "/v1/preview/geo/supply-chain-risk?city=Busan",
    summarize(raw) {
      const data = unwrapPayload(raw);
      const loc = data.location?.name
        ? `${data.location.name}${data.location.countryCode ? `, ${data.location.countryCode}` : ""}`
        : "Busan";
      const tier = data.disruptionTier || "UNKNOWN";
      const score =
        data.disruptionScore !== undefined && data.disruptionScore !== null
          ? `${data.disruptionScore}/100`
          : "n/a";
      return `${loc} · risk tier ${tier} (${score}) across 6 live hazard/weather feeds`;
    },
  },
];

async function executeSingleDemoCall(spec, { authCtx, creds, fetchImpl, timeoutMs, now, previewOnly }) {
  const gateway = GATEWAYS[spec.gatewayKey];
  const startedAt = now();

  const tryPreview = async (fallbackReason = null) => {
    const previewUrl = `${gateway.baseUrl}${spec.previewPath}`;
    const res = await fetchImpl(previewUrl, {
      method: "GET",
      headers: {
        Accept: "application/json",
        "User-Agent": USER_AGENT,
      },
      signal: AbortSignal.timeout(timeoutMs),
    });
    const rawText = await res.text();
    let parsed = {};
    try {
      parsed = rawText ? JSON.parse(rawText) : {};
    } catch {
      parsed = { rawText };
    }
    const latencyMs = Math.max(0, now() - startedAt);
    return {
      id: spec.id,
      label: spec.label,
      gateway: gateway.id,
      ok: res.ok,
      httpStatus: res.status,
      mode: "preview",
      fallbackReason,
      latencyMs,
      summary: res.ok
        ? spec.summarize(parsed)
        : `HTTP ${res.status}: ${parsed?.message || rawText.slice(0, 120)}`,
    };
  };

  try {
    if (previewOnly || !authCtx || !authCtx.ok) {
      return await tryPreview(
        previewOnly ? "preview_flag" : authCtx?.code || "no_trial_key"
      );
    }

    const paidUrl = `${gateway.baseUrl}${spec.paidPath}`;
    const res = await fetchImpl(paidUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        "X-API-Key": authCtx.apiKey,
        "X-Webin-Api-Key": authCtx.apiKey,
        "User-Agent": USER_AGENT,
      },
      body: JSON.stringify(spec.paidBody),
      signal: AbortSignal.timeout(timeoutMs),
    });

    if (res.status === 402 || res.status === 429) {
      creds.recordCallOutcome(authCtx, {
        status: res.status,
        headerRemaining: 0,
        exhausted: true,
      });
      return await tryPreview(`http_${res.status}`);
    }

    const rawText = await res.text();
    let parsed = {};
    try {
      parsed = rawText ? JSON.parse(rawText) : {};
    } catch {
      parsed = { rawText };
    }
    const latencyMs = Math.max(0, now() - startedAt);
    const headerRemaining = extractTrialRemaining(res.headers, parsed);
    const remaining = res.ok
      ? creds.recordCallOutcome(authCtx, {
          status: res.status,
          headerRemaining,
          exhausted: headerRemaining === 0,
        })
      : null;

    return {
      id: spec.id,
      label: spec.label,
      gateway: gateway.id,
      ok: res.ok,
      httpStatus: res.status,
      mode: authCtx.isTrial ? "trial" : "pro",
      remaining,
      latencyMs,
      summary: res.ok
        ? spec.summarize(parsed)
        : `HTTP ${res.status}: ${parsed?.message || rawText.slice(0, 120)}`,
    };
  } catch (err) {
    return {
      id: spec.id,
      label: spec.label,
      gateway: gateway.id,
      ok: false,
      httpStatus: 0,
      mode: previewOnly ? "preview" : "error",
      latencyMs: Math.max(0, now() - startedAt),
      summary: `Network error: ${err?.message || String(err)}`,
    };
  }
}

export async function runLiveDemo({
  env = process.env,
  credentialsPath = null,
  credentialManager = null,
  fetchImpl = fetch,
  previewOnly = false,
  timeoutMs = 20_000,
  now = () => Date.now(),
} = {}) {
  const startedAt = now();
  const creds =
    credentialManager ||
    new CredentialManager({
      env,
      credentialsPath,
      fetchImpl,
      now,
    });

  let authCtx = null;
  if (!previewOnly) {
    authCtx = await creds.resolveApiKey();
  }

  const calls = await Promise.all(
    DEMO_CALLS.map((spec) =>
      executeSingleDemoCall(spec, {
        authCtx,
        creds,
        fetchImpl,
        timeoutMs,
        now,
        previewOnly,
      })
    )
  );

  const totalLatencyMs = Math.max(0, now() - startedAt);
  const passedCount = calls.filter((c) => c.ok).length;
  const statusAfter = creds.inspectStatus();

  return {
    ok: passedCount === calls.length,
    version: BRIDGE_VERSION,
    passedCount,
    totalCalls: calls.length,
    totalLatencyMs,
    auth: {
      mode: previewOnly
        ? "free_preview"
        : authCtx?.ok
          ? authCtx.authSource
          : "free_preview_fallback",
      keyMasked: authCtx?.ok ? maskApiKey(authCtx.apiKey) : "(preview endpoint)",
      remaining:
        authCtx?.ok && authCtx.isTrial ? statusAfter.remaining : null,
      fallbackReason: !previewOnly && authCtx && !authCtx.ok ? authCtx.code : null,
    },
    calls,
    installHint: "uvx webin-mcp --install claude   # or: cursor | windsurf | vscode",
    upgradeUrl: UPGRADE_LINKS.polarAllAccess19,
  };
}

export function formatDemoReport(result) {
  const lines = [];
  lines.push(
    `${BRIDGE_NAME} v${BRIDGE_VERSION} — Live 3-Gateway Edge Demo (${result.passedCount}/${result.totalCalls} passed in ${result.totalLatencyMs}ms)`
  );
  const rem =
    typeof result.auth.remaining === "number"
      ? ` · ${result.auth.remaining} trial calls remaining`
      : "";
  lines.push(`Auth : ${result.auth.mode} · ${result.auth.keyMasked}${rem}`);
  lines.push("");

  for (let i = 0; i < result.calls.length; i += 1) {
    const c = result.calls[i];
    const icon = c.ok ? "PASS" : "FAIL";
    const modeTag = c.mode.toUpperCase();
    lines.push(
      `  ${i + 1}. [${icon}] ${c.label} (${c.gateway} · ${modeTag} · ${c.latencyMs}ms)`
    );
    lines.push(`     ${c.summary}`);
  }

  lines.push("");
  lines.push("Install into your AI IDE in 1 command:");
  lines.push(`  ${result.installHint}`);
  lines.push(
    `Unlock all ${TOTAL_GATEWAYS} gateways (${TOTAL_PAID_APIS} APIs · 10,000 calls/mo) — Polar $19/mo Pro:`
  );
  lines.push(`  ${result.upgradeUrl}`);
  return lines.join("\n");
}
