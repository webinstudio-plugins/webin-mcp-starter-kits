#!/usr/bin/env python3
"""Open-Source Supply Chain, OpenSSF Scorecard, Google deps.dev & SPDX License Gatekeeper CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode calling /v1/preview/oss/*,
or unlocks full uncapped Google deps.dev transitive dependency trees, 18-check OpenSSF Scorecards,
15-package batch SPDX copyleft scans, live npm/PyPI/crates.io download velocity & AI-agent
pre-install gatekeeper triage (/v1/oss/*) automatically when WEBIN_API_KEY (free instant 25-call
WEBIN_TRIAL_... key via --trial-key or Polar $19/mo All-Access across all 94 Webin Studio APIs /
9 gateways) or RAPIDAPI_KEY is set.

Powered by Webin Studio Open-Source Supply Chain, OpenSSF Scorecard & Google deps.dev API:
  https://webinstudio-oss-supplychain-api.thenthenthen.workers.dev
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DIRECT_BASE_URL = "https://webinstudio-oss-supplychain-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "open-source-supply-chain-openssf-deps-dev-api.p.rapidapi.com"
RAPIDAPI_STOREFRONT_URL = (
    "https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default"
    "/api/open-source-supply-chain-openssf-deps-dev-api"
)
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_URL = "https://mcpize.com/mcp/oss-supplychain-openssf-deps-mcp"
PLAYGROUND_URL = "https://webinstudio-plugins.github.io/webin-studio-products/oss-supplychain.html"
PRODUCTS_PORTAL_URL = "https://webinstudio-plugins.github.io/webin-studio-products/"
REGISTRY_SERVER_ID = "io.github.webinstudio-plugins/oss-supplychain-mcp@1.0.0"
USER_AGENT = (
    "webinstudio-oss-supplychain-gatekeeper/1.0.0 "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)

KNOWN_ECOSYSTEM_ALIASES = {
    "npm": "npm",
    "node": "npm",
    "nodejs": "npm",
    "js": "npm",
    "javascript": "npm",
    "ts": "npm",
    "typescript": "npm",
    "pypi": "pypi",
    "python": "pypi",
    "pip": "pypi",
    "py": "pypi",
    "cargo": "cargo",
    "rust": "cargo",
    "crates": "cargo",
    "crates.io": "cargo",
    "crate": "cargo",
    "go": "go",
    "golang": "go",
    "gomod": "go",
    "maven": "maven",
    "java": "maven",
    "jvm": "maven",
    "nuget": "nuget",
    "dotnet": "nuget",
    "csharp": "nuget",
    ".net": "nuget",
}

ALERT_BLOCK_REVIEW = "BLOCK_REVIEW"
ALERT_COPYLEFT_BLOCKED = "COPYLEFT_BLOCKED"
ALERT_OUTDATED_OR_RISKY = "OUTDATED_OR_RISKY"
ALERT_TYPOSQUAT_RISK = "TYPOSQUAT_RISK"


def configure_stdout() -> None:
    """Ensure UTF-8 output does not fail on Windows legacy codepages."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def fmt_int(val: Any) -> str:
    if val is None or val == "":
        return "-"
    try:
        return f"{int(round(float(val))):,}"
    except (TypeError, ValueError):
        return str(val)


def fmt_float(val: Any, digits: int = 1) -> str:
    if val is None or val == "":
        return "-"
    try:
        return f"{float(val):,.{digits}f}"
    except (TypeError, ValueError):
        return str(val)


def fmt_compact_num(val: Any) -> str:
    if val is None or val == "":
        return "-"
    try:
        n = float(val)
    except (TypeError, ValueError):
        return str(val)
    abs_n = abs(n)
    if abs_n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.2f}B"
    if abs_n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if abs_n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return f"{int(round(n)):,}"


def fmt_bool(val: Any, yes: str = "YES", no: str = "NO") -> str:
    if val is None:
        return "-"
    return yes if bool(val) else no


def fmt_list(vals: Any, max_items: int = 5) -> str:
    if not isinstance(vals, list) or not vals:
        return "-"
    cleaned = [str(v) for v in vals if v is not None and str(v).strip() != ""]
    if not cleaned:
        return "-"
    if len(cleaned) <= max_items:
        return ", ".join(cleaned)
    return ", ".join(cleaned[:max_items]) + f" (+{len(cleaned) - max_items} more)"


def truncate(text: Any, max_len: int) -> str:
    if text is None:
        return "-"
    s = " ".join(str(text).split())
    if not s:
        return "-"
    if len(s) <= max_len:
        return s
    return s[: max(1, max_len - 3)] + "..."


