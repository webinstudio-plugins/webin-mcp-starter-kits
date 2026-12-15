/**
 * Webin Studio 1-Command IDE Auto-Installer (v1.1.0)
 *
 * Safely merges `"webin-studio": { "command": "uvx", "args": ["webin-mcp"] }`
 * into Claude Desktop, Cursor, Windsurf, or VS Code MCP configs while:
 *   - Preserving all existing MCP servers and top-level config fields
 *   - Creating a `.bak` backup before modifying any existing config file
 *   - Supporting `--dry-run` preview with zero disk/network mutation
 *   - Auto-provisioning a free 25-call `WEBIN_TRIAL_...` key if none cached
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import {
  BRIDGE_NAME,
  BRIDGE_VERSION,
  SUPPORTED_SUITES,
  TOTAL_GATEWAYS,
  TOTAL_PAID_APIS,
  UPGRADE_LINKS,
  getMcpToolsList,
  normalizeSuite,
} from "./catalog.mjs";
import { CredentialManager, maskApiKey } from "./credentials.mjs";

export const SUPPORTED_CLIENTS = ["claude", "cursor", "windsurf", "vscode"];
export const DEFAULT_SERVER_NAME = "webin-studio";

const CLIENT_ALIASES = {
  claude: "claude",
  "claude-desktop": "claude",
  claudedesktop: "claude",
  cursor: "cursor",
  windsurf: "windsurf",
  vscode: "vscode",
  "vs-code": "vscode",
  code: "vscode",
};

export function normalizeClient(rawClient) {
  const key = String(rawClient || "")
    .trim()
    .toLowerCase();
  return CLIENT_ALIASES[key] || null;
}

export function resolveClientConfigSpec(
  rawClient,
  {
    platform = process.platform,
    env = process.env,
    homeDir = os.homedir(),
    cwd = process.cwd(),
    configPath = null,
  } = {}
) {
  const client = normalizeClient(rawClient);
  if (!client) {
    throw new Error(
      `Unsupported client "${rawClient}". Supported clients: ${SUPPORTED_CLIENTS.join(", ")}.`
    );
  }

  let defaultPath;
  let displayName;
  let rootKey;
  let restartHint;

  if (client === "claude") {
    displayName = "Claude Desktop";
    rootKey = "mcpServers";
    restartHint = `Quit and reopen Claude Desktop to load all 16 Webin Studio MCP tools (${TOTAL_GATEWAYS} gateways).`;
    if (platform === "darwin") {
      defaultPath = path.join(
        homeDir,
        "Library",
        "Application Support",
        "Claude",
        "claude_desktop_config.json"
      );
    } else if (platform === "win32") {
      const appData =
        (env && env.APPDATA && env.APPDATA.trim()) ||
        path.join(homeDir, "AppData", "Roaming");
      defaultPath = path.join(appData, "Claude", "claude_desktop_config.json");
    } else {
      const xdg =
        (env && env.XDG_CONFIG_HOME && env.XDG_CONFIG_HOME.trim()) ||
        path.join(homeDir, ".config");
      defaultPath = path.join(xdg, "Claude", "claude_desktop_config.json");
    }
  } else if (client === "cursor") {
    displayName = "Cursor";
    rootKey = "mcpServers";
    restartHint = "Reload Cursor (or open Settings -> MCP -> Refresh) to activate webin-studio.";
    defaultPath = path.join(homeDir, ".cursor", "mcp.json");
  } else if (client === "windsurf") {
    displayName = "Windsurf";
    rootKey = "mcpServers";
    restartHint = "Reload Windsurf (Cascade -> MCP -> Refresh) to activate webin-studio.";
    defaultPath = path.join(homeDir, ".codeium", "windsurf", "mcp_config.json");
  } else {
    displayName = "VS Code";
    rootKey = "servers";
    restartHint =
      "Reload VS Code (Cmd/Ctrl+Shift+P -> MCP: List Servers) to start webin-studio in Copilot Chat.";
    defaultPath = path.join(cwd, ".vscode", "mcp.json");
  }

  return {
    client,
    displayName,
    configPath: configPath ? path.resolve(cwd, configPath) : defaultPath,
    rootKey,
    restartHint,
  };
}

export function buildServerEntry({
  client,
  runtime = "uvx",
  envKey = "",
  binPath = null,
  suite = "all",
} = {}) {
  const normSuite = normalizeSuite(suite);
  if (!normSuite) {
    throw new Error(
      `Unsupported suite "${suite}". Supported suites: ${SUPPORTED_SUITES.join(", ")}.`
    );
  }
  const normalizedRuntime = String(runtime || "uvx")
    .trim()
    .toLowerCase();
  let base;
  if (normalizedRuntime === "npx") {
    base = { command: "npx", args: ["-y", "webin-mcp"] };
  } else if (normalizedRuntime === "node") {
    base = { command: "node", args: [binPath || "webin-mcp"] };
  } else if (normalizedRuntime === "uvx") {
    base = { command: "uvx", args: ["webin-mcp"] };
  } else {
    throw new Error(
      `Unsupported runtime "${runtime}". Supported runtimes: uvx, npx, node.`
    );
  }

  if (normSuite !== "all") {
    base.args = [...base.args, "--suite", normSuite];
  }

  const entry = client === "vscode" ? { type: "stdio", ...base } : { ...base };

  // Avoid embedding raw API keys into workspace-local .vscode/mcp.json (which may be committed to git).
  if (envKey && client !== "vscode") {
    entry.env = { WEBIN_API_KEY: envKey };
  }
  return entry;
}

export async function installClientConfig({
  client: rawClient,
  dryRun = false,
  runtime = "uvx",
  suite = "all",
  serverName = DEFAULT_SERVER_NAME,
  configPath = null,
  cwd = process.cwd(),
  homeDir = os.homedir(),
  platform = process.platform,
  env = process.env,
  credentialsPath = null,
  credentialManager = null,
  fetchImpl = fetch,
  skipTrial = false,
  binPath = null,
} = {}) {
  const normSuite = normalizeSuite(suite);
  if (!normSuite) {
    return {
      ok: false,
      error: "UNSUPPORTED_SUITE",
      message: `Unsupported suite "${suite}". Supported suites: ${SUPPORTED_SUITES.join(", ")}.`,
    };
  }
  const spec = resolveClientConfigSpec(rawClient, {
    platform,
    env,
    homeDir,
    cwd,
    configPath,
  });

  const fileExisted = fs.existsSync(spec.configPath);
  let existingRaw = "";
  let existingConfig = {};

  if (fileExisted) {
    existingRaw = fs.readFileSync(spec.configPath, "utf8");
    const trimmed = existingRaw.trim();
    if (trimmed) {
      let parsed;
      try {
        parsed = JSON.parse(trimmed);
      } catch (err) {
        return {
          ok: false,
          error: "INVALID_EXISTING_JSON",
          client: spec.client,
          displayName: spec.displayName,
          configPath: spec.configPath,
          message: `Existing config file is not valid JSON (${spec.configPath}): ${err.message}. Refusing to overwrite.`,
        };
      }
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        return {
          ok: false,
          error: "INVALID_EXISTING_JSON",
          client: spec.client,
          displayName: spec.displayName,
          configPath: spec.configPath,
          message: `Existing config file must contain a JSON object (${spec.configPath}). Refusing to overwrite.`,
        };
      }
      existingConfig = parsed;
    }
  }

  const existingSectionRaw = existingConfig[spec.rootKey];
  if (
    existingSectionRaw !== undefined &&
    (typeof existingSectionRaw !== "object" ||
      existingSectionRaw === null ||
      Array.isArray(existingSectionRaw))
  ) {
    return {
      ok: false,
      error: "INVALID_SERVER_SECTION",
      client: spec.client,
      displayName: spec.displayName,
      configPath: spec.configPath,
      message: `Existing "${spec.rootKey}" field in ${spec.configPath} is not a JSON object. Refusing to overwrite.`,
    };
  }

  const existingSection = existingSectionRaw ? { ...existingSectionRaw } : {};
  const preservedServers = Object.keys(existingSection).filter(
    (name) => name !== serverName
  );
  const updatedExisting = Object.prototype.hasOwnProperty.call(
    existingSection,
    serverName
  );

  // Credential check / auto-trial provisioning
  const creds =
    credentialManager ||
    new CredentialManager({
      env,
      credentialsPath,
      fetchImpl,
    });
  const envKey = creds.getEnvApiKey();
  const statusBefore = creds.inspectStatus();

  let authInfo;
  if (envKey) {
    authInfo = {
      status: statusBefore.isTrial ? "env_trial_key" : "env_pro_key",
      keyMasked: maskApiKey(envKey),
      credentialsPath: creds.credentialsPath,
      newlyProvisioned: false,
      remaining: statusBefore.remaining,
    };
  } else if (
    statusBefore.configured &&
    (statusBefore.authSource === "saved_pro_key" ||
      statusBefore.authSource === "cached_trial_key")
  ) {
    authInfo = {
      status: statusBefore.authSource,
      keyMasked: statusBefore.keyMasked,
      credentialsPath: creds.credentialsPath,
      newlyProvisioned: false,
      remaining: statusBefore.remaining,
      expiresAt: statusBefore.expiresAt,
    };
  } else if (dryRun || skipTrial) {
    authInfo = {
      status: dryRun ? "dry_run_not_provisioned" : "auto_provision_on_first_call",
      keyMasked: "(will auto-provision 25-call WEBIN_TRIAL key)",
      credentialsPath: creds.credentialsPath,
      newlyProvisioned: false,
      remaining: 25,
    };
  } else {
    const prov = await creds.resolveApiKey();
    if (prov.ok) {
      authInfo = {
        status: prov.authSource || "auto_provisioned_trial_key",
        keyMasked: maskApiKey(prov.apiKey),
        credentialsPath: creds.credentialsPath,
        newlyProvisioned: Boolean(prov.newlyProvisioned),
        remaining: prov.remaining ?? prov.callsIncluded ?? 25,
        expiresAt: prov.expiresAt || null,
      };
    } else {
      authInfo = {
        status: "provision_warning",
        keyMasked: "(auto-provision deferred)",
        credentialsPath: creds.credentialsPath,
        newlyProvisioned: false,
        warning: prov.message || "Could not pre-provision trial key now; bridge will retry on first call.",
      };
    }
  }

  const serverEntry = buildServerEntry({
    client: spec.client,
    runtime,
    envKey,
    binPath,
    suite: normSuite,
  });

  const mergedConfig = {
    ...existingConfig,
    [spec.rootKey]: {
      ...existingSection,
      [serverName]: serverEntry,
    },
  };

  let backupPath = null;
  if (!dryRun) {
    fs.mkdirSync(path.dirname(spec.configPath), { recursive: true });
    if (fileExisted) {
      backupPath = `${spec.configPath}.bak`;
      fs.writeFileSync(backupPath, existingRaw, "utf8");
    }
    fs.writeFileSync(
      spec.configPath,
      JSON.stringify(mergedConfig, null, 2) + "\n",
      "utf8"
    );
  } else if (fileExisted) {
    backupPath = `${spec.configPath}.bak (would be created)`;
  }

  const skillTarget =
    spec.client === "cursor" ? "cursor" : spec.client === "claude" ? "claude" : "codex";

  return {
    ok: true,
    version: BRIDGE_VERSION,
    client: spec.client,
    displayName: spec.displayName,
    dryRun: Boolean(dryRun),
    configPath: spec.configPath,
    fileExisted,
    backupPath,
    rootKey: spec.rootKey,
    serverName,
    serverEntry,
    mergedConfig,
    preservedServers,
    updatedExisting,
    auth: authInfo,
    skillInstallHint: `uvx webin-mcp --install-skill ${skillTarget}`,
    nextSteps: [
      spec.restartHint,
      `Teach your AI when to auto-invoke webin_* tools (zero stale hallucinations): \`uvx webin-mcp --install-skill ${skillTarget}\``,
      'Try asking your AI: "Run a due diligence dossier on NVDA (nvidia.com) and a pre-deploy safety check on openai,anthropic,cloudflare."',
      "Run `uvx webin-mcp --demo` anytime to verify 3 live edge gateways in ~3 seconds.",
    ],
    upgradeUrl: UPGRADE_LINKS.polarAllAccess19,
  };
}

export function formatInstallReport(result) {
  if (!result.ok) {
    return `[${BRIDGE_NAME}] Install failed: ${result.message}`;
  }

  const lines = [];
  const badge = result.dryRun ? "DRY RUN (no files written)" : "INSTALLED";
  lines.push(`${BRIDGE_NAME} v${BRIDGE_VERSION} — 1-Command IDE Auto-Installer [${badge}]`);
  lines.push(`Client        : ${result.displayName} (${result.client})`);
  lines.push(`Config Path   : ${result.configPath}`);
  if (result.backupPath) {
    lines.push(`Backup        : ${result.backupPath}`);
  }
  lines.push(
    `Server Entry  : ${result.rootKey}.${result.serverName} -> ${result.serverEntry.command} ${result.serverEntry.args.join(" ")}`
  );
  lines.push(
    `Preserved     : ${
      result.preservedServers.length
        ? `${result.preservedServers.length} existing server(s) (${result.preservedServers.join(", ")})`
        : "none (fresh section)"
    }`
  );

  if (result.auth.status === "provision_warning") {
    lines.push(`Trial Key     : Warning — ${result.auth.warning}`);
  } else {
    const rem =
      typeof result.auth.remaining === "number"
        ? ` (${result.auth.remaining} calls available)`
        : "";
    lines.push(
      `API / Trial   : ${result.auth.status} · ${result.auth.keyMasked}${rem}`
    );
    if (
      result.auth.status === "auto_provisioned_trial_key" ||
      result.auth.status === "cached_trial_key"
    ) {
      lines.push(`Cached At     : ${result.auth.credentialsPath}`);
    }
  }

  lines.push("");
  lines.push(result.dryRun ? "Merged JSON Preview:" : "Configured MCP Entry:");
  lines.push(
    JSON.stringify(
      result.dryRun
        ? result.mergedConfig
        : { [result.rootKey]: { [result.serverName]: result.serverEntry } },
      null,
      2
    )
  );

  lines.push("");
  lines.push("Next Steps:");
  for (let i = 0; i < result.nextSteps.length; i += 1) {
    lines.push(`  ${i + 1}. ${result.nextSteps[i]}`);
  }

  lines.push("");
  lines.push(
    `Upgrade to All-Access Pro ($19/mo · ${TOTAL_GATEWAYS} gateways · ${TOTAL_PAID_APIS} APIs · 10,000 calls/mo):`
  );
  lines.push(`  ${result.upgradeUrl}`);
  return lines.join("\n");
}

export const SUPPORTED_SKILL_CLIENTS = ["claude", "cursor", "codex"];
export const SKILL_BLOCK_START = "<!-- webin-mcp:skill:start -->";
export const SKILL_BLOCK_END = "<!-- webin-mcp:skill:end -->";

const SKILL_CLIENT_ALIASES = {
  claude: "claude",
  "claude-code": "claude",
  claudecode: "claude",
  cursor: "cursor",
  codex: "codex",
  "openai-codex": "codex",
  agents: "codex",
  "agents-md": "codex",
  all: "all",
};

export function normalizeSkillClient(rawClient) {
  const key = String(rawClient || "")
    .trim()
    .toLowerCase();
  return SKILL_CLIENT_ALIASES[key] || null;
}

function skillCoreBody() {
  return (
    "# Webin Studio Live Intelligence & Pre-Deploy Rules (`webin-mcp`)\n\n" +
    "Never guess or rely on stale training weights for live financial filings, OFAC sanctions, " +
    "CVE active exploits, OpenSSF package scores, website tech stacks, or OpenAI/Anthropic/Cloud outages. " +
    "Call the connected `webin-studio` MCP tools directly:\n\n" +
    "## 1-Call Composite Workflows (Always Prefer First — Saves ~80% Context Tokens)\n" +
    "- **Company due diligence / vendor vetting** (ticker/name + domain): call `webin_due_diligence_dossier` " +
    "(fuses `#1 SEC EDGAR` + `#8 KYB/OFAC` + `#15 Web ASM Tech Stack` + `#12 Domain/Email Security` in parallel).\n" +
    "- **Pre-deploy / CI / release / incident check** (cloud stack + packages/CVEs/repo): call " +
    "`webin_pre_deploy_safety_check` (fuses `#17 AI/Cloud Outage Failover` + `#10 CISA KEV/EPSS & OSV` + " +
    "`#13 OpenSSF Scorecard` into a deterministic `GO / WARN / BLOCK` verdict).\n\n" +
    "## Direct Vertical Tools (When Asked for a Specific Domain)\n" +
    "- **Cloud/AI Outages & LLM Failover:** `webin_cloud_status_radar` (`ai_failover`, `stack_health`, `vendor_status`, `internet_outages`)\n" +
    "- **SEC Insiders, 13F Hedge Funds & Financials:** `webin_sec_edgar_intel`\n" +
    "- **KYB / GLEIF LEI / OFAC SDN & Crypto Wallet Sanctions:** `webin_kyb_ofac_screen`\n" +
    "- **CVE Triage (CISA KEV + FIRST EPSS) & OSV Package Audit:** `webin_cve_kev_triage`\n" +
    "- **OpenSSF Scorecard & OSS Dependency Gatekeeper:** `webin_oss_supplychain_audit`\n" +
    "- **Website Tech Stack (75+ BuiltWith Alt) & Security Headers:** `webin_web_asm_techstack`\n" +
    "- **Domain Email Auth (SPF/DMARC/BIMI) & BGP/RPKI:** `webin_domain_bgp_security`\n" +
    "- **Academic Citation Verification (Anti-Hallucination):** `webin_ai_citation_verifier`\n" +
    "- **FDA Biotech Catalysts, GovCon Recompetes, Fed Net Liquidity, GeoRisk, SaaS/AI Pricing:** " +
    "`webin_fda_biotech_catalysts`, `webin_govcon_contracts`, `webin_fed_macro_liquidity`, " +
    "`webin_georisk_supplychain`, `webin_saas_ai_market_intel`\n\n" +
    "## Operating Rules\n" +
    "1. Always cite the returned live verdict, score, and timestamp from `webin_*` tool output.\n" +
    "2. If `webin_pre_deploy_safety_check` returns `BLOCK`, stop and surface exact `blockers` and `nextActions`.\n" +
    "3. Check quota or upgrade links anytime via `webin_account_status` (0 calls consumed).\n"
  );
}

export function buildSkillContent(client) {
  const body = skillCoreBody();
  if (client === "cursor") {
    return (
      "---\n" +
      'description: "Use Webin Studio MCP tools (webin_due_diligence_dossier, webin_pre_deploy_safety_check, webin_*) ' +
      "for live SEC EDGAR, OFAC/KYB sanctions, CVE/CISA KEV, OpenSSF Scorecard, website tech stack, and " +
      'OpenAI/Anthropic/Cloud outage failover instead of stale training data."\n' +
      "alwaysApply: false\n" +
      "---\n\n" +
      body
    );
  }
  if (client === "claude") {
    return (
      "---\n" +
      "name: webin-intelligence\n" +
      'description: "Query live SEC EDGAR, KYB/OFAC sanctions, CISA KEV/EPSS, OpenSSF Scorecard, Web ASM tech stack, ' +
      'and OpenAI/Anthropic/Cloud outage failover via Webin Studio MCP tools (1-call composite dossiers & pre-deploy safety gates)."\n' +
      "---\n\n" +
      body
    );
  }
  return `${SKILL_BLOCK_START}\n${body.trimEnd()}\n${SKILL_BLOCK_END}\n`;
}

export function resolveSkillSpec(
  rawClient,
  { cwd = process.cwd(), homeDir = os.homedir(), globalInstall = false, outputPath = null } = {}
) {
  const client = normalizeSkillClient(rawClient);
  if (!client || client === "all") {
    throw new Error(
      `Unsupported skill target "${rawClient}". Supported: ${SUPPORTED_SKILL_CLIENTS.join(", ")}, all.`
    );
  }
  let displayName;
  let defaultPath;
  let mode;
  if (client === "claude") {
    displayName = "Claude Code Skill";
    const base = globalInstall ? homeDir : cwd;
    defaultPath = path.join(base, ".claude", "skills", "webin-intelligence", "SKILL.md");
    mode = "replace_file";
  } else if (client === "cursor") {
    displayName = "Cursor Rule (.mdc)";
    defaultPath = path.join(cwd, ".cursor", "rules", "webin-intelligence.mdc");
    mode = "replace_file";
  } else {
    displayName = "OpenAI Codex / AGENTS.md Instructions";
    defaultPath = path.join(cwd, "AGENTS.md");
    mode = "managed_block";
  }
  return {
    client,
    displayName,
    targetPath: outputPath ? path.resolve(cwd, outputPath) : defaultPath,
    mode,
  };
}

function escapeRegExp(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function mergeManagedBlock(existing, block) {
  const re = new RegExp(
    `${escapeRegExp(SKILL_BLOCK_START)}[\\s\\S]*?${escapeRegExp(SKILL_BLOCK_END)}\\n?`
  );
  if (re.test(existing)) {
    return existing.replace(re, () => block);
  }
  if (!existing.trim()) return block;
  const sep = existing.endsWith("\n\n") ? "" : existing.endsWith("\n") ? "\n" : "\n\n";
  return `${existing}${sep}${block}`;
}

export function installAgentSkill({
  client: rawClient,
  dryRun = false,
  cwd = process.cwd(),
  homeDir = os.homedir(),
  globalInstall = false,
  outputPath = null,
} = {}) {
  const norm = normalizeSkillClient(rawClient);
  if (!norm) {
    return {
      ok: false,
      error: "UNSUPPORTED_SKILL_CLIENT",
      message: `Unsupported skill client "${rawClient}". Supported: ${SUPPORTED_SKILL_CLIENTS.join(", ")}, all.`,
    };
  }
  if (norm === "all" && outputPath) {
    return {
      ok: false,
      error: "INVALID_OUTPUT_PATH",
      message: "--output-path cannot be combined with --install-skill all.",
    };
  }
  const targets = norm === "all" ? [...SUPPORTED_SKILL_CLIENTS] : [norm];
  const installed = [];

  for (const client of targets) {
    const spec = resolveSkillSpec(client, { cwd, homeDir, globalInstall, outputPath });
    const content = buildSkillContent(client);
    const existed = fs.existsSync(spec.targetPath);
    const existingRaw = existed ? fs.readFileSync(spec.targetPath, "utf8") : "";

    let finalText = content;
    let action = existed ? "updated" : "created";
    if (spec.mode === "managed_block" && existed) {
      finalText = mergeManagedBlock(existingRaw, content);
      action = existingRaw.includes(SKILL_BLOCK_START)
        ? "updated_managed_block"
        : "appended_managed_block";
    }

    let backupPath = null;
    if (!dryRun) {
      fs.mkdirSync(path.dirname(spec.targetPath), { recursive: true });
      if (existed && spec.mode === "managed_block") {
        backupPath = `${spec.targetPath}.bak`;
        fs.writeFileSync(backupPath, existingRaw, "utf8");
      }
      fs.writeFileSync(spec.targetPath, finalText, "utf8");
    } else if (existed && spec.mode === "managed_block") {
      backupPath = `${spec.targetPath}.bak (would be created)`;
    }

    installed.push({
      client,
      displayName: spec.displayName,
      path: spec.targetPath,
      mode: spec.mode,
      action,
      fileExisted: existed,
      backupPath,
      bytes: Buffer.byteLength(finalText, "utf8"),
      preview: content,
    });
  }

  return {
    ok: true,
    version: BRIDGE_VERSION,
    target: norm,
    dryRun: Boolean(dryRun),
    installed,
    upgradeUrl: UPGRADE_LINKS.polarAllAccess19,
  };
}

export function formatSkillInstallReport(result) {
  if (!result.ok) {
    return `[${BRIDGE_NAME}] Skill install failed: ${result.message}`;
  }
  const badge = result.dryRun ? "DRY RUN (no files written)" : "INSTALLED";
  const lines = [
    `${BRIDGE_NAME} v${BRIDGE_VERSION} — AI-Agent Skill & Rules Installer [${badge}]`,
  ];
  for (const item of result.installed || []) {
    lines.push(`  • ${item.displayName} (${item.client})`);
    lines.push(`    Path   : ${item.path} [${item.action}, ${item.bytes} bytes]`);
    if (item.backupPath) {
      lines.push(`    Backup : ${item.backupPath}`);
    }
  }
  lines.push("");
  lines.push("Your AI coding agent will now automatically prefer `webin_due_diligence_dossier`,");
  lines.push("`webin_pre_deploy_safety_check`, and `webin_*` tools instead of hallucinating stale data.");
  lines.push(
    `All-Access Pro ($19/mo · ${TOTAL_GATEWAYS} gateways · ${TOTAL_PAID_APIS} APIs · 10,000 calls/mo):`
  );
  lines.push(`  ${result.upgradeUrl}`);
  return lines.join("\n");
}
