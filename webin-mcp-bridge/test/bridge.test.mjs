/**
 * Unit & Stdio Subprocess Tests for webin-mcp-bridge (Node.js 20+ zero dependencies)
 * Run: node --test test/bridge.test.mjs
 */

import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath } from "node:url";

import {
  GATEWAYS,
  TOOL_SPECS,
  TOTAL_GATEWAYS,
  TOTAL_PAID_APIS,
  TRIAL_PROVISION_URL,
  UPGRADE_LINKS,
  getMcpToolsList,
} from "../src/catalog.mjs";
import { CredentialManager, maskApiKey, parseTrialExpiryMs } from "../src/credentials.mjs";
import { WebinMcpBridgeServer } from "../src/server.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const BIN_PATH = path.resolve(__dirname, "..", "bin", "webin-mcp.mjs");
const POLAR_PRO_URL =
  "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K";

function makeTempCredPath() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "webin-mcp-test-"));
  return { dir, file: path.join(dir, "credentials.json") };
}

function makeFakeResponse(body, { status = 200, headers = {} } = {}) {
  const map = new Map(
    Object.entries(headers).map(([k, v]) => [k.toLowerCase(), String(v)])
  );
  const textBody = typeof body === "string" ? body : JSON.stringify(body);
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (k) => map.get(String(k).toLowerCase()) ?? null,
    },
    async text() {
      return textBody;
    },
  };
}

describe("Catalog & Tool Metadata", () => {
  it("covers all 12 live gateways and 112 paid APIs with 13 read-only MCP tools", () => {
    assert.equal(TOTAL_GATEWAYS, 12);
    assert.equal(TOTAL_PAID_APIS, 112);

    const tools = getMcpToolsList();
    assert.ok(tools.length >= 12, `Expected >=12 tools, got ${tools.length}`);
    assert.equal(tools.length, 13);

    const coveredGateways = new Set(
      TOOL_SPECS.filter((t) => t.gatewayKey).map((t) => t.gatewayKey)
    );
    for (const gwKey of Object.keys(GATEWAYS)) {
      assert.ok(
        coveredGateways.has(gwKey),
        `Gateway "${gwKey}" is not covered by any MCP tool`
      );
    }

    for (const tool of tools) {
      assert.equal(typeof tool.name, "string");
      assert.ok(tool.description.length > 40, `Tool ${tool.name} description too short`);
      assert.equal(tool.inputSchema?.type, "object");
      assert.equal(
        tool.annotations?.readOnlyHint,
        true,
        `Tool ${tool.name} must declare annotations.readOnlyHint: true`
      );
    }
    assert.equal(UPGRADE_LINKS.polarAllAccess19, POLAR_PRO_URL);
  });

  it("auto-infers composite modes cleanly across vertical gateways", () => {
    const sec = TOOL_SPECS.find((t) => t.name === "webin_sec_edgar_intel");
    assert.equal(sec.resolveRoute({ manager: "berkshire" }).path, "/v1/sec/13f-holdings");
    assert.equal(sec.resolveRoute({ ticker: "TSLA" }).path, "/v1/sec/insider-trades");

    const kyb = TOOL_SPECS.find((t) => t.name === "webin_kyb_ofac_screen");
    assert.equal(
      kyb.resolveRoute({ address: "0x098B716B8Aaf21512996dC57EB0615e2383E2f96" }).path,
      "/v1/kyb/wallet-sanctions"
    );

    const cve = TOOL_SPECS.find((t) => t.name === "webin_cve_kev_triage");
    assert.equal(
      cve.resolveRoute({ ecosystem: "npm", name: "lodash" }).path,
      "/v1/vuln/package-audit"
    );

    const x402 = TOOL_SPECS.find((t) => t.name === "webin_saas_ai_market_intel");
    const saasRoute = x402.resolveRoute({
      vendor: "Linear",
      pricingUrl: "https://linear.app/pricing",
    });
    assert.equal(saasRoute.path, "/v1/saas-pricing");
    assert.equal(saasRoute.body.targets[0].pricingUrl, "https://linear.app/pricing");
  });
});

