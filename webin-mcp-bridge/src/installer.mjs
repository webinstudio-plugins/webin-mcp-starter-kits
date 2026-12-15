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
  TOTAL_GATEWAYS,
  TOTAL_PAID_APIS,
  UPGRADE_LINKS,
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
    restartHint = "Quit and reopen Claude Desktop to load the 13 Webin Studio MCP tools.";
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
} = {}) {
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
  } else if (statusBefore.configured && statusBefore.authSource === "cached_trial_key") {
    authInfo = {
      status: "cached_trial_key",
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
    nextSteps: [
      spec.restartHint,
      'Try asking your AI: "Check Berkshire 13F holdings, stripe.com tech stack, and Busan supply-chain risk."',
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
