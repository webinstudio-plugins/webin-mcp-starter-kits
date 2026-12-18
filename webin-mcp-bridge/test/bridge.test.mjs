/**
 * Unit & Stdio Subprocess Tests for webin-mcp-bridge (Node.js 20+ zero dependencies)
 * Run: node --test test/bridge.test.mjs
 */

import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath } from "node:url";

import {
  API_BASE_URL,
  BRIDGE_VERSION,
  GATEWAYS,
  KEY_VALIDATE_URL,
  TOOL_SPECS,
  TOTAL_GATEWAYS,
  TOTAL_PAID_APIS,
  TRIAL_PROVISION_URL,
  UPGRADE_LINKS,
  getMcpToolsList,
} from "../src/catalog.mjs";
import { CredentialManager, maskApiKey, parseTrialExpiryMs } from "../src/credentials.mjs";
import { formatDemoReport, runLiveDemo } from "../src/demo.mjs";
import {
  SKILL_BLOCK_START,
  formatInstallReport,
  formatSkillInstallReport,
  installAgentSkill,
  installClientConfig,
  resolveClientConfigSpec,
} from "../src/installer.mjs";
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
  it("covers all 13 live gateways and 122 paid APIs with 20 read-only MCP tools", () => {
    assert.equal(TOTAL_GATEWAYS, 13);
    assert.equal(TOTAL_PAID_APIS, 122);

    const tools = getMcpToolsList();
    assert.ok(tools.length >= 20, `Expected >=20 tools, got ${tools.length}`);
    assert.equal(tools.length, 20);
    const toolNames = new Set(tools.map((t) => t.name));
    assert.ok(toolNames.has("webin_due_diligence_dossier"));
    assert.ok(toolNames.has("webin_pre_deploy_safety_check"));
    assert.ok(toolNames.has("webin_sec_13f_qoq_diff"));
    assert.ok(toolNames.has("webin_sec_form4_insider_buys"));
    assert.ok(toolNames.has("webin_security_headers_compat"));
    assert.ok(toolNames.has("webin_security_headers_batch"));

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
    assert.equal(API_BASE_URL, "https://api.webinstudio.co.kr");
    assert.equal(TRIAL_PROVISION_URL, "https://api.webinstudio.co.kr/v1/trial-key");
    assert.equal(KEY_VALIDATE_URL, "https://api.webinstudio.co.kr/v1/status/ai-failover");
    assert.equal(UPGRADE_LINKS.x402Manifest, "https://api.webinstudio.co.kr/.well-known/x402.json");
    for (const [gwKey, gw] of Object.entries(GATEWAYS)) {
      assert.equal(gw.baseUrl, "https://api.webinstudio.co.kr", `Gateway "${gwKey}" must route through custom domain`);
      assert.ok(!gw.baseUrl.includes("workers.dev"));
    }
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
    assert.equal(
      cve.resolveRoute({ mode: "repo_sbom_audit", packages: ["npm:lodash@4.17.20"] }).path,
      "/v1/vuln/sbom-batch"
    );
    assert.equal(
      cve.resolveRoute({ packages: ["PyPI:urllib3@1.26.4"] }).path,
      "/v1/vuln/sbom-batch"
    );

    const x402 = TOOL_SPECS.find((t) => t.name === "webin_saas_ai_market_intel");
    const saasRoute = x402.resolveRoute({
      vendor: "Linear",
      pricingUrl: "https://linear.app/pricing",
    });
    assert.equal(saasRoute.path, "/v1/saas-pricing");
    assert.equal(saasRoute.body.targets[0].pricingUrl, "https://linear.app/pricing");

    const statusTool = TOOL_SPECS.find((t) => t.name === "webin_cloud_status_radar");
    assert.ok(statusTool, "Missing webin_cloud_status_radar tool");
    assert.equal(statusTool.resolveRoute({}).path, "/v1/status/ai-failover");
    assert.equal(statusTool.resolveRoute({ vendor: "openai" }).path, "/v1/status/vendor");
    assert.equal(statusTool.resolveRoute({ vendors: "openai,anthropic" }).path, "/v1/status/stack-health");
    assert.equal(statusTool.resolveRoute({ category: "ai" }).path, "/v1/status/incidents-feed");
    assert.equal(statusTool.resolveRoute({ hours: 24 }).path, "/v1/status/internet-outages");
    assert.equal(statusTool.resolveRoute({ url: "https://stripe.com" }).path, "/v1/status/endpoint-probe");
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
      assert.equal(listResp.result.tools.length, 20);

      const statusResp = await srv.handleMessage({
        jsonrpc: "2.0",
        id: 4,
        method: "tools/call",
        params: { name: "webin_account_status", arguments: {} },
      });
      assert.equal(statusResp.result.isError, false);
      const parsedStatus = JSON.parse(statusResp.result.content[0].text);
      assert.equal(parsedStatus.bridge.totalGateways, 13);
      assert.equal(parsedStatus.bridge.totalPaidApis, 122);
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
          assert.equal(init.headers["X-API-Key"], trialKey);
          assert.equal(
            url,
            "https://api.webinstudio.co.kr/v1/vuln/cve-triage"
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
    assert.equal(lines[0].result.serverInfo.version, "1.4.0");
    assert.equal(lines[1].id, 2);
    assert.deepEqual(lines[1].result, {});
    assert.equal(lines[2].id, 3);
    assert.equal(lines[2].result.tools.length, 20);
    assert.equal(stderr.trim(), "");
  });
});