describe("PLG Auto-Trial-Key Engine (CredentialManager)", () => {
  it("prioritizes WEBIN_API_KEY env var without touching trial endpoint or cache", async () => {
    const { dir, file } = makeTempCredPath();
    try {
      let fetchCalls = 0;
      const mgr = new CredentialManager({
        env: { WEBIN_API_KEY: "WEBIN_PRO_demo_key_123456" },
        credentialsPath: file,
        fetchImpl: async () => {
          fetchCalls += 1;
          throw new Error("Should not call fetch when WEBIN_API_KEY is set");
        },
      });
      const res = await mgr.resolveApiKey();
      assert.equal(res.ok, true);
      assert.equal(res.apiKey, "WEBIN_PRO_demo_key_123456");
      assert.equal(res.authSource, "env_pro_key");
      assert.equal(res.isTrial, false);
      assert.equal(fetchCalls, 0);
      assert.equal(maskApiKey(res.apiKey).includes("demo_key"), false);
    } finally {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  });

  it("auto-provisions WEBIN_TRIAL_ key via POST /v1/trial-key, caches locally, and reuses cache", async () => {
    const { dir, file } = makeTempCredPath();
    try {
      const futureSec = Math.floor(Date.now() / 1000) + 86400;
      const fakeKey = `WEBIN_TRIAL_${futureSec}_a1b2c3d4_0123456789abcdef`;
      let provisionCalls = 0;

      const mgr = new CredentialManager({
        env: {},
        credentialsPath: file,
        fetchImpl: async (url, init) => {
          provisionCalls += 1;
          assert.equal(url, TRIAL_PROVISION_URL);
          assert.equal(init.method, "POST");
          return makeFakeResponse({
            ok: true,
            apiKey: fakeKey,
            callsIncluded: 25,
            expiresAt: new Date(futureSec * 1000).toISOString(),
            worksAcrossAllGateways: 12,
            paidEndpointsUnlocked: 112,
          });
        },
      });

      const first = await mgr.resolveApiKey();
      assert.equal(first.ok, true);
      assert.equal(first.apiKey, fakeKey);
      assert.equal(first.newlyProvisioned, true);
      assert.equal(provisionCalls, 1);
      assert.ok(fs.existsSync(file), "Expected credentials.json to be written");

      // Second call reuses cached file without another HTTP mint call
      const second = await mgr.resolveApiKey();
      assert.equal(second.ok, true);
      assert.equal(second.apiKey, fakeKey);
      assert.equal(second.authSource, "cached_trial_key");
      assert.equal(second.newlyProvisioned, false);
      assert.equal(provisionCalls, 1);
      assert.ok(parseTrialExpiryMs(fakeKey) > Date.now());
    } finally {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  });

  it("re-provisions automatically when cached trial key is expired", async () => {
    const { dir, file } = makeTempCredPath();
    try {
      const expiredSec = Math.floor(Date.now() / 1000) - 3600;
      const freshSec = Math.floor(Date.now() / 1000) + 86400;
      const oldKey = `WEBIN_TRIAL_${expiredSec}_11111111_0123456789abcdef`;
      const newKey = `WEBIN_TRIAL_${freshSec}_22222222_fedcba9876543210`;
      fs.writeFileSync(
        file,
        JSON.stringify({ apiKey: oldKey, expiresAt: new Date(expiredSec * 1000).toISOString() })
      );

      let calls = 0;
      const mgr = new CredentialManager({
        env: {},
        credentialsPath: file,
        fetchImpl: async () => {
          calls += 1;
          return makeFakeResponse({ ok: true, apiKey: newKey, callsIncluded: 25 });
        },
      });

      const res = await mgr.resolveApiKey();
      assert.equal(res.ok, true);
      assert.equal(res.apiKey, newKey);
      assert.equal(calls, 1);
    } finally {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  });
});

describe("MCP JSON-RPC 2.0 Protocol & Built-In PLG Conversion CTA", () => {
  it("handles initialize, notifications/initialized, ping, tools/list, account_status, and unknown methods", async () => {
    const { dir, file } = makeTempCredPath();
    try {
      const srv = new WebinMcpBridgeServer({ env: {}, credentialsPath: file });

      const initResp = await srv.handleMessage({
        jsonrpc: "2.0",
        id: 1,
        method: "initialize",
        params: { protocolVersion: "2025-03-26", clientInfo: { name: "test", version: "1.0" } },
      });
      assert.equal(initResp.result.serverInfo.name, "webin-mcp");
      assert.equal(initResp.result.protocolVersion, "2025-03-26");

      const notifResp = await srv.handleMessage({
        jsonrpc: "2.0",
        method: "notifications/initialized",
      });
      assert.equal(notifResp, null);

      const pingResp = await srv.handleMessage({ jsonrpc: "2.0", id: 2, method: "ping" });
      assert.deepEqual(pingResp.result, {});

      const listResp = await srv.handleMessage({ jsonrpc: "2.0", id: 3, method: "tools/list" });
      assert.equal(listResp.result.tools.length, 13);

      const statusResp = await srv.handleMessage({
        jsonrpc: "2.0",
        id: 4,
        method: "tools/call",
        params: { name: "webin_account_status", arguments: {} },
      });
      assert.equal(statusResp.result.isError, false);
      const parsedStatus = JSON.parse(statusResp.result.content[0].text);
      assert.equal(parsedStatus.bridge.totalGateways, 12);
      assert.equal(parsedStatus.bridge.totalPaidApis, 112);
      assert.equal(parsedStatus.upgrade.polarAllAccess19, POLAR_PRO_URL);

      const unknownResp = await srv.handleMessage({
        jsonrpc: "2.0",
        id: 5,
        method: "nonexistent/method",
      });
      assert.equal(unknownResp.error.code, -32601);
    } finally {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  });

  it("appends Polar $19/mo upgrade hint when trial_remaining <= 5", async () => {
    const { dir, file } = makeTempCredPath();
    try {
      const futureSec = Math.floor(Date.now() / 1000) + 86400;
      const trialKey = `WEBIN_TRIAL_${futureSec}_aaaaaaaa_0123456789abcdef`;
      let sentKeyHeader = null;

      const srv = new WebinMcpBridgeServer({
        env: { WEBIN_API_KEY: trialKey },
        credentialsPath: file,
        fetchImpl: async (url, init) => {
          sentKeyHeader = init.headers["X-Webin-Api-Key"];
          assert.equal(
            url,
            "https://webinstudio-cve-kev-intel-api.thenthenthen.workers.dev/v1/vuln/cve-triage"
          );
          return makeFakeResponse(
            { ok: true, cveId: "CVE-2021-44228", priorityTier: "P0_ACTIVE_KEV" },
            {
              status: 200,
              headers: {
                "x-webin-auth-mode": "free-trial",
                "x-webin-trial-remaining": "3",
              },
            }
          );
        },
      });

      const resp = await srv.handleMessage({
        jsonrpc: "2.0",
        id: 10,
        method: "tools/call",
        params: { name: "webin_cve_kev_triage", arguments: { cve: "CVE-2021-44228" } },
      });

      assert.equal(sentKeyHeader, trialKey);
      assert.equal(resp.result.isError, false);
      const text = resp.result.content[0].text;
      assert.ok(text.includes("CVE-2021-44228"));
      assert.ok(text.includes(POLAR_PRO_URL), "Missing exact Polar $19/mo checkout URL");
      assert.ok(text.includes("10,000 calls/mo"), "Missing Pro quota hint");
      assert.ok(text.includes("RapidAPI"), "Missing RapidAPI rail");
      assert.ok(text.includes("MCPize"), "Missing MCPize rail");
      assert.ok(text.includes("eip155:8453"), "Missing Base USDC x402 rail");
    } finally {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  });

  it("returns crisp Polar $19/mo upgrade CTA on HTTP 402 exhausted trial and HTTP 429 rate limit", async () => {
    const { dir, file } = makeTempCredPath();
    try {
      const futureSec = Math.floor(Date.now() / 1000) + 86400;
      const trialKey = `WEBIN_TRIAL_${futureSec}_bbbbbbbb_0123456789abcdef`;

      for (const statusCode of [402, 429]) {
        const srv = new WebinMcpBridgeServer({
          env: { WEBIN_API_KEY: trialKey },
          credentialsPath: file,
          fetchImpl: async () =>
            makeFakeResponse(
              {
                ok: false,
                code: statusCode === 402 ? "trial_limit_reached" : "rate_limited",
                message: `Simulated HTTP ${statusCode}`,
              },
              { status: statusCode }
            ),
        });

        const resp = await srv.handleMessage({
          jsonrpc: "2.0",
          id: statusCode,
          method: "tools/call",
          params: { name: "webin_web_asm_techstack", arguments: { domain: "stripe.com" } },
        });

        assert.equal(resp.result.isError, true);
        const text = resp.result.content[0].text;
        assert.ok(
          text.includes(POLAR_PRO_URL),
          `HTTP ${statusCode} response must include Polar $19/mo checkout URL`
        );
        assert.ok(text.includes("WEBIN_API_KEY"), "Must explain how to configure WEBIN_API_KEY");
        assert.ok(text.includes("rapidapi.com"), "Must include RapidAPI alternative rail");
        assert.ok(text.includes("mcpize.com"), "Must include MCPize alternative rail");
        assert.ok(text.includes("eip155:8453"), "Must include Base USDC x402 rail");
      }
    } finally {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  });

  it("runs real bin/webin-mcp.mjs over stdio JSON-RPC cleanly", async () => {
    const child = spawn(process.execPath, [BIN_PATH], {
      stdio: ["pipe", "pipe", "pipe"],
    });

    const lines = [];
    let stderr = "";
    child.stdout.setEncoding("utf8");
    child.stderr.setEncoding("utf8");
    child.stderr.on("data", (d) => {
      stderr += d;
    });

    const received = new Promise((resolve, reject) => {
      let buf = "";
      const timer = setTimeout(
        () => reject(new Error(`Timeout waiting for stdio output. stderr=${stderr}`)),
        10_000
      );
      child.stdout.on("data", (chunk) => {
        buf += chunk;
        let idx;
        while ((idx = buf.indexOf("\n")) !== -1) {
          const line = buf.slice(0, idx).trim();
          buf = buf.slice(idx + 1);
          if (line) lines.push(JSON.parse(line));
          if (lines.length === 3) {
            clearTimeout(timer);
            resolve();
          }
        }
      });
      child.on("error", (err) => {
        clearTimeout(timer);
        reject(err);
      });
    });

    child.stdin.write(
      JSON.stringify({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} }) + "\n"
    );
    child.stdin.write(
      JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n"
    );
    child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: 2, method: "ping" }) + "\n");
    child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: 3, method: "tools/list" }) + "\n");
    child.stdin.end();

    await received;
    assert.equal(lines[0].id, 1);
    assert.equal(lines[0].result.serverInfo.name, "webin-mcp");
    assert.equal(lines[1].id, 2);
    assert.deepEqual(lines[1].result, {});
    assert.equal(lines[2].id, 3);
    assert.equal(lines[2].result.tools.length, 13);
    assert.equal(stderr.trim(), "");
  });
});

