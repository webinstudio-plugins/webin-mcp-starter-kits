#!/usr/bin/env node
/**
 * Webin Studio MCP Starter Kits — Automated Verification Suite
 * ============================================================
 * Zero external dependencies (Node 20+).
 *
 * Verifies:
 *   1. JSON syntax, schema shape, HTTPS URLs & zero hardcoded keys in all `configs/*.json`
 *   2. Python client config endpoints & env-var auth in `configs/openai_agents_mcp.py`
 *   3. Live execution of all 4 `examples/*.mjs` against real production endpoints (exit 0 + structured JSON ok=true)
 *   4. Live execution of Example 02 against MCPize Streamable HTTP (`webin-intelligence-security-suite.mcpize.run/mcp`)
 *   5. Live HTTP 200 health checks for gateway, MCPize storefront, offline browser scanner & Polar checkout
 *   6. Repository-wide secret & brand-isolation leak audit
 */

import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");

const ALLOWED_MCP_URLS = new Set([
  "https://webin-intelligence-security-suite.mcpize.run/mcp",
  "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/mcp",
]);

const LIVE_HTTP_URLS = [
  "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/",
  "https://mcpize.com/mcp/webin-intelligence-security-suite",
  "https://webinstudio-plugins.github.io/webin-studio-products/scanner.html",
  "https://buy.polar.sh/polar_cl_wFPg8AlTCi75rNNyMqmluSwyBOwpLeiTmMN6o0oCPlp",
];

let passed = 0;
let failed = 0;

async function runCheck(label, fn) {
  const t0 = Date.now();
  try {
    await fn();
    passed++;
    console.log(`PASS [${String(Date.now() - t0).padStart(4)}ms] ${label}`);
  } catch (err) {
    failed++;
    console.error(`FAIL [${String(Date.now() - t0).padStart(4)}ms] ${label}`);
    console.error(`     -> ${err.message}`);
  }
}

function walkFiles(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === ".git" || entry.name === "node_modules" || entry.name === "__pycache__") {
      continue;
    }
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walkFiles(full, out);
    } else {
      out.push(full);
    }
  }
  return out;
}

function parseLastJsonLine(stdout) {
  const lines = stdout
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);
  assert.ok(lines.length > 0, "Expected non-empty stdout");
  const last = lines[lines.length - 1];
  try {
    return JSON.parse(last);
  } catch (err) {
    throw new Error(`Last stdout line is not valid JSON: "${last}" (${err.message})`);
  }
}

