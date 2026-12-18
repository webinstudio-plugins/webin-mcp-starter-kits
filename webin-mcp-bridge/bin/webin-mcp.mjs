#!/usr/bin/env node
/**
 * webin-mcp CLI v1.4.0 — Unified All-Access MCP Stdio Bridge for Webin Studio
 * (https://api.webinstudio.co.kr · 13 Edge Gateways · 122+ Commercial APIs · 20 MCP Tools)
 *
 * Usage:
 *   webin-mcp [--suite devsecops|fintech|all] # Run MCP stdio JSON-RPC 2.0 server
 *   webin-mcp --set-key <WEBIN_API_KEY>       # Validate live & save Pro key (0600)
 *   webin-mcp --install claude                # Auto-configure Claude Desktop (+ cursor|windsurf|vscode)
 *   webin-mcp --install-skill claude          # Install AI-agent routing skill (claude|cursor|codex|all)
 *   webin-mcp --demo                          # Run 3 fast live calls (SEC, Web ASM, GeoRisk)
 *   webin-mcp --list-tools [--suite <name>]   # Print exposed MCP tools
 *   webin-mcp --status [--suite <name>]       # Inspect active key / trial quota
 *   webin-mcp --provision-trial               # Provision & cache a free 25-call trial key
 */

import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  BRIDGE_NAME,
  BRIDGE_VERSION,
  SUPPORTED_SUITES,
  TOTAL_GATEWAYS,
  TOTAL_PAID_APIS,
  UPGRADE_LINKS,
  getMcpToolsList,
  normalizeSuite,
} from "../src/catalog.mjs";
import { CredentialManager, cleanApiKey, maskApiKey } from "../src/credentials.mjs";
import { formatDemoReport, runLiveDemo } from "../src/demo.mjs";
import {
  SUPPORTED_CLIENTS,
  SUPPORTED_SKILL_CLIENTS,
  formatInstallReport,
  formatSkillInstallReport,
  installAgentSkill,
  installClientConfig,
  normalizeClient,
  normalizeSkillClient,
} from "../src/installer.mjs";
import { WebinMcpBridgeServer, startStdioTransport } from "../src/server.mjs";

const __filename = fileURLToPath(import.meta.url);
const BIN_ABS_PATH = path.resolve(__filename);

function getFlagValue(args, flag) {
  const idx = args.indexOf(flag);
  if (idx !== -1) {
    const next = args[idx + 1];
    if (next && !next.startsWith("-")) return next;
    return "";
  }
  const prefix = `${flag}=`;
  const eqArg = args.find((a) => a.startsWith(prefix));
  if (eqArg) return eqArg.slice(prefix.length);
  return null;
}

function hasFlag(args, flag) {
  return args.includes(flag) || args.some((a) => a.startsWith(`${flag}=`));
}

function formatSetKeyReport(result) {
  if (!result.ok) {
    return [
      `[${BRIDGE_NAME}] API key activation failed: ${result.message}`,
      `Get an instant All-Access Pro Key ($19/mo · ${TOTAL_GATEWAYS} gateways · ${TOTAL_PAID_APIS} APIs · 10,000 calls/mo):`,
      `  ${result.upgradeUrl || UPGRADE_LINKS.polarAllAccess19}`,
    ].join("\n");
  }
  const keyLabel = result.isTrial ? "Trial Key" : "Pro API Key";
  return [
    `${BRIDGE_NAME} v${BRIDGE_VERSION} — ${keyLabel} Activated!`,
    `Status        : VERIFIED LIVE (HTTP ${result.httpStatus} · ${result.authMode})`,
    `API Key       : ${result.keyMasked}`,
    `Auth Source   : ${result.authSource}`,
    `Saved At      : ${result.credentialsPath} (0600)`,
    `Unlocked      : All ${result.worksAcrossAllGateways} gateways · ${result.paidEndpointsUnlocked} commercial APIs`,
    "",
    "Claude Desktop, Cursor, Windsurf, Cline, and Codex will automatically use this saved key on next launch — zero manual JSON editing required!",
  ].join("\n");
}