describe("Postman Collection v2.1 (webin-studio-112-apis.postman_collection.json)", () => {
  it("is valid Postman v2.1 JSON covering all 12 gateways with auto-trial-key pre-request & Polar CTA", () => {
    const postmanPath = path.resolve(
      __dirname,
      "..",
      "..",
      "webin-studio-112-apis.postman_collection.json"
    );
    assert.ok(fs.existsSync(postmanPath), `Missing ${postmanPath}`);
    const col = JSON.parse(fs.readFileSync(postmanPath, "utf8"));

    assert.equal(
      col.info?.schema,
      "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
    );
    assert.ok(Array.isArray(col.item) && col.item.length >= 13, "Expected >=13 folders (00 + 12 gateways)");

    const varMap = new Map((col.variable || []).map((v) => [v.key, v.value]));
    assert.equal(varMap.get("WEBIN_API_KEY"), "");
    assert.equal(varMap.get("POLAR_PRO_CHECKOUT_URL"), POLAR_PRO_URL);

    // Verify all 12 live gateway base URLs are wired as collection variables
    const varValues = new Set(varMap.values());
    for (const gw of Object.values(GATEWAYS)) {
      assert.ok(
        varValues.has(gw.baseUrl),
        `Postman collection missing baseUrl variable for gateway ${gw.id} (${gw.baseUrl})`
      );
    }

    // Verify auto-trial-key pre-request script and conversion CTA test script
    const preEvt = (col.event || []).find((e) => e.listen === "prerequest");
    assert.ok(preEvt, "Missing collection-level prerequest script");
    const preCode = (preEvt.script?.exec || []).join("\n");
    assert.ok(preCode.includes("/v1/trial-key"), "Pre-request script must call /v1/trial-key");
    assert.ok(preCode.includes("WEBIN_TRIAL_"), "Pre-request script must check WEBIN_TRIAL_ prefix");
    assert.ok(preCode.includes("X-Webin-Api-Key"), "Pre-request script must set X-Webin-Api-Key header");
    assert.ok(preCode.includes(POLAR_PRO_URL), "Pre-request script must include Polar $19/mo URL");

    const testEvt = (col.event || []).find((e) => e.listen === "test");
    assert.ok(testEvt, "Missing collection-level test script");
    const testCode = (testEvt.script?.exec || []).join("\n");
    assert.ok(testCode.includes("X-Webin-Trial-Remaining"), "Test script must inspect X-Webin-Trial-Remaining");
    assert.ok(testCode.includes(POLAR_PRO_URL), "Test script must include Polar $19/mo URL");

    // Verify total runnable requests >= 25
    const totalRequests = col.item.reduce(
      (sum, folder) => sum + (Array.isArray(folder.item) ? folder.item.length : 0),
      0
    );
    assert.ok(totalRequests >= 25, `Expected >=25 requests across 12 gateways, got ${totalRequests}`);
  });
});