describe("v1.4.0 Custom Domain (api.webinstudio.co.kr), IDE Auto-Installer, Live Demo, Composite Tools, Skills, --set-key & --suite", () => {
  it("bumps version to 1.4.0 consistently across catalog, package.json, pyproject.toml & CLI", () => {
    assert.equal(BRIDGE_VERSION, "1.4.0");
    const pkg = JSON.parse(
      fs.readFileSync(path.resolve(__dirname, "..", "package.json"), "utf8")
    );
    assert.equal(pkg.version, "1.4.0");
    const pyproj = fs.readFileSync(
      path.resolve(__dirname, "..", "pyproject.toml"),
      "utf8"
    );
    assert.ok(pyproj.includes('version = "1.4.0"'));

    const cli = spawnSync(process.execPath, [BIN_PATH, "--version"], {
      encoding: "utf8",
      timeout: 10_000,
    });
    assert.equal(cli.status, 0);
    assert.ok(cli.stdout.includes("webin-mcp 1.4.0"));
  });

  it("supports --install <client> --dry-run across claude (mac/win/linux), cursor, windsurf, vscode", async () => {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "webin-install-dry-"));
    try {
      const homeDir = path.join(tmpDir, "home");
      const cwd = path.join(tmpDir, "project");
      fs.mkdirSync(homeDir, { recursive: true });
      fs.mkdirSync(cwd, { recursive: true });

      const mac = resolveClientConfigSpec("claude", {
        platform: "darwin",
        homeDir,
        cwd,
      });
      assert.ok(
        mac.configPath.endsWith(
          path.join("Application Support", "Claude", "claude_desktop_config.json")
        )
      );
      const win = resolveClientConfigSpec("claude", {
        platform: "win32",
        env: { APPDATA: path.join(tmpDir, "Roaming") },
        homeDir,
        cwd,
      });
      assert.ok(
        win.configPath.endsWith(
          path.join("Roaming", "Claude", "claude_desktop_config.json")
        )
      );
      const lin = resolveClientConfigSpec("claude", {
        platform: "linux",
        env: { XDG_CONFIG_HOME: path.join(tmpDir, "xdg") },
        homeDir,
        cwd,
      });
      assert.ok(
        lin.configPath.endsWith(
          path.join("xdg", "Claude", "claude_desktop_config.json")
        )
      );

      for (const [client, rootKey] of [
        ["claude", "mcpServers"],
        ["cursor", "mcpServers"],
        ["windsurf", "mcpServers"],
        ["vscode", "servers"],
      ]) {
        const res = await installClientConfig({
          client,
          dryRun: true,
          homeDir,
          cwd,
          env: {},
          credentialsPath: path.join(tmpDir, "creds.json"),
        });
        assert.equal(res.ok, true);
        assert.equal(res.dryRun, true);
        assert.equal(res.rootKey, rootKey);
        assert.equal(res.serverName, "webin-studio");
        assert.equal(res.serverEntry.command, "uvx");
        assert.deepEqual(res.serverEntry.args, ["webin-mcp"]);
        if (client === "vscode") assert.equal(res.serverEntry.type, "stdio");
        assert.equal(fs.existsSync(res.configPath), false, "dry-run must not write disk");
        const report = formatInstallReport(res);
        assert.ok(report.includes("DRY RUN"));
        assert.ok(report.includes(POLAR_PRO_URL));
      }

      const cliDry = spawnSync(
        process.execPath,
        [BIN_PATH, "--install", "cursor", "--dry-run", "--json"],
        { encoding: "utf8", timeout: 10_000 }
      );
      assert.equal(cliDry.status, 0);
      const parsed = JSON.parse(cliDry.stdout);
      assert.equal(parsed.ok, true);
      assert.equal(parsed.dryRun, true);
      assert.equal(parsed.client, "cursor");
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });

  it("merges real temp-dir JSON non-destructively, preserves existing servers, creates .bak & provisions trial", async () => {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "webin-install-merge-"));
    try {
      const homeDir = path.join(tmpDir, "home");
      const credPath = path.join(tmpDir, "credentials.json");
      const windsurfCfg = path.join(
        homeDir,
        ".codeium",
        "windsurf",
        "mcp_config.json"
      );
      fs.mkdirSync(path.dirname(windsurfCfg), { recursive: true });

      const originalObj = {
        customSetting: true,
        mcpServers: {
          filesystem: { command: "npx", args: ["-y", "mcp-fs"] },
          postgres: { command: "uvx", args: ["mcp-server-postgres"] },
        },
      };
      const originalRaw = JSON.stringify(originalObj, null, 2) + "\n";
      fs.writeFileSync(windsurfCfg, originalRaw, "utf8");

      const futureSec = Math.floor(Date.now() / 1000) + 86400;
      const fakeKey = `WEBIN_TRIAL_${futureSec}_feedbeef_0123456789abcdef`;
      let mintCount = 0;

      const res = await installClientConfig({
        client: "windsurf",
        dryRun: false,
        homeDir,
        env: {},
        credentialsPath: credPath,
        fetchImpl: async (url) => {
          mintCount += 1;
          assert.equal(url, TRIAL_PROVISION_URL);
          return makeFakeResponse({ ok: true, apiKey: fakeKey, callsIncluded: 25 });
        },
      });

      assert.equal(res.ok, true);
      assert.equal(mintCount, 1);
      assert.equal(res.auth.status, "auto_provisioned_trial_key");
      assert.deepEqual(new Set(res.preservedServers), new Set(["filesystem", "postgres"]));
      assert.ok(fs.existsSync(credPath), "Expected auto-provisioned credentials.json");

      const bakPath = `${windsurfCfg}.bak`;
      assert.ok(fs.existsSync(bakPath), "Expected .bak backup file");
      assert.equal(fs.readFileSync(bakPath, "utf8"), originalRaw);

      const merged = JSON.parse(fs.readFileSync(windsurfCfg, "utf8"));
      assert.equal(merged.customSetting, true);
      assert.deepEqual(merged.mcpServers.filesystem, originalObj.mcpServers.filesystem);
      assert.deepEqual(merged.mcpServers.postgres, originalObj.mcpServers.postgres);
      assert.deepEqual(merged.mcpServers["webin-studio"], {
        command: "uvx",
        args: ["webin-mcp"],
      });

      const report = formatInstallReport(res);
      assert.ok(report.includes("INSTALLED"));
      assert.ok(report.includes(".bak"));
      assert.ok(report.includes(POLAR_PRO_URL));
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });

  it("runs --demo across 3 gateways (trial path + automatic 429 preview fallback)", async () => {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "webin-demo-test-"));
    try {
      const credPath = path.join(tmpDir, "credentials.json");
      const futureSec = Math.floor(Date.now() / 1000) + 86400;
      const fakeKey = `WEBIN_TRIAL_${futureSec}_11223344_0123456789abcdef`;

      const demoRes = await runLiveDemo({
        env: {},
        credentialsPath: credPath,
        fetchImpl: async (url) => {
          if (url.includes("/v1/trial-key")) {
            return makeFakeResponse({ ok: true, apiKey: fakeKey, callsIncluded: 25 });
          }
          if (url.includes("/v1/sec/13f-holdings")) {
            return makeFakeResponse(
              {
                ok: true,
                managerName: "BERKSHIRE HATHAWAY INC",
                totalPortfolioValueUsd: 304196581325,
                totalUniquePositions: 30,
                reportDate: "2026-09-30",
                holdings: [{ issuer: "APPLE INC" }],
              },
              { headers: { "x-webin-trial-remaining": "24" } }
            );
          }
          if (url.includes("/v1/asm/tech-stack")) {
            return makeFakeResponse(
              {
                ok: true,
                domain: "stripe.com",
                techCount: 14,
                technologies: [{ name: "Stripe" }, { name: "Cloudflare" }],
              },
              { headers: { "x-webin-trial-remaining": "23" } }
            );
          }
          if (url.includes("/v1/geo/supply-chain-risk")) {
            return makeFakeResponse(
              {
                ok: true,
                location: { name: "Busan", countryCode: "KR" },
                disruptionScore: 4,
                disruptionTier: "LOW",
              },
              { headers: { "x-webin-trial-remaining": "22" } }
            );
          }
          throw new Error(`Unexpected URL: ${url}`);
        },
      });

      assert.equal(demoRes.ok, true);
      assert.equal(demoRes.passedCount, 3);
      const report = formatDemoReport(demoRes);
      assert.ok(report.includes("BERKSHIRE HATHAWAY INC"));
      assert.ok(report.includes("$304.20B"));
      assert.ok(report.includes("stripe.com"));
      assert.ok(report.includes("Busan, KR"));
      assert.ok(report.includes("uvx webin-mcp --install claude"));
      assert.ok(report.includes(POLAR_PRO_URL));

      // Verify preview fallback when trial provisioning returns HTTP 429
      const fallbackRes = await runLiveDemo({
        env: {},
        credentialsPath: path.join(tmpDir, "fallback-creds.json"),
        fetchImpl: async (url) => {
          if (url.includes("/v1/trial-key")) {
            return makeFakeResponse(
              { ok: false, code: "trial_ip_limit_reached" },
              { status: 429 }
            );
          }
          if (url.includes("/v1/preview/sec/13f-holdings")) {
            return makeFakeResponse({
              preview: true,
              data: { ok: true, managerName: "BERKSHIRE HATHAWAY INC", totalUniquePositions: 30 },
            });
          }
          if (url.includes("/v1/preview/asm/tech-stack")) {
            return makeFakeResponse({
              preview: true,
              data: { ok: true, domain: "stripe.com", technologies: [{ name: "Stripe" }] },
            });
          }
          if (url.includes("/v1/preview/geo/supply-chain-risk")) {
            return makeFakeResponse({
              preview: true,
              data: {
                ok: true,
                location: { name: "Busan", countryCode: "KR" },
                disruptionScore: 4,
                disruptionTier: "LOW",
              },
            });
          }
          throw new Error(`Unexpected URL in fallback: ${url}`);
        },
      });
      assert.equal(fallbackRes.ok, true);
      assert.equal(fallbackRes.auth.mode, "free_preview_fallback");
      assert.ok(fallbackRes.calls.every((c) => c.mode === "preview"));
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });

  it("executes composite webin_due_diligence_dossier & webin_pre_deploy_safety_check (GO / WARN / BLOCK)", async () => {
    const { dir, file } = makeTempCredPath();
    try {
      const futureSec = Math.floor(Date.now() / 1000) + 86400;
      const trialKey = `WEBIN_TRIAL_${futureSec}_1234abcd_0123456789abcdef`;
      const called = [];

      const dossierSrv = new WebinMcpBridgeServer({
        env: { WEBIN_API_KEY: trialKey },
        credentialsPath: file,
        fetchImpl: async (url) => {
          called.push(url);
          if (url.includes("/v1/sec/financials")) {
            return makeFakeResponse(
              {
                ok: true,
                ticker: "NVDA",
                cik: "0001045810",
                companyName: "NVIDIA CORP",
                latest: { form: "10-K", periodEnd: "2026-01-25", revenueUsd: 215938000000, netIncomeUsd: 120067000000 },
              },
              { headers: { "x-webin-trial-remaining": "20" } }
            );
          }
          if (url.includes("/v1/kyb/screen-entity")) {
            return makeFakeResponse(
              {
                ok: true,
                verdict: "CLEAR",
                riskScore: 0,
                subject: { resolvedLegalName: "NVIDIA CORPORATION", lei: "549300S4KLFTLO7GSQ80" },
                sanctionsScreening: { matchCount: 0 },
              },
              { headers: { "x-webin-trial-remaining": "19" } }
            );
          }
          if (url.includes("/v1/asm/site-dossier")) {
            return makeFakeResponse(
              {
                ok: true,
                domain: "nvidia.com",
                postureScore: 70,
                postureGrade: "B",
                attackSurfaceRiskTier: "LOW",
                techStackSummary: { techCount: 4, technologies: [{ name: "Cloudflare" }] },
              },
              { headers: { "x-webin-trial-remaining": "18" } }
            );
          }
          if (url.includes("/v1/net/domain-risk-triage")) {
            return makeFakeResponse(
              {
                ok: true,
                domain: "nvidia.com",
                trustVerdict: "ESTABLISHED_TRUSTED",
                riskScore: 0,
                emailAuth: { grade: "A" },
              },
              { headers: { "x-webin-trial-remaining": "17" } }
            );
          }
          throw new Error(`Unexpected URL: ${url}`);
        },
      });

      const dResp = await dossierSrv.executeToolCall("webin_due_diligence_dossier", {
        ticker: "NVDA",
        domain: "nvidia.com",
      });
      assert.equal(dResp.isError, false);
      assert.equal(called.length, 4);
      const dData = JSON.parse(dResp.content[0].text);
      assert.equal(dData.overallVerdict, "LOW_RISK");
      assert.equal(dData.efficiency.gatewaysFused, 4);
      assert.ok(dData.executiveSummary.includes("$215.94B"));

      // Pre-deploy BLOCK on active CISA KEV + WARN on OpenAI MINOR_OUTAGE
      const preSrv = new WebinMcpBridgeServer({
        env: { WEBIN_API_KEY: trialKey },
        credentialsPath: file,
        fetchImpl: async (url) => {
          if (url.includes("/v1/status/stack-health")) {
            return makeFakeResponse(
              {
                ok: true,
                availabilityScore: 92,
                blastRadiusTier: "AMBER",
                healthyCount: 4,
                totalChecked: 6,
                affectedVendors: [{ slug: "openai", statusVerdict: "MINOR_OUTAGE" }],
                vendors: [
                  { slug: "openai", statusVerdict: "MINOR_OUTAGE" },
                  { slug: "anthropic", statusVerdict: "HEALTHY" },
                ],
              },
              { headers: { "x-webin-trial-remaining": "15" } }
            );
          }
          if (url.includes("/v1/vuln/cve-triage")) {
            return makeFakeResponse(
              {
                ok: true,
                cveId: "CVE-2021-44228",
                inCisaKev: true,
                priorityTier: "P0_ACTIVE_KEV",
                cvss: { score: 10.0 },
              },
              { headers: { "x-webin-trial-remaining": "14" } }
            );
          }
          if (url.includes("/v1/oss/openssf-scorecard")) {
            return makeFakeResponse(
              { ok: true, repo: "github.com/expressjs/express", score: 8.9, postureGrade: "A" },
              { headers: { "x-webin-trial-remaining": "13" } }
            );
          }
          throw new Error(`Unexpected pre-deploy URL: ${url}`);
        },
      });

      const preResp = await preSrv.executeToolCall("webin_pre_deploy_safety_check", {
        vendors: "openai,anthropic,cloudflare",
        preferred_llm: "openai",
        cves: ["CVE-2021-44228"],
        repo: "github.com/expressjs/express",
      });
      assert.equal(preResp.isError, false);
      const preData = JSON.parse(preResp.content[0].text);
      assert.equal(preData.verdict, "BLOCK");
      assert.equal(preData.recommendedLlmProvider, "anthropic");
      assert.ok(preData.blockers.some((b) => b.includes("CVE-2021-44228")));
      assert.equal(preData.efficiency.gatewaysFused, 3);
    } finally {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  });

  it("installs AI-agent skills (--install-skill claude|cursor|codex|all) non-destructively & adds hint in --install", async () => {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "webin-skill-test-"));
    try {
      const cwd = path.join(tmpDir, "repo");
      const homeDir = path.join(tmpDir, "home");
      fs.mkdirSync(cwd, { recursive: true });
      fs.mkdirSync(homeDir, { recursive: true });

      const dry = installAgentSkill({ client: "all", dryRun: true, cwd, homeDir });
      assert.equal(dry.ok, true);
      assert.equal(dry.installed.length, 3);
      assert.equal(fs.existsSync(path.join(cwd, ".cursor", "rules", "webin-intelligence.mdc")), false);
      assert.ok(formatSkillInstallReport(dry).includes("DRY RUN"));

      const agentsPath = path.join(cwd, "AGENTS.md");
      fs.writeFileSync(agentsPath, "# Custom Rules\n- Always run npm test.\n", "utf8");

      const real = installAgentSkill({ client: "all", dryRun: false, cwd, homeDir });
      assert.equal(real.ok, true);
      assert.ok(fs.existsSync(path.join(cwd, ".claude", "skills", "webin-intelligence", "SKILL.md")));
      assert.ok(fs.existsSync(path.join(cwd, ".cursor", "rules", "webin-intelligence.mdc")));
      assert.ok(fs.existsSync(`${agentsPath}.bak`));
      const mergedAgents = fs.readFileSync(agentsPath, "utf8");
      assert.ok(mergedAgents.includes("# Custom Rules"));
      assert.ok(mergedAgents.includes(SKILL_BLOCK_START));

      const second = installAgentSkill({ client: "codex", dryRun: false, cwd, homeDir });
      assert.equal(second.installed[0].action, "updated_managed_block");
      const mergedAgain = fs.readFileSync(agentsPath, "utf8");
      assert.equal(mergedAgain.split(SKILL_BLOCK_START).length - 1, 1);

      const inst = await installClientConfig({ client: "claude", dryRun: true, cwd, homeDir, env: {} });
      assert.equal(inst.skillInstallHint, "uvx webin-mcp --install-skill claude");
      assert.ok(formatInstallReport(inst).includes("--install-skill claude"));

      const cli = spawnSync(
        process.execPath,
        [BIN_PATH, "--install-skill", "cursor", "--dry-run", "--json"],
        { encoding: "utf8", timeout: 10_000 }
      );
      assert.equal(cli.status, 0);
      const parsed = JSON.parse(cli.stdout);
      assert.equal(parsed.ok, true);
      assert.equal(parsed.target, "cursor");
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });

  it("supports --set-key validation/saving (saved_pro_key) and --suite devsecops|fintech|all filtering", async () => {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "webin-v131-"));
    try {
      const credPath = path.join(tmpDir, "credentials.json");
      const mockFetch = async (url, init = {}) => {
        if (String(url).includes("/v1/status/ai-failover")) {
          if (init.headers?.["X-Webin-Api-Key"] === "WEBIN_PRO_NODE_123456") {
            return new Response(JSON.stringify({ ok: true }), {
              status: 200,
              headers: { "x-webin-auth-mode": "polar-api-key" },
            });
          }
          return new Response(JSON.stringify({ ok: false }), { status: 402 });
        }
        throw new Error(`Unexpected fetch: ${url}`);
      };

      const mgr = new CredentialManager({ env: {}, credentialsPath: credPath, fetchImpl: mockFetch });
      const bad = await mgr.setApiKey(" 'BAD' ");
      assert.equal(bad.ok, false);
      assert.equal(fs.existsSync(credPath), false);

      const good = await mgr.setApiKey('  "WEBIN_PRO_NODE_123456"  ');
      assert.equal(good.ok, true);
      assert.equal(good.authSource, "saved_pro_key");
      assert.equal(fs.existsSync(credPath), true);

      const resolved = await mgr.resolveApiKey();
      assert.equal(resolved.ok, true);
      assert.equal(resolved.apiKey, "WEBIN_PRO_NODE_123456");
      assert.equal(resolved.authSource, "saved_pro_key");
      assert.equal(resolved.isTrial, false);

      // Suite filtering
      const devSrv = new WebinMcpBridgeServer({ suite: "devsecops" });
      const devList = await devSrv.handleMessage({ jsonrpc: "2.0", id: 1, method: "tools/list" });
      assert.equal(devList.result.tools.length, 8);
      assert.equal(devList.result.tools[0].name, "webin_pre_deploy_safety_check");
      assert.ok(devList.result.tools.some((t) => t.name === "webin_security_headers_compat"));
      assert.ok(devList.result.tools.some((t) => t.name === "webin_security_headers_batch"));

      const finSrv = new WebinMcpBridgeServer({ suite: "fintech" });
      const finList = await finSrv.handleMessage({ jsonrpc: "2.0", id: 2, method: "tools/list" });
      assert.equal(finList.result.tools.length, 8);
      assert.equal(finList.result.tools[0].name, "webin_due_diligence_dossier");
      assert.ok(finList.result.tools.some((t) => t.name === "webin_sec_13f_qoq_diff"));
      assert.ok(finList.result.tools.some((t) => t.name === "webin_sec_form4_insider_buys"));

      // Verify 4 new flagship route resolvers
      assert.deepEqual(
        TOOL_SPECS.find((t) => t.name === "webin_sec_13f_qoq_diff").resolveRoute({}),
        { path: "/v1/sec/13f-qoq-diff", body: { cik: "0001067983" } }
      );
      assert.deepEqual(
        TOOL_SPECS.find((t) => t.name === "webin_sec_form4_insider_buys").resolveRoute({ ticker: "INTC" }),
        { path: "/v1/sec/form4-insider-buys-feed", body: { ticker: "INTC", minUsd: 250000 } }
      );
      assert.deepEqual(
        TOOL_SPECS.find((t) => t.name === "webin_security_headers_compat").resolveRoute({ domain: "stripe.com" }),
        { path: "/v1/security-headers-compat", body: { url: "https://stripe.com" } }
      );
      assert.deepEqual(
        TOOL_SPECS.find((t) => t.name === "webin_security_headers_batch").resolveRoute({
          urls: ["https://stripe.com", "https://github.com"],
          minGrade: "a",
        }),
        {
          path: "/v1/security-headers-batch",
          body: { urls: ["https://stripe.com", "https://github.com"], minGrade: "A" },
        }
      );

      const cliInst = spawnSync(
        process.execPath,
        [BIN_PATH, "--install", "claude", "--suite", "devsecops", "--dry-run", "--json"],
        { encoding: "utf8", timeout: 10_000 }
      );
      assert.equal(cliInst.status, 0);
      const parsedInst = JSON.parse(cliInst.stdout);
      assert.deepEqual(parsedInst.serverEntry, {
        command: "uvx",
        args: ["webin-mcp", "--suite", "devsecops"],
      });
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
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
    assert.ok(Array.isArray(col.item) && col.item.length >= 14, "Expected >=14 folders (00 + 13 gateways)");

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

