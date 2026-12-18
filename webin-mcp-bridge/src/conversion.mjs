/**
 * Webin Studio PLG Conversion CTA Engine
 *
 * Inspects HTTP 402 / 429 responses and trial_remaining <= 5 signals to attach
 * crisp, developer-friendly upgrade guidance pointing directly to:
 *   - Polar.sh $19/mo All-Access Pro Key (13 gateways, 122+ APIs via https://api.webinstudio.co.kr, 10,000 calls/mo)
 *   - RapidAPI Hub (16 credit-card storefronts)
 *   - MCPize managed storefronts
 *   - Base Mainnet USDC x402 pay-per-call (eip155:8453)
 */

import { TOTAL_GATEWAYS, TOTAL_PAID_APIS, UPGRADE_LINKS } from "./catalog.mjs";

export const LOW_TRIAL_THRESHOLD = 5;

export function extractTrialRemaining(headers, body = null) {
  if (headers) {
    const raw =
      typeof headers.get === "function"
        ? headers.get("x-webin-trial-remaining")
        : headers["x-webin-trial-remaining"] ?? headers["X-Webin-Trial-Remaining"];
    if (raw !== undefined && raw !== null && String(raw).trim() !== "") {
      const n = Number(raw);
      if (Number.isFinite(n)) return Math.max(0, Math.floor(n));
    }
  }
  if (body && typeof body === "object") {
    for (const field of ["trial_remaining", "trialRemaining", "remaining"]) {
      if (body[field] !== undefined && body[field] !== null) {
        const n = Number(body[field]);
        if (Number.isFinite(n)) return Math.max(0, Math.floor(n));
      }
    }
  }
  return null;
}

export function buildUpgradePayload({
  reason = "trial_low",
  status = 200,
  trialRemaining = null,
  callsIncluded = 25,
  gateway = null,
  endpoint = null,
  detailMessage = null,
} = {}) {
  const isBlocked = status === 402 || status === 429 || reason === "trial_exhausted" || reason === "rate_limited";

  let headline;
  if (status === 429 || reason === "rate_limited" || reason === "trial_ip_limit_reached") {
    headline = `Webin Studio free trial limit reached (HTTP 429). Unlock instant uncapped access across all ${TOTAL_GATEWAYS} gateways (${TOTAL_PAID_APIS} APIs, 10,000 calls/mo) with a Polar.sh $19/mo All-Access Pro Key.`;
  } else if (status === 402 || reason === "trial_exhausted" || trialRemaining === 0) {
    headline = `Your 25-call free Webin Studio trial key is exhausted (HTTP 402). Upgrade to the Polar.sh $19/mo All-Access Pro Key to unlock all ${TOTAL_GATEWAYS} gateways (${TOTAL_PAID_APIS} APIs, 10,000 calls/mo) with instant automated key delivery.`;
  } else {
    headline = `Webin Studio Free Trial running low (${trialRemaining}/${callsIncluded} calls remaining). Upgrade to the Polar.sh $19/mo All-Access Pro Key for 10,000 calls/mo across all ${TOTAL_GATEWAYS} gateways (${TOTAL_PAID_APIS} APIs) with instant automated key delivery.`;
  }

  return {
    type: isBlocked ? "upgrade_required" : "trial_low_warning",
    headline,
    detail: detailMessage || undefined,
    trial_remaining: trialRemaining,
    gateways_unlocked: TOTAL_GATEWAYS,
    apis_unlocked: TOTAL_PAID_APIS,
    monthly_quota_pro: "10,000 calls/mo",
    gateway: gateway || undefined,
    endpoint: endpoint || undefined,
    recommended_upgrade: {
      plan: "Webin Studio All-Access Pro Key ($19/mo)",
      delivery: "Instant automated key delivery after checkout",
      checkout_url: UPGRADE_LINKS.polarAllAccess19,
      setup_hint:
        'Set WEBIN_API_KEY="<your-polar-key>" in your MCP server env (Claude Desktop / Cursor / Windsurf / Cline) and restart.',
    },
    alternative_billing_rails: {
      rapidapi_hub: UPGRADE_LINKS.rapidApiHub,
      mcpize_managed_mcp: UPGRADE_LINKS.mcpize,
      x402_base_usdc: {
        network: UPGRADE_LINKS.x402Network,
        manifest: UPGRADE_LINKS.x402Manifest,
      },
    },
  };
}

export function formatUpgradeBannerText(upgradePayload) {
  const rec = upgradePayload.recommended_upgrade;
  const alt = upgradePayload.alternative_billing_rails;
  return [
    "---",
    `[Webin Studio Upgrade Hint] ${upgradePayload.headline}`,
    `• Polar.sh $19/mo All-Access Pro Key (${TOTAL_GATEWAYS} gateways · ${TOTAL_PAID_APIS} APIs · 10,000 calls/mo · instant key delivery): ${rec.checkout_url}`,
    `• Activate immediately: ${rec.setup_hint}`,
    `• Alternative rails: RapidAPI Hub (${alt.rapidapi_hub}) | MCPize (${alt.mcpize_managed_mcp}) | Base USDC x402 (${alt.x402_base_usdc.network})`,
  ].join("\n");
}

export function shouldAttachUpgradeHint({ status, isTrial, trialRemaining }) {
  if (status === 402 || status === 429) return true;
  if (isTrial && trialRemaining !== null && trialRemaining <= LOW_TRIAL_THRESHOLD) return true;
  return false;
}