def render_table(headers: List[str], rows: List[List[str]]) -> str:
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], len(cell))
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    lines = [
        sep,
        "| " + " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers)) + " |",
        sep,
    ]
    if not rows:
        lines.append("| " + "No records returned".ljust(len(sep) - 4) + " |")
    else:
        for row in rows:
            padded = [
                (row[i] if i < len(row) else "").ljust(widths[i])
                for i in range(len(headers))
            ]
            lines.append("| " + " | ".join(padded) + " |")
    lines.append(sep)
    return "\n".join(lines)


def parse_package_target(
    first: Optional[str],
    second: Optional[str] = None,
    third: Optional[str] = None,
    ecosystem_flag: Optional[str] = None,
    version_flag: Optional[str] = None,
    default_ecosystem: str = "npm",
    default_name: str = "lodash",
) -> Tuple[str, str, Optional[str]]:
    """Resolve flexible CLI package args:
    - () -> (default_ecosystem, default_name, None)
    - ("lodash",) -> ("npm", "lodash", None)
    - ("pypi", "requests") -> ("pypi", "requests", None)
    - ("npm", "lodash", "4.17.21") -> ("npm", "lodash", "4.17.21")
    - ("npm:lodash@4.17.21",) -> ("npm", "lodash", "4.17.21")
    - ("cargo:serde",) -> ("cargo", "serde", None)
    """
    ecosystem = (ecosystem_flag or "").strip().lower() or None
    name: Optional[str] = None
    version = (version_flag or "").strip() or None

    if first:
        f = first.strip()
        if second is None and ":" in f:
            prefix, rest = f.split(":", 1)
            mapped = KNOWN_ECOSYSTEM_ALIASES.get(prefix.lower())
            if mapped:
                ecosystem = ecosystem or mapped
                if "@" in rest and rest.rfind("@") > 0:
                    idx = rest.rfind("@")
                    name = rest[:idx]
                    version = version or rest[idx + 1 :]
                else:
                    name = rest
            else:
                name = f
        elif second is not None:
            mapped = KNOWN_ECOSYSTEM_ALIASES.get(f.lower())
            if mapped:
                ecosystem = ecosystem or mapped
                name = second.strip()
                if third and not version:
                    version = third.strip()
            else:
                name = f
                version = version or second.strip()
        else:
            if "@" in f and f.rfind("@") > 0:
                idx = f.rfind("@")
                name = f[:idx]
                version = version or f[idx + 1 :]
            else:
                name = f

    if not name:
        name = default_name
    if not ecosystem:
        ecosystem = default_ecosystem
    else:
        ecosystem = KNOWN_ECOSYSTEM_ALIASES.get(ecosystem.lower(), ecosystem.lower())

    return ecosystem, name, version


