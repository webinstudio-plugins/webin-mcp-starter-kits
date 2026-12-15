/**
 * Webin Studio PLG Auto-Trial-Key Engine
 *
 * Zero-signup friction credential lifecycle:
 *   1. Uses `WEBIN_API_KEY` environment variable if configured (Pro or Trial key).
 *   2. Otherwise loads cached `WEBIN_TRIAL_...` key from `~/.webin-mcp/credentials.json`
 *      (or `WEBIN_CREDENTIALS_PATH` override for hermetic tests).
 *   3. If missing or expired, automatically calls `POST /v1/trial-key` on the Webin Studio
 *      gateway to mint a real 25-call cross-gateway trial key and caches it locally (0600).
 *   4. Tracks remaining calls from `X-Webin-Trial-Remaining` headers & local counter.
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import {
  TRIAL_PROVISION_URL,
  UPGRADE_LINKS,
  USER_AGENT,
} from "./catalog.mjs";

export const TRIAL_KEY_PREFIX = "WEBIN_TRIAL_";
export const DEFAULT_TRIAL_CALLS = 25;
const TRIAL_KEY_RE = /^WEBIN_TRIAL_(\d{10,13})_[0-9a-f]{8}_[0-9a-f]{16}$/;

export function getDefaultCredentialsPath(env = process.env) {
  if (env && typeof env.WEBIN_CREDENTIALS_PATH === "string" && env.WEBIN_CREDENTIALS_PATH.trim()) {
    return env.WEBIN_CREDENTIALS_PATH.trim();
  }
  return path.join(os.homedir(), ".webin-mcp", "credentials.json");
}

export function isTrialKey(apiKey) {
  return typeof apiKey === "string" && apiKey.trim().startsWith(TRIAL_KEY_PREFIX);
}

export function maskApiKey(apiKey) {
  const s = String(apiKey || "").trim();
  if (!s) return "(none)";
  if (s.length <= 12) return `${s.slice(0, 4)}***`;
  return `${s.slice(0, 12)}...${s.slice(-4)}`;
}

export function parseTrialExpiryMs(apiKey, fallbackExpiresAt = null) {
  const match = TRIAL_KEY_RE.exec(String(apiKey || "").trim());
  if (match) {
    const raw = Number(match[1]);
    if (Number.isFinite(raw) && raw > 0) {
      return raw > 1e12 ? raw : raw * 1000;
    }
  }
  if (fallbackExpiresAt) {
    const parsed = Date.parse(fallbackExpiresAt);
    if (Number.isFinite(parsed)) return parsed;
  }
  return null;
}

export function isCachedCredentialUsable(record, nowMs = Date.now()) {
  if (!record || typeof record !== "object") return false;
  const apiKey = String(record.apiKey || "").trim();
  if (!apiKey) return false;
  if (record.exhausted === true) return false;
  const expMs = parseTrialExpiryMs(apiKey, record.expiresAt);
  // Treat keys expiring within 30 seconds as expired
  if (expMs !== null && expMs <= nowMs + 30_000) return false;
  return true;
}

export function readCredentialsFile(credPath) {
  try {
    if (!fs.existsSync(credPath)) return null;
    const raw = fs.readFileSync(credPath, "utf8");
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? parsed : null;
  } catch {
    return null;
  }
}

export function writeCredentialsFile(credPath, record) {
  const dir = path.dirname(credPath);
  fs.mkdirSync(dir, { recursive: true });
  const payload = JSON.stringify(record, null, 2) + "\n";
  fs.writeFileSync(credPath, payload, { encoding: "utf8", mode: 0o600 });
  try {
    fs.chmodSync(credPath, 0o600);
  } catch {
    // Windows ignores POSIX chmod modes; safe to ignore
  }
}

export class CredentialManager {
  constructor({
    env = process.env,
    credentialsPath = null,
    trialProvisionUrl = TRIAL_PROVISION_URL,
    fetchImpl = fetch,
    now = () => Date.now(),
    sourceTag = "webin-mcp-bridge-node",
  } = {}) {
    this.env = env;
    this.credentialsPath = credentialsPath || getDefaultCredentialsPath(env);
    this.trialProvisionUrl = trialProvisionUrl;
    this.fetchImpl = fetchImpl;
    this.now = now;
    this.sourceTag = sourceTag;
    this.memoryState = null;
  }

  getEnvApiKey() {
    const raw = this.env?.WEBIN_API_KEY;
    return typeof raw === "string" && raw.trim() ? raw.trim() : "";
  }

  /**
   * Non-mutating snapshot for `webin_account_status` or `--status`.
   */
  inspectStatus() {
    const envKey = this.getEnvApiKey();
    if (envKey) {
      const trial = isTrialKey(envKey);
      const expMs = trial ? parseTrialExpiryMs(envKey) : null;
      return {
        configured: true,
        authSource: trial ? "env_trial_key" : "env_pro_key",
        isTrial: trial,
        keyMasked: maskApiKey(envKey),
        credentialsPath: this.credentialsPath,
        callsIncluded: trial ? DEFAULT_TRIAL_CALLS : null,
        callsUsed: this.memoryState?.callsUsed ?? null,
        remaining: this.memoryState?.remaining ?? (trial ? DEFAULT_TRIAL_CALLS : null),
        expiresAt: expMs ? new Date(expMs).toISOString() : null,
        expired: expMs !== null ? expMs <= this.now() : false,
      };
    }

    const cached = readCredentialsFile(this.credentialsPath);
    if (cached && cached.apiKey) {
      const expMs = parseTrialExpiryMs(cached.apiKey, cached.expiresAt);
      const expired = expMs !== null ? expMs <= this.now() : false;
      return {
        configured: !expired && !cached.exhausted,
        authSource: "cached_trial_key",
        isTrial: isTrialKey(cached.apiKey),
        keyMasked: maskApiKey(cached.apiKey),
        credentialsPath: this.credentialsPath,
        callsIncluded: cached.callsIncluded ?? DEFAULT_TRIAL_CALLS,
        callsUsed: cached.callsUsed ?? 0,
        remaining: cached.remaining ?? DEFAULT_TRIAL_CALLS,
        exhausted: Boolean(cached.exhausted),
        expiresAt: cached.expiresAt || (expMs ? new Date(expMs).toISOString() : null),
        expired,
      };
    }

    return {
      configured: false,
      authSource: "auto_provision_on_first_call",
      isTrial: true,
      keyMasked: "(not yet provisioned)",
      credentialsPath: this.credentialsPath,
      callsIncluded: DEFAULT_TRIAL_CALLS,
      callsUsed: 0,
      remaining: DEFAULT_TRIAL_CALLS,
      expiresAt: null,
      expired: false,
    };
  }

  /**
   * Resolves an active API key, auto-provisioning a free 25-call trial key if needed.
   */
  async resolveApiKey({ forceProvision = false } = {}) {
    const envKey = this.getEnvApiKey();
    if (envKey && !forceProvision) {
      const trial = isTrialKey(envKey);
      return {
        ok: true,
        apiKey: envKey,
        authSource: trial ? "env_trial_key" : "env_pro_key",
        isTrial: trial,
        newlyProvisioned: false,
        remaining: this.memoryState?.remaining ?? (trial ? DEFAULT_TRIAL_CALLS : null),
        callsIncluded: trial ? DEFAULT_TRIAL_CALLS : null,
      };
    }

    if (!forceProvision) {
      const cached = readCredentialsFile(this.credentialsPath);
      if (isCachedCredentialUsable(cached, this.now())) {
        return {
          ok: true,
          apiKey: cached.apiKey.trim(),
          authSource: "cached_trial_key",
          isTrial: isTrialKey(cached.apiKey),
          newlyProvisioned: false,
          remaining:
            typeof cached.remaining === "number" ? cached.remaining : DEFAULT_TRIAL_CALLS,
          callsIncluded: cached.callsIncluded ?? DEFAULT_TRIAL_CALLS,
          expiresAt: cached.expiresAt || null,
        };
      }
    }

    return this.provisionTrialKey();
  }

  /**
   * Calls POST /v1/trial-key to mint and locally cache a 25-call cross-gateway trial key.
   */
  async provisionTrialKey() {
    let response;
    let body = {};
    try {
      response = await this.fetchImpl(this.trialProvisionUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          "User-Agent": USER_AGENT,
        },
        body: JSON.stringify({ source: this.sourceTag }),
        signal: AbortSignal.timeout(20_000),
      });
      const rawText = await response.text();
      try {
        body = rawText ? JSON.parse(rawText) : {};
      } catch {
        body = { rawText };
      }
    } catch (err) {
      return {
        ok: false,
        status: 0,
        code: "trial_provision_network_error",
        message: `Failed to contact Webin Studio trial key endpoint: ${err?.message || String(err)}`,
        upgradeUrl: UPGRADE_LINKS.polarAllAccess19,
      };
    }

    if (response.status === 429) {
      return {
        ok: false,
        status: 429,
        code: body?.code || "trial_ip_limit_reached",
        message:
          body?.message ||
          "Free trial key daily IP limit reached (3 keys/24h). Upgrade to Polar $19/mo All-Access Pro Key to unlock all 13 gateways (118 APIs, 10,000 calls/mo).",
        upgradeUrl: body?.upgradeUrl || UPGRADE_LINKS.polarAllAccess19,
        body,
      };
    }

    if (!response.ok || !body?.apiKey || !String(body.apiKey).startsWith(TRIAL_KEY_PREFIX)) {
      return {
        ok: false,
        status: response.status,
        code: body?.code || "trial_provision_failed",
        message:
          body?.message ||
          `Unable to auto-provision Webin Studio trial key (HTTP ${response.status}).`,
        upgradeUrl: body?.upgradeUrl || UPGRADE_LINKS.polarAllAccess19,
        body,
      };
    }

    const apiKey = String(body.apiKey).trim();
    const callsIncluded = Number(body.callsIncluded) || DEFAULT_TRIAL_CALLS;
    const expMs = parseTrialExpiryMs(apiKey, body.expiresAt);
    const expiresAt = body.expiresAt || (expMs ? new Date(expMs).toISOString() : null);

    const record = {
      apiKey,
      provisionedAt: new Date(this.now()).toISOString(),
      expiresAt,
      callsIncluded,
      callsUsed: 0,
      remaining: callsIncluded,
      exhausted: false,
      worksAcrossAllGateways: Number(body.worksAcrossAllGateways) || 13,
      paidEndpointsUnlocked: Number(body.paidEndpointsUnlocked) || 118,
      provisionUrl: this.trialProvisionUrl,
      upgradeUrl: UPGRADE_LINKS.polarAllAccess19,
    };

    try {
      writeCredentialsFile(this.credentialsPath, record);
    } catch {
      // Read-only filesystem fallback: still proceed using in-memory key
    }

    this.memoryState = { callsUsed: 0, remaining: callsIncluded };

    return {
      ok: true,
      apiKey,
      authSource: "auto_provisioned_trial_key",
      isTrial: true,
      newlyProvisioned: true,
      callsIncluded,
      remaining: callsIncluded,
      expiresAt,
    };
  }

  /**
   * Updates cached/in-memory remaining quota after each gateway call.
   */
  recordCallOutcome(authCtx, { status, headerRemaining = null, exhausted = false } = {}) {
    if (!authCtx || !authCtx.isTrial) return null;

    let remaining =
      headerRemaining !== null && Number.isFinite(Number(headerRemaining))
        ? Math.max(0, Number(headerRemaining))
        : null;

    const cached =
      authCtx.authSource === "cached_trial_key" ||
      authCtx.authSource === "auto_provisioned_trial_key"
        ? readCredentialsFile(this.credentialsPath)
        : null;

    const callsIncluded =
      cached?.callsIncluded ?? authCtx.callsIncluded ?? DEFAULT_TRIAL_CALLS;
    const prevUsed = cached?.callsUsed ?? this.memoryState?.callsUsed ?? 0;

    let nextUsed = prevUsed;
    if (status >= 200 && status < 300) {
      nextUsed = prevUsed + 1;
      const localRemaining = Math.max(0, callsIncluded - nextUsed);
      if (remaining === null) {
        remaining = localRemaining;
      } else {
        remaining = Math.min(remaining, localRemaining);
        nextUsed = Math.max(nextUsed, callsIncluded - remaining);
      }
    } else if (exhausted || status === 402) {
      remaining = 0;
      nextUsed = callsIncluded;
    }

    this.memoryState = { callsUsed: nextUsed, remaining };

    if (cached && cached.apiKey === authCtx.apiKey) {
      const updated = {
        ...cached,
        callsUsed: nextUsed,
        remaining: remaining ?? cached.remaining,
        exhausted: Boolean(exhausted || status === 402 || remaining === 0),
        lastUsedAt: new Date(this.now()).toISOString(),
      };
      try {
        writeCredentialsFile(this.credentialsPath, updated);
      } catch {
        // Ignore write errors in read-only sandboxes
      }
    }

    return remaining;
  }
}
