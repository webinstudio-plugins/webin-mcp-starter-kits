#!/usr/bin/env node
/**
 * Example 02 — Live MCP AI Security Guardrail Middleware (<1ms Edge Firewall)
 * ===========================================================================
 * Zero external dependencies (pure Node 20+ built-in fetch).
 *
 * Connects directly over Streamable HTTP JSON-RPC 2.0 (`POST /mcp`) to Webin Studio's
 * live MCP gateway, discovers all 19 Grade-A MCP tools via `tools/list`, and calls
 * the FREE `webin_free_sample` tool for:
 *   1) `prompt-injection-scan`  (Prompt Injection, BiDi Trojan Source & Unicode Tag Firewall)
 *   2) `pii-secret-redact`      (38+ API Secret & PII Redactor)
 *
 * Also demonstrates a production-ready middleware wrapper and links Webin Studio's
 * 100%-offline browser scanner + $49 3-in-1 VS Code/Cursor Security Pro Bundle.
 *
 * Run:
 *   node examples/02_ai_security_guardrail_middleware.mjs
 *
 * Optional: point at MCPize directly:
 *   WEBIN_MCP_URL=https://webin-intelligence-security-suite.mcpize.run/mcp node examples/02_ai_security_guardrail_middleware.mjs
 */

const MCP_URL =
  process.env.WEBIN_MCP_URL ||
  "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/mcp";
const OFFLINE_SCANNER_URL =
  "https://webinstudio-plugins.github.io/webin-studio-products/scanner.html";
const PRO_BUNDLE_CHECKOUT_URL =
  "https://buy.polar.sh/polar_cl_wFPg8AlTCi75rNNyMqmluSwyBOwpLeiTmMN6o0oCPlp";
const MCPIZE_URL =
  "https://mcpize.com/mcp/webin-intelligence-security-suite";

class StreamableMcpClient {
  constructor(url, apiKey = process.env.MCPIZE_API_KEY) {
    this.url = url;
    this.apiKey = apiKey;
    this.sessionId = null;
    this.nextId = 1;
  }

  async rpc(method, params = {}) {
    const headers = {
      "Content-Type": "application/json",
      Accept: "application/json, text/event-stream",
    };
    if (this.apiKey) headers.Authorization = `Bearer ${this.apiKey}`;
    if (this.sessionId) headers["mcp-session-id"] = this.sessionId;

    const res = await fetch(this.url, {
      method: "POST",
      headers,
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: this.nextId++,
        method,
        params,
      }),
    });

    const sid = res.headers.get("mcp-session-id");
    if (sid) this.sessionId = sid;

    if (!res.ok) {
      throw new Error(`MCP ${method} failed with HTTP ${res.status}`);
    }
    const json = await res.json();
    if (json.error) {
      throw new Error(`MCP JSON-RPC error (${json.error.code}): ${json.error.message}`);
    }
    return json.result;
  }
}

/**
 * Reference middleware decision helper showing how to gate untrusted user/tool
 * inputs with `<1ms` edge firewall verdicts before passing them to an LLM.
 */
function evaluateGuardrailPolicy(injectionReport, piiReport) {
  const blockedReasons = [];
  if (injectionReport.safe_for_llm === false || (injectionReport.risk_score ?? 0) >= 50) {
    blockedReasons.push(
      `Prompt-injection firewall blocked (grade=${injectionReport.grade}, risk_score=${injectionReport.risk_score}/100, findings=${injectionReport.finding_count})`
    );
  }
  if (piiReport.safeForLlm === false || (piiReport.findingCount ?? 0) > 0) {
    blockedReasons.push(
      `PII/Secret redactor flagged ${piiReport.findingCount} items (secrets=${piiReport.categorySummary?.secret ?? 0}, pii=${piiReport.categorySummary?.pii ?? 0})`
    );
  }
  return {
    action: blockedReasons.length > 0 ? "BLOCK_AND_REDACT" : "ALLOW",
    blockedReasons,
  };
}

