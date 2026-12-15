/**
 * Webin Studio Unified MCP Stdio JSON-RPC 2.0 Server (v1.2.0)
 *
 * Aggregates flagship commercial endpoints across all 13 live Cloudflare Workers
 * gateways (118 paid APIs) behind a single zero-signup stdio MCP bridge.
 */

import {
  BRIDGE_NAME,
  BRIDGE_VERSION,
  GATEWAYS,
  MCP_PROTOCOL_VERSION,
  TOOL_SPEC_MAP,
  TOTAL_GATEWAYS,
  TOTAL_PAID_APIS,
  UPGRADE_LINKS,
  USER_AGENT,
  getMcpToolsList,
} from "./catalog.mjs";
import {
  buildUpgradePayload,
  extractTrialRemaining,
  formatUpgradeBannerText,
  shouldAttachUpgradeHint,
} from "./conversion.mjs";
import { CredentialManager } from "./credentials.mjs";

export const SERVER_INSTRUCTIONS =
  `Webin Studio Unified All-Access MCP Bridge (${TOTAL_GATEWAYS} live Cloudflare Workers gateways, ${TOTAL_PAID_APIS} paid commercial APIs). ` +
  "Automatically provisions and caches a free 25-call cross-gateway trial key (WEBIN_TRIAL_...) on first call when WEBIN_API_KEY is not set. " +
  `Upgrade anytime to 10,000 calls/mo across all ${TOTAL_GATEWAYS} gateways via Polar.sh $19/mo All-Access Pro Key (${UPGRADE_LINKS.polarAllAccess19}).`;

export class WebinMcpBridgeServer {
  constructor({
    env = process.env,
    credentialsPath = null,
    credentialManager = null,
    fetchImpl = fetch,
    timeoutMs = 30_000,
    now = () => Date.now(),
  } = {}) {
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

  executeAccountStatus() {
    const status = this.credentials.inspectStatus();
    const result = {
      ok: true,
      bridge: {
        name: BRIDGE_NAME,
        version: BRIDGE_VERSION,
        totalGateways: TOTAL_GATEWAYS,
        totalPaidApis: TOTAL_PAID_APIS,
        toolsExposed: TOOL_SPEC_MAP.size,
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
          tools: getMcpToolsList(),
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