class OssSupplyChainClient:
    """Zero-dependency HTTP client for Webin Studio OSS Supply Chain, OpenSSF & deps.dev API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        rapidapi_key: Optional[str] = None,
        rapidapi_host: Optional[str] = None,
        base_url: str = DIRECT_BASE_URL,
        force_preview: bool = False,
        timeout: int = 30,
    ) -> None:
        self.api_key = (
            api_key if api_key is not None else os.environ.get("WEBIN_API_KEY") or ""
        ).strip()
        self.rapidapi_key = (
            rapidapi_key if rapidapi_key is not None else os.environ.get("RAPIDAPI_KEY") or ""
        ).strip()
        self.rapidapi_host = (
            rapidapi_host or os.environ.get("RAPIDAPI_HOST") or DEFAULT_RAPIDAPI_HOST
        ).strip()
        self.base_url = base_url.rstrip("/")
        self.force_preview = force_preview
        self.timeout = timeout
        self.last_response_headers: Dict[str, str] = {}

    @property
    def auth_mode(self) -> str:
        if self.force_preview:
            return "preview"
        if self.api_key:
            return "free_trial" if self.api_key.startswith("WEBIN_TRIAL_") else "webin_api_key"
        if self.rapidapi_key:
            return "rapidapi"
        return "preview"

    def build_request(self, endpoint: str, params: Dict[str, Any]) -> Tuple[str, Dict[str, str]]:
        clean_params: Dict[str, str] = {}
        for k, v in params.items():
            if v is None:
                continue
            if isinstance(v, bool):
                clean_params[k] = "true" if v else "false"
            elif str(v).strip() != "":
                clean_params[k] = str(v).strip()

        qs = urllib.parse.urlencode(clean_params)
        mode = self.auth_mode
        headers = {
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        ep = endpoint.lstrip("/")

        if mode == "preview":
            path = f"/v1/preview/oss/{ep}"
            url = f"{self.base_url}{path}"
        elif mode in ("webin_api_key", "free_trial"):
            path = f"/v1/oss/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/oss/{ep}"
            url = f"https://{self.rapidapi_host}{path}"
            headers["X-RapidAPI-Key"] = self.rapidapi_key
            headers["X-RapidAPI-Host"] = self.rapidapi_host

        if qs:
            url = f"{url}?{qs}"
        return url, headers

    def mint_trial_key(self) -> Dict[str, Any]:
        """Mint a free 25-call / 24h cross-gateway WEBIN_TRIAL_... key via POST /v1/trial-key."""
        url = f"{self.base_url}/v1/trial-key"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        }
        req = urllib.request.Request(url, data=b"{}", headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:400]
            raise RuntimeError(f"HTTP {exc.code} from {url}: {body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Network error contacting {url}: {exc.reason}") from exc

    def get(self, endpoint: str, params: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        url, headers = self.build_request(endpoint, params)
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                self.last_response_headers = {k.lower(): v for k, v in resp.headers.items()}
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:400]
            raise RuntimeError(f"HTTP {exc.code} from {url}: {body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Network error contacting {url}: {exc.reason}") from exc

        payload = (
            raw.get("data")
            if isinstance(raw, dict) and isinstance(raw.get("data"), dict)
            else raw
        )
        return payload, raw


def extract_alert_triggers(command: str, payload: Dict[str, Any]) -> List[str]:
    """Return high-signal supply-chain security triggers for Slack/Discord webhook alerts.

    Triggers on:
      - agentInstallDecision == BLOCK_REVIEW (triage)
      - legalApprovalStatus == COPYLEFT_BLOCKED (license or triage.licenseCompliance)
      - verdict == OUTDATED_OR_RISKY (health or triage.packageHealth)
      - typosquatRiskFlag == True (downloads or triage.downloadVelocity)
    """
    triggers: List[str] = []

    def _add(tag: str) -> None:
        if tag not in triggers:
            triggers.append(tag)

    decision = str(payload.get("agentInstallDecision") or "").strip().upper()
    if decision == ALERT_BLOCK_REVIEW:
        _add(ALERT_BLOCK_REVIEW)

    legal_candidates = [
        payload.get("legalApprovalStatus"),
        (payload.get("licenseCompliance") or {}).get("legalApprovalStatus")
        if isinstance(payload.get("licenseCompliance"), dict)
        else None,
    ]
    for status in legal_candidates:
        if str(status or "").strip().upper() == ALERT_COPYLEFT_BLOCKED:
            _add(ALERT_COPYLEFT_BLOCKED)
            break

    health_candidates = [
        payload.get("verdict"),
        (payload.get("packageHealth") or {}).get("verdict")
        if isinstance(payload.get("packageHealth"), dict)
        else None,
    ]
    for verdict in health_candidates:
        if str(verdict or "").strip().upper() == ALERT_OUTDATED_OR_RISKY:
            _add(ALERT_OUTDATED_OR_RISKY)
            break

    typo_candidates = [
        payload.get("typosquatRiskFlag"),
        (payload.get("downloadVelocity") or {}).get("typosquatRiskFlag")
        if isinstance(payload.get("downloadVelocity"), dict)
        else None,
    ]
    for flag in typo_candidates:
        if flag is True:
            _add(ALERT_TYPOSQUAT_RISK)
            break

    return triggers


def should_alert_webhook(triggers: List[str]) -> bool:
    return len(triggers) > 0


def build_webhook_payload(
    webhook_url: str,
    command: str,
    triggers: List[str],
    rendered: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    eco = payload.get("ecosystem")
    name = payload.get("name")
    if eco and name:
        target = f"{eco}:{name}"
    else:
        target = payload.get("repo") or f"{payload.get('packagesRequestedCount', '-')} packages"
    tags = "+".join(triggers)
    header = f"[Webin OSS Supply-Chain Gatekeeper Alert: {tags}] cmd={command} target={target}"
    snippet = rendered[:1600]
    message = f"{header}\n```\n{snippet}\n```"

    url_lower = webhook_url.lower()
    if "discord.com/api/webhooks" in url_lower or "discordapp.com/api/webhooks" in url_lower:
        return {"content": message}
    return {"text": message}


def send_webhook_alert(
    webhook_url: str,
    command: str,
    triggers: List[str],
    rendered: str,
    payload: Dict[str, Any],
    timeout: int = 10,
) -> Tuple[bool, str]:
    body = json.dumps(
        build_webhook_payload(webhook_url, command, triggers, rendered, payload)
    ).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:200]
        return False, f"HTTP {exc.code}: {err_body}"
    except urllib.error.URLError as exc:
        return False, f"Network error: {exc.reason}"


def print_upgrade_footer(client: OssSupplyChainClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "free_trial":
        remaining = client.last_response_headers.get("x-webin-trial-remaining")
        rem_text = f" ({remaining} trial calls remaining)" if remaining is not None else ""
        print(
            f"\n[Free Trial Mode{rem_text}] Using instant 25-call WEBIN_TRIAL_ key across all 9 gateways (94 APIs)."
        )
        print(
            f"  - Upgrade anytime to Polar $19/mo All-Access Pro Key (94 APIs, unlimited daily cap): {POLAR_PRO_URL}"
        )
        return

    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (trimmed deps, 5/18 OpenSSF checks, 3-pkg SPDX cap). "
            "Unlock full 15-pkg SBOM scans, 20-dep trees & 18-check Scorecards:"
        )
        print("  - Instant Free 25-Call Trial Key (no card, 9 gateways / 94 APIs):       python oss_gatekeeper.py --trial-key")
        print(f"  - Polar $19/mo All-Access Pro Key (94 APIs across 9 gateways):          {POLAR_PRO_URL}")
        print(f"  - RapidAPI #13 (Open-Source Supply Chain, OpenSSF & deps.dev API):      {RAPIDAPI_STOREFRONT_URL}")
        print(f"  - Live Browser Playground #11 (Zero Signup + 1-Click Trial Key):        {PLAYGROUND_URL}")
        print(f"  - MCPize #9 Managed MCP (Claude/Cursor/VS Code):                        {MCPIZE_URL}")
        print(f"  - Official MCP Registry #10:                                            {REGISTRY_SERVER_ID}")


def format_trial_key(minted: Dict[str, Any]) -> str:
    api_key = minted.get("apiKey") or "-"
    lines = [
        "=== Webin Studio Instant Free 25-Call Cross-Gateway Trial Key ===",
        f"API Key       : {api_key}",
        (
            f"Allowance     : {fmt_int(minted.get('callsIncluded'))} calls / "
            f"{fmt_int(minted.get('ttlHours'))} hours | Expires: {minted.get('expiresAt') or '-'}"
        ),
        (
            f"Coverage      : {fmt_int(minted.get('paidEndpointsUnlocked'))} paid APIs across "
            f"all {fmt_int(minted.get('worksAcrossAllGateways'))} Webin Studio gateways"
        ),
        f"Usage Header  : {minted.get('usageHeader') or 'X-Webin-Api-Key'}",
        "",
        "Quick Export:",
        f'  export WEBIN_API_KEY="{api_key}"',
        "  python oss_gatekeeper.py health npm lodash",
        "  python oss_gatekeeper.py triage npm express",
        "",
        f"Upgrade ($19/mo All-Access, 94 APIs): {POLAR_PRO_URL}",
    ]
    return "\n".join(lines)


def format_health(payload: Dict[str, Any]) -> str:
    eco = payload.get("ecosystem") or "-"
    name = payload.get("name") or "-"
    ver = payload.get("resolvedVersion") or "-"
    latest = payload.get("latestVersion") or "-"
    dl = payload.get("monthlyDownloads")
    dl_str = f"{fmt_int(dl)}/mo ({fmt_compact_num(dl)})" if dl is not None else "N/A"
    lines = [
        f"=== Open-Source Package Health Audit: {eco}:{name}@{ver} ===",
        (
            f"Verdict        : {payload.get('verdict') or '-'} | "
            f"Health Score: {fmt_int(payload.get('healthScore'))}/100 | "
            f"Latest: {latest} ({fmt_bool(payload.get('isLatestVersion'), 'UP-TO-DATE', 'BEHIND')})"
        ),
        (
            f"License & Vulns: {fmt_list(payload.get('licenses'))} "
            f"({payload.get('licenseClassification') or '-'}) | "
            f"Advisories: {fmt_int(payload.get('advisoryCount'))} | "
            f"Deprecated: {fmt_bool(payload.get('isDeprecated'))}"
        ),
        (
            f"Adoption & Age : Downloads {dl_str} | "
            f"Published: {str(payload.get('publishedAt') or '-')[:10]} "
            f"({fmt_int(payload.get('daysSincePublish'))}d ago)"
        ),
        (
            f"Provenance     : Source Repo {payload.get('sourceRepo') or '-'} | "
            f"SLSA/Attestation: {fmt_bool(payload.get('hasProvenanceAttestation'))}"
        ),
    ]
    signals = payload.get("signals") or []
    if signals:
        lines.append("Health Signals:")
        for sig in signals:
            lines.append(f"  - {sig}")
    return "\n".join(lines)


def format_tree(payload: Dict[str, Any]) -> str:
    eco = payload.get("ecosystem") or "-"
    name = payload.get("name") or "-"
    ver = payload.get("version") or "-"
    lines = [
        f"=== Google deps.dev Transitive Dependency Tree: {eco}:{name}@{ver} ===",
        (
            f"Blast Radius   : {payload.get('blastRadiusTier') or '-'} | "
            f"Total Nodes: {fmt_int(payload.get('totalNodes'))} "
            f"(Direct: {fmt_int(payload.get('directCount'))} | "
            f"Transitive: {fmt_int(payload.get('transitiveCount'))})"
        ),
        (
            f"Graph Metrics  : Edges {fmt_int(payload.get('edgeCount'))} | "
            f"BFS Max Depth: {fmt_int(payload.get('maxDepth'))} | "
            f"Cycles: {fmt_bool(payload.get('cycleDetected'))}"
        ),
    ]
    rows: List[List[str]] = []
    for dep in payload.get("directDependencies") or []:
        if not isinstance(dep, dict):
            continue
        rows.append([
            str(dep.get("name") or "-"),
            str(dep.get("version") or "-"),
            str(dep.get("requirement") or "-"),
            str(dep.get("ecosystem") or eco),
        ])
    lines.append(render_table(["Direct Dependency", "Resolved Version", "Requirement", "Ecosystem"], rows))
    return "\n".join(lines)


def format_scorecard(payload: Dict[str, Any]) -> str:
    lines = [
        f"=== OpenSSF Security Scorecard Audit: {payload.get('repo', '-')} ===",
        (
            f"Overall Score  : {fmt_float(payload.get('score'), 1)}/10 "
            f"(Grade {payload.get('postureGrade') or '-'}) | "
            f"Scorecard: {payload.get('scorecardVersion') or '-'} | "
            f"Date: {str(payload.get('date') or '-')[:10]}"
        ),
        (
            f"Checks Summary : {fmt_int(payload.get('totalChecksCount'))} total "
            f"({fmt_int(payload.get('scoredChecksCount'))} scored) | "
            f"Weaknesses (<5): {fmt_int(payload.get('criticalWeaknessesCount'))} | "
            f"Strengths (>=8): {fmt_int(payload.get('strengthsCount'))}"
        ),
        f"Commit SHA     : {payload.get('commit') or '-'}",
    ]
    rows: List[List[str]] = []
    for chk in payload.get("checks") or []:
        if not isinstance(chk, dict):
            continue
        s = chk.get("score")
        score_str = "N/A" if chk.get("inconclusive") or (isinstance(s, (int, float)) and s < 0) else f"{s}/10"
        rows.append([
            str(chk.get("name") or "-"),
            score_str,
            truncate(chk.get("reason"), 62),
        ])
    lines.append(render_table(["Check (Lowest First)", "Score", "Reason"], rows))
    return "\n".join(lines)


def format_license(payload: Dict[str, Any]) -> str:
    summary = payload.get("summary") or {}
    lines = [
        f"=== Batch SPDX License & Copyleft Compliance Scan ({fmt_int(payload.get('packagesRequestedCount'))} pkgs) ===",
        (
            f"Legal Status   : {payload.get('legalApprovalStatus') or '-'} | "
            f"Permissive: {fmt_int(summary.get('permissiveCount'))} | "
            f"Weak Copyleft: {fmt_int(summary.get('weakCopyleftCount'))} | "
            f"Strong Copyleft: {fmt_int(summary.get('strongCopyleftCount'))} | "
            f"Unknown: {fmt_int(summary.get('unknownCount'))}"
        ),
    ]
    rows: List[List[str]] = []
    for pkg in payload.get("packages") or []:
        if not isinstance(pkg, dict):
            continue
        rows.append([
            f"{pkg.get('ecosystem') or '-'}:{pkg.get('name') or '-'}",
            str(pkg.get("resolvedVersion") or "-"),
            fmt_list(pkg.get("licenses"), max_items=3),
            str(pkg.get("classification") or "-"),
            fmt_int(pkg.get("advisoryCount")),
        ])
    lines.append(render_table(["Package", "Version", "SPDX Licenses", "Classification", "Advisories"], rows))
    return "\n".join(lines)


def format_downloads(payload: Dict[str, Any]) -> str:
    eco = payload.get("ecosystem") or "-"
    name = payload.get("name") or "-"
    monthly = payload.get("monthlyDownloads")
    lines = [
        f"=== Live Download Velocity & Typosquatting Guard: {eco}:{name} ===",
        (
            f"Monthly Volume : {fmt_int(monthly)} ({fmt_compact_num(monthly)}/mo) | "
            f"Daily Avg: {fmt_int(payload.get('dailyAverageDownloads'))} | "
            f"Weekly: {fmt_int(payload.get('weeklyDownloads'))}"
        ),
        (
            f"Adoption Tier  : {payload.get('adoptionTier') or '-'} | "
            f"Typosquat Flag: {fmt_bool(payload.get('typosquatRiskFlag'), 'FLAGGED!', 'CLEAN')} | "
            f"Lookalike Target: {payload.get('typosquatLookalikeTarget') or '-'}"
        ),
        f"Data Source    : {payload.get('source') or '-'}",
    ]
    if payload.get("recent90dDownloads") is not None or payload.get("totalAllTimeDownloads") is not None:
        lines.append(
            f"Crates.io Meta : 90d {fmt_int(payload.get('recent90dDownloads'))} | "
            f"All-Time {fmt_int(payload.get('totalAllTimeDownloads'))}"
        )
    return "\n".join(lines)


def format_triage(payload: Dict[str, Any]) -> str:
    eco = payload.get("ecosystem") or "-"
    name = payload.get("name") or "-"
    ver = payload.get("version") or "-"
    health = payload.get("packageHealth") or {}
    tree = payload.get("dependencyTree") or {}
    lic = payload.get("licenseCompliance") or {}
    dl = payload.get("downloadVelocity") or {}
    sc = payload.get("openssfScorecard") or {}
    brk = payload.get("scoreBreakdown") or {}

    sc_txt = (
        f"{fmt_float(sc.get('score'), 1)}/10 (Grade {sc.get('postureGrade') or '-'})"
        if sc.get("available")
        else "Not indexed"
    )
    dl_txt = (
        f"{fmt_compact_num(dl.get('monthlyDownloads'))}/mo ({dl.get('adoptionTier') or '-'})"
        if dl.get("available")
        else str(dl.get("adoptionTier") or "-")
    )
    tree_txt = (
        f"{fmt_int(tree.get('totalNodes'))} nodes "
        f"(direct={fmt_int(tree.get('directCount'))}, transitive={fmt_int(tree.get('transitiveCount'))}, "
        f"depth={fmt_int(tree.get('maxDepth'))}, {tree.get('blastRadiusTier') or '-'})"
        if tree.get("available")
        else "Unavailable"
    )

    lines = [
        f"=== AI-Agent Pre-Install Supply-Chain Gatekeeper: {eco}:{name}@{ver} ===",
        (
            f"Decision       : {payload.get('agentInstallDecision') or '-'} | "
            f"Trust Score: {fmt_int(payload.get('trustScore'))}/100 | "
            f"Latest: {payload.get('latestVersion') or '-'}"
        ),
        (
            f"Package Health : {health.get('verdict') or '-'} ({fmt_int(health.get('healthScore'))}/100) | "
            f"Advisories: {fmt_int(health.get('advisoryCount'))} | "
            f"Deprecated: {fmt_bool(health.get('isDeprecated'))}"
        ),
        f"Dependency Tree: {tree_txt}",
        (
            f"OpenSSF & SPDX : Scorecard {sc_txt} | "
            f"SPDX {fmt_list(lic.get('licenses'))} ({lic.get('classification') or '-'} / {lic.get('legalApprovalStatus') or '-'})"
        ),
        (
            f"Adoption Guard : {dl_txt} | "
            f"Typosquat Flag: {fmt_bool(dl.get('typosquatRiskFlag'), 'FLAGGED!', 'CLEAN')}"
        ),
    ]

    if isinstance(brk, dict) and brk:
        rows: List[List[str]] = []
        for label, key in [
            ("Security & Health", "securityAndHealth"),
            ("OpenSSF Scorecard", "openssfScorecard"),
            ("Adoption & Typosquat", "adoptionAndTyposquat"),
            ("SPDX License Safety", "licenseSafety"),
            ("Dependency Blast Radius", "dependencyBlastRadius"),
        ]:
            part = brk.get(key)
            if isinstance(part, dict):
                rows.append([label, f"{fmt_int(part.get('score'))}/{fmt_int(part.get('max'))}"])
        if rows:
            lines.append(render_table(["Gatekeeper Dimension", "Score"], rows))

    reasons = payload.get("decisionReasons") or []
    if reasons:
        lines.append("Decision Reasons:")
        for r in reasons:
            lines.append(f"  - {r}")
    return "\n".join(lines)


def _add_shared_flags(parser: argparse.ArgumentParser, is_subparser: bool = False) -> None:
    """Attach shared flags so they work before or after subcommand."""
    default_preview = argparse.SUPPRESS if is_subparser else False
    default_json = argparse.SUPPRESS if is_subparser else False
    default_base = argparse.SUPPRESS if is_subparser else DIRECT_BASE_URL
    default_webhook = argparse.SUPPRESS if is_subparser else None
    default_trial = argparse.SUPPRESS if is_subparser else False

    parser.add_argument(
        "--preview",
        action="store_true",
        default=default_preview,
        help="Force free zero-signup preview mode even if WEBIN_API_KEY or RAPIDAPI_KEY is set.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=default_json,
        help="Print raw structured JSON response instead of formatted tables.",
    )
    parser.add_argument(
        "--trial-key",
        action="store_true",
        default=default_trial,
        help="Mint a free 25-call/24h cross-gateway WEBIN_TRIAL_... key via POST /v1/trial-key (standalone or auto-used for the subcommand).",
    )
    parser.add_argument(
        "--base-url",
        default=default_base,
        help=f"Override direct edge worker URL (default: {DIRECT_BASE_URL}).",
    )
    parser.add_argument(
        "--webhook",
        default=default_webhook,
        help="Slack or Discord webhook URL to alert on BLOCK_REVIEW, COPYLEFT_BLOCKED, OUTDATED_OR_RISKY, or typosquatRiskFlag.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oss_gatekeeper.py",
        description=(
            "Open-Source Supply Chain, OpenSSF Scorecard, Google deps.dev Dependency Tree & "
            "SPDX License Gatekeeper CLI (Python stdlib-only, zero signup preview + instant --trial-key)."
        ),
    )
    _add_shared_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=False)

    p_health = sub.add_parser("health", help="Google deps.dev v3 + registry package health & adoption audit")
    p_health.add_argument("target", nargs="?", default=None, help="Ecosystem or package (e.g. npm lodash, pypi requests, cargo:serde)")
    p_health.add_argument("name", nargs="?", default=None, help="Package name when ecosystem is given first")
    p_health.add_argument("version", nargs="?", default=None, help="Optional exact version")
    p_health.add_argument("--ecosystem", "-e", dest="ecosystem_flag", default=None, help="Package ecosystem (npm, pypi, cargo, go, maven, nuget)")
    p_health.add_argument("--version", "-v", dest="version_flag", default=None, help="Optional exact package version")
    _add_shared_flags(p_health, is_subparser=True)

    p_tree = sub.add_parser("tree", help="Google deps.dev transitive dependency tree, BFS depth & blast radius")
    p_tree.add_argument("target", nargs="?", default=None, help="Ecosystem or package (default: npm express)")
    p_tree.add_argument("name", nargs="?", default=None, help="Package name when ecosystem is given first")
    p_tree.add_argument("version", nargs="?", default=None, help="Optional exact version")
    p_tree.add_argument("--ecosystem", "-e", dest="ecosystem_flag", default=None, help="Package ecosystem (default: npm)")
    p_tree.add_argument("--version", "-v", dest="version_flag", default=None, help="Optional exact package version")
    _add_shared_flags(p_tree, is_subparser=True)

    p_sc = sub.add_parser("scorecard", help="Live OpenSSF Security Scorecard 18-check posture grade (A-F)")
    p_sc.add_argument("repo", nargs="?", default="github.com/lodash/lodash", help="Repository (e.g. github.com/lodash/lodash or expressjs/express)")
    _add_shared_flags(p_sc, is_subparser=True)

    p_lic = sub.add_parser("license", help="Batch SPDX license & copyleft contagion compliance scanner (up to 15 pkgs)")
    p_lic.add_argument("packages_pos", nargs="?", default=None, help="Comma-separated packages (e.g. npm:lodash@4.17.21,pypi:requests,cargo:serde)")
    p_lic.add_argument("--packages", "-p", dest="packages_flag", default=None, help="Comma-separated package list")
    _add_shared_flags(p_lic, is_subparser=True)

    p_dl = sub.add_parser("downloads", help="Live npm/PyPI/crates.io download velocity & typosquatting risk detector")
    p_dl.add_argument("target", nargs="?", default=None, help="Ecosystem or package (e.g. npm lodash, pypi requests, cargo serde)")
    p_dl.add_argument("name", nargs="?", default=None, help="Package name when ecosystem is given first")
    p_dl.add_argument("--ecosystem", "-e", dest="ecosystem_flag", default=None, help="Package ecosystem (npm, pypi, cargo)")
    _add_shared_flags(p_dl, is_subparser=True)

    p_triage = sub.add_parser("triage", help="Unified AI-agent pre-install gatekeeper (ALLOW / ALLOW_WITH_WARNING / BLOCK_REVIEW)")
    p_triage.add_argument("target", nargs="?", default=None, help="Ecosystem or package (default: npm express)")
    p_triage.add_argument("name", nargs="?", default=None, help="Package name when ecosystem is given first")
    p_triage.add_argument("version", nargs="?", default=None, help="Optional exact version")
    p_triage.add_argument("--ecosystem", "-e", dest="ecosystem_flag", default=None, help="Package ecosystem (default: npm)")
    p_triage.add_argument("--version", "-v", dest="version_flag", default=None, help="Optional exact package version")
    _add_shared_flags(p_triage, is_subparser=True)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command and not args.trial_key:
        parser.print_help(sys.stderr)
        return 2

    client = OssSupplyChainClient(
        base_url=args.base_url,
        force_preview=bool(args.preview),
    )

    if args.trial_key:
        try:
            minted = client.mint_trial_key()
        except RuntimeError as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1
        if not args.command:
            if args.json:
                print(json.dumps(minted, indent=2, ensure_ascii=False))
            else:
                print(format_trial_key(minted))
            return 0
        if minted.get("apiKey"):
            client.api_key = str(minted["apiKey"]).strip()
            client.force_preview = False

    cmd = args.command
    try:
        if cmd == "health":
            eco, name, ver = parse_package_target(
                args.target,
                args.name,
                args.version,
                ecosystem_flag=args.ecosystem_flag,
                version_flag=args.version_flag,
                default_ecosystem="npm",
                default_name="lodash",
            )
            params: Dict[str, Any] = {"ecosystem": eco, "name": name}
            if ver:
                params["version"] = ver
            payload, raw = client.get("package-health", params)
            rendered = format_health(payload)
        elif cmd == "tree":
            eco, name, ver = parse_package_target(
                args.target,
                args.name,
                args.version,
                ecosystem_flag=args.ecosystem_flag,
                version_flag=args.version_flag,
                default_ecosystem="npm",
                default_name="express",
            )
            params = {"ecosystem": eco, "name": name}
            if ver:
                params["version"] = ver
            payload, raw = client.get("dependency-tree", params)
            rendered = format_tree(payload)
        elif cmd == "scorecard":
            payload, raw = client.get("openssf-scorecard", {"repo": args.repo})
            rendered = format_scorecard(payload)
        elif cmd == "license":
            pkgs = args.packages_flag or args.packages_pos or "npm:lodash@4.17.21,pypi:requests,cargo:serde"
            payload, raw = client.get("license-compliance", {"packages": pkgs})
            rendered = format_license(payload)
        elif cmd == "downloads":
            eco, name, _ = parse_package_target(
                args.target,
                args.name,
                None,
                ecosystem_flag=args.ecosystem_flag,
                default_ecosystem="npm",
                default_name="lodash",
            )
            payload, raw = client.get("download-velocity", {"ecosystem": eco, "name": name})
            rendered = format_downloads(payload)
        elif cmd == "triage":
            eco, name, ver = parse_package_target(
                args.target,
                args.name,
                args.version,
                ecosystem_flag=args.ecosystem_flag,
                version_flag=args.version_flag,
                default_ecosystem="npm",
                default_name="express",
            )
            params = {"ecosystem": eco, "name": name}
            if ver:
                params["version"] = ver
            payload, raw = client.get("supply-chain-triage", params)
            rendered = format_triage(payload)
        else:
            print(f"[ERROR] Unknown command: {cmd}", file=sys.stderr)
            return 2
    except RuntimeError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(raw, indent=2, ensure_ascii=False))
    else:
        print(rendered)
        print_upgrade_footer(client, payload)

    if args.webhook:
        triggers = extract_alert_triggers(cmd, payload)
        if should_alert_webhook(triggers):
            ok, status_msg = send_webhook_alert(
                args.webhook, cmd, triggers, rendered, payload
            )
            tag_str = "+".join(triggers)
            if ok:
                print(
                    f"[Webhook] Sent {tag_str} alert ({status_msg})",
                    file=sys.stderr,
                )
            else:
                print(
                    f"[Webhook] Failed to send {tag_str} alert ({status_msg})",
                    file=sys.stderr,
                )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