async function main() {
  console.log("======================================================================");
  console.log(" Webin Studio MCP Starter Kits — Live Verification Suite");
  console.log("======================================================================");

  // 1. Validate all configs/*.json
  const jsonConfigs = [
    { file: "configs/claude_desktop_config.json", rootKey: "mcpServers", urlKey: "url" },
    { file: "configs/cursor_mcp.json", rootKey: "mcpServers", urlKey: "url" },
    { file: "configs/vscode_mcp.json", rootKey: "servers", urlKey: "url" },
    { file: "configs/windsurf_mcp.json", rootKey: "mcpServers", urlKey: "serverUrl" },
  ];

  for (const cfg of jsonConfigs) {
    await runCheck(`Config JSON & URLs: ${cfg.file}`, async () => {
      const raw = fs.readFileSync(path.join(REPO_ROOT, cfg.file), "utf8");
      const parsed = JSON.parse(raw);
      const servers = parsed[cfg.rootKey];
      assert.ok(servers && typeof servers === "object", `Missing "${cfg.rootKey}" object`);

      const names = Object.keys(servers);
      assert.ok(names.includes("webin-intelligence-security-suite"), "Missing MCPize server entry");
      assert.ok(names.includes("webin-x402-gateway"), "Missing x402 fallback server entry");

      for (const [name, entry] of Object.entries(servers)) {
        const endpoint = entry[cfg.urlKey];
        assert.equal(typeof endpoint, "string", `${name} missing ${cfg.urlKey}`);
        const u = new URL(endpoint);
        assert.equal(u.protocol, "https:", `${name} URL must use https`);
        assert.ok(
          ALLOWED_MCP_URLS.has(endpoint),
          `${name} URL "${endpoint}" is not an approved Webin production MCP endpoint`
        );
        if (entry.headers?.Authorization) {
          assert.ok(
            entry.headers.Authorization.includes("YOUR_MCPIZE_API_KEY") ||
              entry.headers.Authorization.includes("${input:mcpize_api_key}"),
            `${name} Authorization header must use a placeholder, never a live secret`
          );
        }
      }
    });
  }

  // 2. Validate Python starter config
  await runCheck("Python client config: configs/openai_agents_mcp.py", async () => {
    const py = fs.readFileSync(path.join(REPO_ROOT, "configs/openai_agents_mcp.py"), "utf8");
    for (const url of ALLOWED_MCP_URLS) {
      assert.ok(py.includes(url), `Python config missing live endpoint ${url}`);
    }
    assert.ok(py.includes('os.environ.get("MCPIZE_API_KEY"'), "Python config must read MCPIZE_API_KEY from env");
    assert.ok(py.includes("MCPServerStreamableHttp"), "Missing OpenAI Agents SDK snippet");
    assert.ok(py.includes("get_langgraph_mcp_config"), "Missing LangGraph snippet");
    assert.ok(py.includes("get_crewai_mcp_params"), "Missing CrewAI snippet");
  });

  // 3. Execute all 4 live Node examples against production endpoints
  const exampleSpecs = [
    {
      file: "examples/01_prediction_market_odds_tracker.mjs",
      verify: (summary) => {
        assert.equal(summary.ok, true);
        assert.ok(summary.marketCount >= 1, "Expected >=1 live prediction markets");
        assert.ok(Array.isArray(summary.venues) && summary.venues.length >= 1, "Expected matched venues");
      },
    },
    {
      file: "examples/02_ai_security_guardrail_middleware.mjs",
      verify: (summary) => {
        assert.equal(summary.ok, true);
        assert.ok(summary.toolsDiscovered >= 19, `Expected >=19 MCP tools, got ${summary.toolsDiscovered}`);
        assert.ok(summary.promptInjectionRiskScore >= 50, "Expected high risk score on malicious sample");
        assert.ok(summary.piiFindingCount >= 1, "Expected >=1 PII/secret findings");
        assert.equal(summary.middlewareDecision, "BLOCK_AND_REDACT");
      },
    },
    {
      file: "examples/03_korea_krx_stock_briefing.mjs",
      verify: (summary) => {
        assert.equal(summary.ok, true);
        assert.equal(summary.ticker, "005930");
        assert.ok(typeof summary.closePriceKrw === "number" && summary.closePriceKrw > 0, "Expected live KRW price");
        assert.ok(summary.disclosuresReturned >= 1, "Expected >=1 KRX/KOSCOM disclosures");
      },
    },
    {
      file: "examples/04_defi_token_risk_and_yield_agent.mjs",
      verify: (summary) => {
        assert.equal(summary.ok, true);
        assert.ok(
          typeof summary.tokenAddress === "string" && summary.tokenAddress.startsWith("0x"),
          "Expected EVM tokenAddress"
        );
        assert.ok(
          typeof summary.tokenVerdict === "string" && summary.tokenVerdict.length > 0,
          "Expected live token risk verdict"
        );
        assert.ok(summary.defiPoolsReturned >= 1, "Expected >=1 DeFi yield pools");
        assert.equal(summary.ensResolved, true, "Expected resolved ENS/Basename");
        assert.ok(summary.totalPipelinePriceUsd > 0 && summary.totalPipelinePriceUsd < 0.02);
      },
    },
  ];

  for (const spec of exampleSpecs) {
    await runCheck(`Live Example Run: ${spec.file}`, async () => {
      const fullPath = path.join(REPO_ROOT, spec.file);
      const result = spawnSync(process.execPath, [fullPath], {
        encoding: "utf8",
        timeout: 30000,
      });
      assert.equal(
        result.status,
        0,
        `Exited with code ${result.status}. stderr: ${(result.stderr || "").trim()}`
      );
      const summary = parseLastJsonLine(result.stdout);
      spec.verify(summary);
    });
  }

  // 4. Live MCPize Streamable HTTP endpoint smoke check via Example 02
  await runCheck("Live MCPize Streamable HTTP Endpoint (webin-intelligence-security-suite.mcpize.run/mcp)", async () => {
    const fullPath = path.join(REPO_ROOT, "examples/02_ai_security_guardrail_middleware.mjs");
    const result = spawnSync(process.execPath, [fullPath], {
      encoding: "utf8",
      timeout: 30000,
      env: {
        ...process.env,
        WEBIN_MCP_URL: "https://webin-intelligence-security-suite.mcpize.run/mcp",
      },
    });
    assert.equal(
      result.status,
      0,
      `MCPize run exited with ${result.status}. stderr: ${(result.stderr || "").trim()}`
    );
    const summary = parseLastJsonLine(result.stdout);
    assert.equal(summary.ok, true);
    assert.ok(summary.toolsDiscovered >= 19, "Expected >=19 MCP tools from MCPize");
  });

  // 5. Verify all public storefront / gateway / scanner / checkout URLs return HTTP 200
  for (const url of LIVE_HTTP_URLS) {
    await runCheck(`HTTP 200 Reachability: ${url}`, async () => {
      const res = await fetch(url, { redirect: "follow" });
      assert.equal(res.status, 200, `Expected HTTP 200, got ${res.status}`);
      const text = await res.text();
      assert.ok(text.length > 100, `Response body unexpectedly short (${text.length} bytes)`);
    });
  }

  // 6. Secret & brand-isolation leak audit across all repository files
  await runCheck("Zero Leaked Secrets & Brand Isolation Audit", async () => {
    const blockedBrandEn = ["chron", "icle", "media"].join("");
    const blockedBrandSpaced = ["chron", "icle ", "media"].join("");
    const blockedBrandKo = String.fromCharCode(0xd06c, 0xb85c, 0xb2c8, 0xd074, 0xbbf8, 0xb514, 0xc5b4);
    const blockedBizReg = ["198", "21", "02538"].join("-");

    const secretPatterns = [
      { name: "Stripe live key", re: /\bsk_live_[0-9a-zA-Z]{16,}\b/ },
      { name: "GitHub PAT", re: /\b(?:ghp|gho|ghu|ghs|ghr)_[0-9A-Za-z]{20,}\b/ },
      { name: "AWS Access Key", re: /\bAKIA[0-9A-Z]{16}\b/ },
      { name: "Private key block", re: /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/ },
      { name: "Slack token", re: /\bxox[baprs]-[0-9A-Za-z-]{10,}\b/ },
    ];

    const files = walkFiles(REPO_ROOT);
    assert.ok(files.length >= 10, `Expected >=10 repo files, scanned ${files.length}`);

    for (const file of files) {
      const rel = path.relative(REPO_ROOT, file);
      const content = fs.readFileSync(file, "utf8");
      const lower = content.toLowerCase();

      assert.ok(!lower.includes(blockedBrandEn), `Brand isolation violation in ${rel}`);
      assert.ok(!lower.includes(blockedBrandSpaced), `Brand isolation violation in ${rel}`);
      assert.ok(!content.includes(blockedBrandKo), `Korean brand isolation violation in ${rel}`);
      assert.ok(!content.includes(blockedBizReg), `Business reg isolation violation in ${rel}`);

      for (const pat of secretPatterns) {
        assert.ok(!pat.re.test(content), `Potential secret (${pat.name}) detected in ${rel}`);
      }
    }
  });

  console.log("======================================================================");
  console.log(` Results: ${passed} passed, ${failed} failed`);
  console.log("======================================================================");
  if (failed > 0) {
    process.exit(1);
  }
}

main().catch((err) => {
  console.error("[FATAL]", err);
  process.exit(1);
});
