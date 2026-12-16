/**
 * Live End-to-End Smoke Tests for webin-mcp-bridge against Real Production Gateways
 *
 * Proves:
 *   1. Real auto-trial-key provisioning (POST /v1/trial-key -> WEBIN_TRIAL_...) & local caching
 *   2. Real MCP stdio JSON-RPC tools/list (13 tools covering all 12 gateways)
 *   3. Real authenticated MCP tools/call (HTTP 200 structured data) across 4 distinct live gateways:
 *      - SEC EDGAR (webinstudio-sec-edgar-api)
 *      - Website Tech Stack ASM (webinstudio-web-asm-techstack-api)
 *      - Global GeoRisk Supply-Chain (webinstudio-georisk-weather-api)
 *      - CVE/KEV/EPSS Triage (webinstudio-cve-kev-intel-api)
 *
 * Run: node --test test/live_e2e.test.mjs
 */

import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { describe, it } from "node:test";

import { TRIAL_KEY_PREFIX } from "../src/credentials.mjs";
import { WebinMcpBridgeServer } from "../src/server.mjs";

async function retryTransient(fn, attempts = 3) {
  let lastErr;
  for (let i = 0; i < attempts; i += 1) {
    try {
      return await fn();
    } catch (err) {
      lastErr = err;
      const msg = String(err?.message || "");
      // Never retry rate-limit (429) or payment-required (402) responses
      if (msg.includes("429") || msg.includes("402") || msg.includes("trial_ip_limit_reached")) {
        throw err;
      }
      if (i < attempts - 1) {
        await new Promise((r) => setTimeout(r, (i + 1) * 1500));
      }
    }
  }
  throw lastErr;
}

describe("Live E2E Smoke Tests (Auto-Trial Provisioning + 4 Distinct Live Gateways)", () => {
  const externalCredPath = (process.env.WEBIN_CREDENTIALS_PATH || "").trim();
  const tempDir = externalCredPath ? null : fs.mkdtempSync(path.join(os.tmpdir(), "webin-mcp-live-"));
  const credPath = externalCredPath || path.join(tempDir, "credentials.json");

  // Shared server instance so we only mint ONE trial key for the entire E2E run
  const server = new WebinMcpBridgeServer({
    env: process.env.WEBIN_API_KEY ? { WEBIN_API_KEY: process.env.WEBIN_API_KEY } : {},
    credentialsPath: credPath,
    timeoutMs: 30_000,
  });

  it("1. provisions a real cross-gateway WEBIN_TRIAL_... key (or uses cached/env key) & caches it", async () => {
    const auth = await server.credentials.resolveApiKey();
    assert.equal(
      auth.ok,
      true,
      `Auto-trial key provisioning failed: ${auth.code || ""} ${auth.message || ""}`
    );
    if (!process.env.WEBIN_API_KEY) {
      assert.ok(
        auth.apiKey.startsWith(TRIAL_KEY_PREFIX),
        `Expected WEBIN_TRIAL_... key, got prefix ${auth.apiKey.slice(0, 12)}`
      );
      assert.ok(fs.existsSync(credPath), "Expected trial key to be cached locally");
      const cached = JSON.parse(fs.readFileSync(credPath, "utf8"));
      assert.equal(cached.apiKey, auth.apiKey);
    }
  });

  it("2. exposes >=12 flagship composite tools via MCP tools/list", async () => {
    const resp = await server.handleMessage({
      jsonrpc: "2.0",
      id: 100,
      method: "tools/list",
    });
    assert.ok(resp.result.tools.length >= 12);
    const names = new Set(resp.result.tools.map((t) => t.name));
    assert.ok(names.has("webin_sec_edgar_intel"));
    assert.ok(names.has("webin_web_asm_techstack"));
    assert.ok(names.has("webin_georisk_supplychain"));
    assert.ok(names.has("webin_cve_kev_triage"));
  });

  it("3. executes live SEC EDGAR gateway call (HTTP 200 structured data)", async () => {
    const resp = await retryTransient(async () => {
      const r = await server.handleMessage({
        jsonrpc: "2.0",
        id: 101,
        method: "tools/call",
        params: {
          name: "webin_sec_edgar_intel",
          arguments: { mode: "13f_holdings", manager: "berkshire", limit: 5 },
        },
      });
      assert.equal(r.result.isError, false, `SEC call failed: ${r.result.content[0].text}`);
      return r;
    });
    const text = resp.result.content[0].text;
    const jsonPart = text.split("\n\n---\n")[0];
    const data = JSON.parse(jsonPart);
    assert.equal(data._webin_bridge.gateway, "sec-edgar-api");
    assert.equal(data.cik, "0001067983");
    assert.ok(Array.isArray(data.holdings) && data.holdings.length > 0);
  });

  it("4. executes live Web ASM Tech Stack gateway call (HTTP 200 structured data)", async () => {
    const resp = await retryTransient(async () => {
      const r = await server.handleMessage({
        jsonrpc: "2.0",
        id: 102,
        method: "tools/call",
        params: {
          name: "webin_web_asm_techstack",
          arguments: { mode: "tech_stack", domain: "stripe.com" },
        },
      });
      assert.equal(r.result.isError, false, `Web ASM call failed: ${r.result.content[0].text}`);
      return r;
    });
    const jsonPart = resp.result.content[0].text.split("\n\n---\n")[0];
    const data = JSON.parse(jsonPart);
    assert.equal(data._webin_bridge.gateway, "web-asm-techstack-api");
    assert.equal(data.ok, true);
    assert.ok(Number(data.techCount) >= 3, `Expected >=3 detected technologies, got ${data.techCount}`);
  });

  it("5. executes live GeoRisk Supply-Chain gateway call (HTTP 200 structured data)", async () => {
    const resp = await retryTransient(async () => {
      const r = await server.handleMessage({
        jsonrpc: "2.0",
        id: 103,
        method: "tools/call",
        params: {
          name: "webin_georisk_supplychain",
          arguments: { mode: "weather_ops", city: "Busan" },
        },
      });
      assert.equal(r.result.isError, false, `GeoRisk call failed: ${r.result.content[0].text}`);
      return r;
    });
    const jsonPart = resp.result.content[0].text.split("\n\n---\n")[0];
    const data = JSON.parse(jsonPart);
    assert.equal(data._webin_bridge.gateway, "georisk-weather-api");
    assert.equal(data.ok, true);
    assert.equal(data.location?.name, "Busan");
  });

  it("6. executes live CVE/KEV/EPSS Triage gateway call (HTTP 200 structured data)", async () => {
    const resp = await retryTransient(async () => {
      const r = await server.handleMessage({
        jsonrpc: "2.0",
        id: 104,
        method: "tools/call",
        params: {
          name: "webin_cve_kev_triage",
          arguments: { mode: "cve_triage", cve: "CVE-2021-44228" },
        },
      });
      assert.equal(r.result.isError, false, `CVE call failed: ${r.result.content[0].text}`);
      return r;
    });
    const jsonPart = resp.result.content[0].text.split("\n\n---\n")[0];
    const data = JSON.parse(jsonPart);
    assert.equal(data._webin_bridge.gateway, "cve-kev-intel-api");
    assert.equal(data.ok, true);
    assert.equal(data.cveId, "CVE-2021-44228");
    assert.ok(
      ["P0_ACTIVE_KEV", "P1_KEV_EXPLOITED"].includes(data.priorityTier),
      `Expected active KEV priority tier, got ${data.priorityTier}`
    );

    // Cleanup temp directory after final test (only if we created it)
    if (tempDir) {
      fs.rmSync(tempDir, { recursive: true, force: true });
    }
  });
});
