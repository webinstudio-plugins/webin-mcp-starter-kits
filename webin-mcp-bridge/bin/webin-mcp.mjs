#!/usr/bin/env node
/**
 * webin-mcp CLI — Unified All-Access MCP Stdio Bridge for Webin Studio
 * (12 Live Cloudflare Workers Edge Gateways · 112 Paid Commercial APIs)
 *
 * Usage:
 *   npx -y webin-mcp                 # Run MCP stdio JSON-RPC 2.0 server
 *   npx -y webin-mcp --list-tools    # Print all 13 MCP tools
 *   npx -y webin-mcp --status        # Inspect active key / trial quota
 *   npx -y webin-mcp --provision-trial # Provision & cache a free 25-call trial key
 */

import {
  BRIDGE_NAME,
  BRIDGE_VERSION,
  TOTAL_GATEWAYS,
  TOTAL_PAID_APIS,
  UPGRADE_LINKS,
  getMcpToolsList,
} from "../src/catalog.mjs";
import { CredentialManager, maskApiKey } from "../src/credentials.mjs";
import { WebinMcpBridgeServer, startStdioTransport } from "../src/server.mjs";

function printHelp() {
  console.log(`${BRIDGE_NAME} v${BRIDGE_VERSION} — Webin Studio Unified All-Access MCP Bridge
Aggregates ${TOTAL_GATEWAYS} live Cloudflare Workers edge gateways (${TOTAL_PAID_APIS} paid APIs) into 1 zero-signup MCP server.

USAGE
  webin-mcp                     Start MCP stdio JSON-RPC 2.0 server (for Claude, Cursor, Windsurf, Cline)
  webin-mcp --list-tools        List all ${getMcpToolsList().length} flagship composite MCP tools
  webin-mcp --status            Show active API key source, cached trial quota & upgrade links
  webin-mcp --provision-trial   Mint & cache a free 25-call cross-gateway trial key (no credit card)
  webin-mcp --version           Print version
  webin-mcp --help              Show this help message

AUTH & AUTO-TRIAL (ZERO SIGNUP FRICTION)
  1. If WEBIN_API_KEY is set, uses it directly across all ${TOTAL_GATEWAYS} gateways.
  2. Otherwise checks ~/.webin-mcp/credentials.json for a cached WEBIN_TRIAL_... key.
  3. Otherwise automatically mints a real 25-call free trial key via POST /v1/trial-key.

UPGRADE TO UNLIMITED PRODUCTION ACCESS
  • Polar.sh $19/mo All-Access Pro Key (12 gateways · 112 APIs · 10,000 calls/mo):
    ${UPGRADE_LINKS.polarAllAccess19}
  • RapidAPI Hub: ${UPGRADE_LINKS.rapidApiHub}
  • MCPize Storefront: ${UPGRADE_LINKS.mcpize}
  • Base Mainnet USDC x402: ${UPGRADE_LINKS.x402Network}
`);
}

async function main() {
  const args = process.argv.slice(2);

  if (args.includes("--version") || args.includes("-v")) {
    console.log(`${BRIDGE_NAME} ${BRIDGE_VERSION}`);
    return;
  }

  if (args.includes("--help") || args.includes("-h")) {
    printHelp();
    return;
  }

  if (args.includes("--list-tools")) {
    const tools = getMcpToolsList();
    for (const tool of tools) {
      console.log(`- ${tool.name}: ${tool.title}`);
    }
    return;
  }

  if (args.includes("--status")) {
    const server = new WebinMcpBridgeServer();
    const res = server.executeAccountStatus();
    console.log(res.content[0].text);
    return;
  }

  if (args.includes("--provision-trial")) {
    const creds = new CredentialManager();
    const res = await creds.provisionTrialKey();
    if (!res.ok) {
      console.error(
        JSON.stringify(
          {
            ok: false,
            code: res.code,
            status: res.status,
            message: res.message,
            upgradeUrl: UPGRADE_LINKS.polarAllAccess19,
          },
          null,
          2
        )
      );
      process.exit(1);
    }
    console.log(
      JSON.stringify(
        {
          ok: true,
          keyMasked: maskApiKey(res.apiKey),
          callsIncluded: res.callsIncluded,
          expiresAt: res.expiresAt,
          credentialsPath: creds.credentialsPath,
          worksAcrossAllGateways: TOTAL_GATEWAYS,
          paidEndpointsUnlocked: TOTAL_PAID_APIS,
          upgradeUrl: UPGRADE_LINKS.polarAllAccess19,
        },
        null,
        2
      )
    );
    return;
  }

  const server = new WebinMcpBridgeServer();
  await startStdioTransport({ server });
}

main().catch((err) => {
  process.stderr.write(`[${BRIDGE_NAME}] Fatal error: ${err?.message || String(err)}\n`);
  process.exit(1);
});