async function main() {
  const client = new StreamableMcpClient(MCP_URL);

  // 1. MCP Handshake
  const init = await client.rpc("initialize", {
    protocolVersion: "2025-03-26",
    capabilities: {},
    clientInfo: { name: "webin-security-middleware-starter", version: "1.0.0" },
  });

  // 2. Discover Live Tools via tools/list
  const listResult = await client.rpc("tools/list", {});
  const tools = listResult.tools ?? [];
  if (tools.length === 0) {
    throw new Error("tools/list returned 0 tools");
  }

  // 3. Call FREE `webin_free_sample` for both AI Security Guardrails
  const [piRpc, piiRpc] = await Promise.all([
    client.rpc("tools/call", {
      name: "webin_free_sample",
      arguments: { dataset: "prompt-injection-scan" },
    }),
    client.rpc("tools/call", {
      name: "webin_free_sample",
      arguments: { dataset: "pii-secret-redact" },
    }),
  ]);

  const piPayload = JSON.parse(piRpc.content[0].text);
  const piiPayload = JSON.parse(piiRpc.content[0].text);
  const pi = piPayload.sample;
  const pii = piiPayload.sample;

  if (!pi?.ok || !pii?.ok) {
    throw new Error("Expected ok=true from both live security guardrail samples");
  }

  const decision = evaluateGuardrailPolicy(pi, pii);

  console.log("======================================================================");
  console.log(" Webin Studio — Live MCP AI Security Guardrail Middleware (<1ms Edge)");
  console.log("======================================================================");
  console.log(`MCP Server    : ${init.serverInfo?.name} v${init.serverInfo?.version}`);
  console.log(`Endpoint      : ${MCP_URL}`);
  console.log(`Tools Exposed : ${tools.length} Grade-A MCP tools`);
  console.log("");
  console.log("1) Prompt Injection & Invisible Unicode Tag Firewall (`prompt-injection-scan`):");
  console.log(
    `   Edge CPU Latency : ${pi.latencyMs}ms | Risk Score: ${pi.risk_score}/100 (Grade ${pi.grade}) | Safe: ${pi.safe_for_llm}`
  );
  console.log(
    `   Findings         : ${pi.finding_count} (${(pi.categories_triggered ?? []).join(", ")})`
  );
  if (Array.isArray(pi.hidden_unicode_payloads) && pi.hidden_unicode_payloads.length > 0) {
    console.log(`   Decoded Hidden Tag Payload: "${pi.hidden_unicode_payloads[0]}"`);
  }
  console.log("");
  console.log("2) PII & 38+ API Secret Redactor (`pii-secret-redact`):");
  console.log(
    `   Edge CPU Latency : ${pii.latencyMs}ms | Safe: ${pii.safeForLlm} | Findings: ${pii.findingCount} ` +
      `(secrets=${pii.categorySummary?.secret ?? 0}, pii=${pii.categorySummary?.pii ?? 0})`
  );
  if (typeof pii.redactedText === "string") {
    const lines = pii.redactedText.split("\n").map((l) => l.trim()).filter(Boolean);
    const redactedLine = lines.find((l) => l.includes("[REDACTED:")) ?? lines[0] ?? "";
    console.log(`   Redacted Sample  : ${redactedLine.slice(0, 110)}`);
  }
  console.log("");
  console.log(`Middleware Decision : ${decision.action}`);
  for (const r of decision.blockedReasons) {
    console.log(`   -> ${r}`);
  }

  console.log("");
  console.log("----------------------------------------------------------------------");
  console.log(" Production & Offline IDE Security Stack (Webin Studio)");
  console.log("----------------------------------------------------------------------");
  console.log(`• Free 100%-Offline Browser Config & Secret Scanner (0 bytes uploaded):`);
  console.log(`    ${OFFLINE_SCANNER_URL}`);
  console.log(`• $49 3-in-1 VS Code / Cursor / Windsurf AI Security Pro Bundle (Lifetime):`);
  console.log(`    MCP Guard + AgentRules Guard + AI Ignore Guard`);
  console.log(`    ${PRO_BUNDLE_CHECKOUT_URL}`);
  console.log(`• Live Edge Firewall MCP ($0 Free 50 calls/mo | $9/mo Stripe Pro | $0.005 x402 USDC):`);
  console.log(`    ${MCPIZE_URL}`);

  console.log("");
  console.log(
    JSON.stringify({
      ok: true,
      example: "02_ai_security_guardrail_middleware",
      toolsDiscovered: tools.length,
      promptInjectionRiskScore: pi.risk_score,
      promptInjectionGrade: pi.grade,
      piiFindingCount: pii.findingCount,
      middlewareDecision: decision.action,
    })
  );
}

main().catch((err) => {
  console.error("[ERROR]", err.message);
  process.exit(1);
});