function printHelp() {
  console.log(`${BRIDGE_NAME} v${BRIDGE_VERSION} — Webin Studio Unified All-Access MCP Bridge
Aggregates ${TOTAL_GATEWAYS} live Cloudflare Workers edge gateways (${TOTAL_PAID_APIS} paid APIs) into 1 zero-signup MCP server.

USAGE
  webin-mcp [--suite devsecops|fintech|all]
                                          Start MCP stdio JSON-RPC 2.0 server (default suite: all)
  webin-mcp --set-key <WEBIN_API_KEY>     Validate live & save Pro key to ~/.webin-mcp/credentials.json (0600)
  webin-mcp --install <client>            1-command IDE auto-installer (clients: ${SUPPORTED_CLIENTS.join(" | ")})
            [--suite devsecops|fintech|all]
                                          Restrict exposed MCP tools (~65% less prompt bloat)
            [--dry-run]                   Preview merged JSON without writing or creating backups
            [--runtime uvx|npx|node]      Launcher command (default: uvx)
            [--config-path <path>]        Override target JSON file path
            [--skip-trial]                Skip pre-provisioning trial key during install
            [--json]                      Output machine-readable JSON
  webin-mcp --install-skill <agent>       Install AI-agent routing skill (${SUPPORTED_SKILL_CLIENTS.join(" | ")} | all)
            [--dry-run] [--global]        Preview or install Claude skill globally (~/.claude/skills)
            [--output-path <path>]        Override target skill/rule file path
  webin-mcp --demo [--preview] [--json]   Run 3 parallel live calls (SEC EDGAR, Web ASM, GeoRisk) in ~3s
  webin-mcp --list-tools [--suite <name>] List flagship MCP tools (all ${getMcpToolsList().length}, devsecops ${getMcpToolsList("devsecops").length}, or fintech ${getMcpToolsList("fintech").length})
  webin-mcp --status [--suite <name>]     Show active API key source, cached trial quota & upgrade links
  webin-mcp --provision-trial             Mint & cache a free 25-call cross-gateway trial key (no credit card)
  webin-mcp --version                     Print version (${BRIDGE_VERSION})
  webin-mcp --help                        Show this help message

AUTH & AUTO-TRIAL (ZERO SIGNUP FRICTION)
  1. If WEBIN_API_KEY is set, uses it directly across all ${TOTAL_GATEWAYS} gateways.
  2. Otherwise loads your saved Pro key or cached trial key from ~/.webin-mcp/credentials.json.
  3. Otherwise automatically mints a real 25-call free trial key via POST /v1/trial-key.

UPGRADE TO UNLIMITED PRODUCTION ACCESS
  • Polar.sh $19/mo All-Access Pro Key (${TOTAL_GATEWAYS} gateways · ${TOTAL_PAID_APIS} APIs · 10,000 calls/mo):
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

  const rawSuite = hasFlag(args, "--suite") ? getFlagValue(args, "--suite") : null;
  const suite = normalizeSuite(rawSuite);
  if (!suite) {
    console.error(
      `[${BRIDGE_NAME}] Invalid --suite "${rawSuite}". Supported suites: ${SUPPORTED_SUITES.join(" | ")}`
    );
    process.exit(1);
  }

  if (hasFlag(args, "--set-key")) {
    const rawKey = getFlagValue(args, "--set-key");
    const asJson = args.includes("--json");
    if (!rawKey || !cleanApiKey(rawKey)) {
      const errRes = {
        ok: false,
        error: "EMPTY_API_KEY",
        message: "Usage: webin-mcp --set-key <WEBIN_API_KEY> [--json]",
        upgradeUrl: UPGRADE_LINKS.polarAllAccess19,
      };
      if (asJson) console.log(JSON.stringify(errRes, null, 2));
      else console.error(formatSetKeyReport(errRes));
      process.exit(1);
    }
    const creds = new CredentialManager();
    const res = await creds.setApiKey(rawKey);
    if (asJson) {
      console.log(JSON.stringify(res, null, 2));
    } else if (!res.ok) {
      console.error(formatSetKeyReport(res));
    } else {
      console.log(formatSetKeyReport(res));
    }
    if (!res.ok) process.exit(1);
    return;
  }

  if (hasFlag(args, "--install-skill")) {
    const rawSkill = getFlagValue(args, "--install-skill");
    if (!rawSkill || !normalizeSkillClient(rawSkill)) {
      console.error(
        `[${BRIDGE_NAME}] Usage: webin-mcp --install-skill <${SUPPORTED_SKILL_CLIENTS.join("|")}|all> [--dry-run] [--global] [--output-path <path>] [--json]`
      );
      process.exit(1);
    }
    const dryRun = args.includes("--dry-run");
    const globalInstall = args.includes("--global");
    const asJson = args.includes("--json");
    const outputPath = getFlagValue(args, "--output-path") || null;

    const result = installAgentSkill({
      client: rawSkill,
      dryRun,
      globalInstall,
      outputPath,
    });
    if (asJson) {
      console.log(JSON.stringify(result, null, 2));
    } else if (!result.ok) {
      console.error(formatSkillInstallReport(result));
    } else {
      console.log(formatSkillInstallReport(result));
    }
    if (!result.ok) process.exit(1);
    return;
  }

  if (hasFlag(args, "--install")) {
    const rawClient = getFlagValue(args, "--install");
    if (!rawClient || !normalizeClient(rawClient)) {
      console.error(
        `[${BRIDGE_NAME}] Usage: webin-mcp --install <${SUPPORTED_CLIENTS.join("|")}> [--dry-run] [--runtime uvx|npx|node]`
      );
      process.exit(1);
    }
    const dryRun = args.includes("--dry-run");
    const skipTrial = args.includes("--skip-trial");
    const asJson = args.includes("--json");
    const runtime = getFlagValue(args, "--runtime") || "uvx";
    const configPath = getFlagValue(args, "--config-path") || null;

    const result = await installClientConfig({
      client: rawClient,
      dryRun,
      runtime,
      suite,
      configPath,
      skipTrial,
      binPath: BIN_ABS_PATH,
    });

    if (asJson) {
      console.log(JSON.stringify(result, null, 2));
    } else if (!result.ok) {
      console.error(formatInstallReport(result));
    } else {
      console.log(formatInstallReport(result));
    }
    if (!result.ok) process.exit(1);
    return;
  }

  if (args.includes("--demo")) {
    const previewOnly = args.includes("--preview");
    const asJson = args.includes("--json");
    const result = await runLiveDemo({ previewOnly });
    if (asJson) {
      console.log(JSON.stringify(result, null, 2));
    } else {
      console.log(formatDemoReport(result));
    }
    if (!result.ok) process.exit(1);
    return;
  }

  if (args.includes("--list-tools")) {
    const tools = getMcpToolsList(suite);
    for (const tool of tools) {
      console.log(`- ${tool.name}: ${tool.title}`);
    }
    return;
  }

  if (args.includes("--status")) {
    const server = new WebinMcpBridgeServer({ suite });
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

  const server = new WebinMcpBridgeServer({ suite });
  await startStdioTransport({ server });
}

main().catch((err) => {
  process.stderr.write(`[${BRIDGE_NAME}] Fatal error: ${err?.message || String(err)}\n`);
  process.exit(1);
});
