#!/usr/bin/env python3
"""Real-Time Cloud, AI & SaaS Outage Radar, LLM Failover Health & Global Internet Disruption CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode calling /v1/preview/status/*,
or unlocks full uncapped 20-vendor Statuspage v2 feeds, automated AI agent LLM
failover routing, custom 1-10 vendor stack blast-radius scoring with Slack/PagerDuty
summaries, 50-incident cross-vendor feeds, Georgia Tech IODA API v2 global ISP/ASN
outage telemetry, and SSRF-hardened synthetic HTTPS endpoint probing (/v1/status/*)
automatically when WEBIN_API_KEY (free instant 25-call WEBIN_TRIAL_... key via
--trial-key or Polar $19/mo All-Access across all 118 Webin Studio APIs / 13
gateways) or RAPIDAPI_KEY is set.

Powered by Webin Studio Cloud, AI & SaaS Outage Radar API:
  https://webinstudio-cloud-status-api.thenthenthen.workers.dev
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

DIRECT_BASE_URL = "https://webinstudio-cloud-status-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "cloud-ai-saas-outage-radar-llm-failover-health-api.p.rapidapi.com"
RAPIDAPI_HUB_URL = "https://rapidapi.com/organization/webinstudio-plugins"
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_URL = "https://mcpize.com/marketplace"
PLAYGROUND_URL = "https://webinstudio-plugins.github.io/webin-studio-products/cloud-status-radar.html"
PRODUCTS_PORTAL_URL = "https://webinstudio-plugins.github.io/webin-studio-products/"
REGISTRY_SERVER_ID = "io.github.webinstudio-plugins/cloud-status-outage-mcp@1.0.0"
USER_AGENT = (
    "webinstudio-cloud-status-outage-radar/1.0.0 "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)

SUPPORTED_VENDORS = (
    "openai",
    "anthropic",
    "cloudflare",
    "vercel",
    "netlify",
    "digitalocean",
    "render",
    "hashicorp",
    "github",
    "sentry",
    "npm",
    "pypi",
    "linear",
    "atlassian",
    "discord",
    "stripe",
    "twilio",
    "supabase",
    "mongodb",
    "snowflake",
)

ALERT_VENDOR_OUTAGE = "VENDOR_OUTAGE"
ALERT_LLM_FAILOVER = "LLM_FAILOVER_RECOMMENDED"
ALERT_STACK_BLAST = "STACK_BLAST_RADIUS_DEGRADED"
ALERT_CRITICAL_INCIDENT = "CRITICAL_OR_MAJOR_INCIDENT"
ALERT_GLOBAL_OUTAGE = "GLOBAL_INTERNET_DISRUPTION"
ALERT_ENDPOINT_DOWN = "ENDPOINT_PROBE_DEGRADED"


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


def fmt_float(val: Any, decimals: int = 1, suffix: str = "") -> str:
    if val is None or val == "":
        return "-"
    try:
        return f"{float(val):.{decimals}f}{suffix}"
    except (TypeError, ValueError):
        return str(val)


def fmt_bool(val: Any, yes: str = "YES", no: str = "NO") -> str:
    if val is None:
        return "-"
    return yes if bool(val) else no


def fmt_list(vals: Any, max_items: int = 8) -> str:
    if not isinstance(vals, list) or not vals:
        return "-"
    cleaned = [str(v).strip() for v in vals if v is not None and str(v).strip() != ""]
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


class CloudStatusClient:
    """Zero-dependency HTTP client for Webin Studio Cloud, AI & SaaS Outage Radar API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        rapidapi_key: Optional[str] = None,
        rapidapi_host: Optional[str] = None,
        base_url: str = DIRECT_BASE_URL,
        force_preview: bool = False,
        timeout: int = 35,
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
            path = f"/v1/preview/status/{ep}"
            url = f"{self.base_url}{path}"
        elif mode in ("webin_api_key", "free_trial"):
            path = f"/v1/status/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/status/{ep}"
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
    """Return high-signal SRE/AI-Ops outage triggers for Slack/Discord alerts."""
    triggers: List[str] = []

    def _add(tag: str) -> None:
        if tag not in triggers:
            triggers.append(tag)

    # 1. Single-vendor outage
    status_verdict = str(payload.get("statusVerdict") or "").upper()
    if status_verdict in ("MINOR_OUTAGE", "MAJOR_OUTAGE", "CRITICAL_OUTAGE"):
        _add(ALERT_VENDOR_OUTAGE)

    # 2. AI failover / degraded AI stack
    routing_verdict = str(payload.get("routingVerdict") or "").upper()
    if routing_verdict in ("FAILOVER_RECOMMENDED", "MULTI_VENDOR_DEGRADED"):
        _add(ALERT_LLM_FAILOVER)

    # 3. Custom stack blast-radius degradation
    blast_tier = str(payload.get("blastRadiusTier") or "").upper()
    avail_score = payload.get("availabilityScore")
    if blast_tier in ("AMBER", "RED") or (
        isinstance(avail_score, (int, float)) and avail_score < 95
    ):
        _add(ALERT_STACK_BLAST)

    # 4. Cross-vendor critical or major active incidents
    sev = payload.get("severityBreakdown") if isinstance(payload.get("severityBreakdown"), dict) else {}
    crit_n = sev.get("critical") or 0
    maj_n = sev.get("major") or 0
    if (isinstance(crit_n, (int, float)) and crit_n > 0) or (
        isinstance(maj_n, (int, float)) and maj_n > 0
    ):
        _add(ALERT_CRITICAL_INCIDENT)

    # 5. Georgia Tech IODA global internet disruption
    stability_tier = str(payload.get("globalStabilityTier") or "").upper()
    if stability_tier in ("ELEVATED", "MAJOR_DISRUPTION"):
        _add(ALERT_GLOBAL_OUTAGE)

    # 6. Synthetic endpoint probe failure/degradation
    probe_verdict = str(payload.get("verdict") or "").upper()
    if probe_verdict in ("DOWN", "SLOW_DEGRADED", "CLIENT_ERROR") or payload.get("reachable") is False:
        _add(ALERT_ENDPOINT_DOWN)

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
    vendor_obj = payload.get("vendor")
    if isinstance(vendor_obj, dict) and vendor_obj.get("name"):
        target = str(vendor_obj["name"])
    elif payload.get("recommendedLlmProvider"):
        target = f"llm->{payload['recommendedLlmProvider']}"
    elif payload.get("blastRadiusTier"):
        target = f"stack:{payload['blastRadiusTier']}"
    elif payload.get("inputUrl"):
        target = str(payload["inputUrl"])
    elif payload.get("globalStabilityTier"):
        target = f"ioda:{payload['globalStabilityTier']}"
    else:
        target = str(payload.get("category") or "global")

    tags = "+".join(triggers)
    header = f"[Webin Cloud & AI Outage Radar Alert: {tags}] cmd={command} target={target}"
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


def print_upgrade_footer(client: CloudStatusClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "free_trial":
        remaining = client.last_response_headers.get("x-webin-trial-remaining")
        rem_text = f" ({remaining} trial calls remaining)" if remaining is not None else ""
        print(
            f"\n[Free Trial Mode{rem_text}] Using instant 25-call WEBIN_TRIAL_ key across all 13 gateways (118 APIs)."
        )
        print(
            f"  - Upgrade anytime to Polar $19/mo All-Access Pro Key (118 APIs, 10,000 calls/mo): {POLAR_PRO_URL}"
        )
        return

    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (trimmed incidents/IODA alerts/redirect trace). "
            "Unlock full 50-incident cross-vendor feeds, 10-vendor stack blast-radius alerts & 50-alert IODA telemetry:"
        )
        print("  - Instant Free 25-Call Trial Key (no card, 13 gateways / 118 APIs):    python status_radar.py --trial-key")
        print(f"  - Polar $19/mo All-Access Pro Key (118 APIs across 13 gateways):       {POLAR_PRO_URL}")
        print(f"  - Live Browser Playground #15 (Zero Signup + 1-Click Trial Key):       {PLAYGROUND_URL}")
        print(f"  - Official MCP Registry #15:                                           {REGISTRY_SERVER_ID}")
        print(f"  - RapidAPI Hub & MCPize Storefronts:                                   {RAPIDAPI_HUB_URL} | {MCPIZE_URL}")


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
        "  python status_radar.py failover",
        "  python status_radar.py stack openai,anthropic,stripe,github,cloudflare,vercel",
        "",
        f"Upgrade ($19/mo All-Access, 118 APIs): {POLAR_PRO_URL}",
    ]
    return "\n".join(lines)


def format_vendor(payload: Dict[str, Any]) -> str:
    v = payload.get("vendor") or {}
    comp = payload.get("componentSummary") or {}
    degraded = payload.get("degradedComponents") or []
    incidents = payload.get("activeIncidents") or []
    maint = payload.get("scheduledMaintenances") or []
    lines = [
        f"=== Vendor Real-Time Status: {v.get('name') or v.get('slug') or '-'} ({v.get('category') or '-'}) ===",
        (
            f"Verdict        : {payload.get('statusVerdict') or '-'} "
            f"(Indicator: {payload.get('indicator') or '-'}) | "
            f"Description: {payload.get('description') or '-'}"
        ),
        (
            f"Components     : {fmt_int(comp.get('operational'))}/{fmt_int(comp.get('total'))} operational "
            f"({fmt_float(comp.get('healthPct'), 1, '%')}) | "
            f"Degraded: {fmt_int(comp.get('degradedPerformance'))} | "
            f"Partial/Major: {fmt_int(comp.get('partialOutage'))}/{fmt_int(comp.get('majorOutage'))} | "
            f"Maint: {fmt_int(len(maint))}"
        ),
        (
            f"Status Page    : {payload.get('statusPageUrl') or v.get('statusPageUrl') or '-'} | "
            f"Updated: {payload.get('pageUpdatedAt') or payload.get('fetchedAt') or '-'}"
        ),
    ]
    if degraded:
        names = [f"{c.get('name')} ({c.get('status')})" for c in degraded if isinstance(c, dict)]
        lines.append(f"Degraded Parts : {fmt_list(names, max_items=6)}")

    rows: List[List[str]] = []
    for inc in incidents:
        if not isinstance(inc, dict):
            continue
        rows.append([
            str(inc.get("impact") or "-").upper(),
            str(inc.get("status") or "-"),
            truncate(inc.get("name"), 54),
            str(inc.get("updatedAt") or "-")[:19],
        ])
    lines.append(render_table(["Impact", "Status", "Active Incident", "Updated UTC"], rows))
    return "\n".join(lines)


def format_failover(payload: Dict[str, Any]) -> str:
    advice = payload.get("routingAdvice") or {}
    llm = payload.get("llmHealth") or {}
    oai = llm.get("openai") or {}
    ant = llm.get("anthropic") or {}
    lines = [
        "=== AI Agent Stack Health & Automated LLM Failover Router ===",
        (
            f"Routing Verdict: {payload.get('routingVerdict') or '-'} | "
            f"Recommended LLM: {str(payload.get('recommendedLlmProvider') or '-').upper()} | "
            f"Fallback LLM: {str(payload.get('fallbackLlmProvider') or '-').upper()}"
        ),
        (
            f"Stack Summary  : {fmt_int(payload.get('healthyCount'))}/{fmt_int(payload.get('totalVendorsChecked'))} healthy | "
            f"Degraded: {fmt_int(payload.get('degradedCount'))} | "
            f"Retry Backoff: {fmt_bool(advice.get('retryBackoffRecommended'))}"
        ),
        (
            f"LLM Telemetry  : OpenAI={oai.get('statusVerdict') or '-'} ({fmt_int(oai.get('activeIncidentCount'))} inc) | "
            f"Anthropic={ant.get('statusVerdict') or '-'} ({fmt_int(ant.get('activeIncidentCount'))} inc)"
        ),
        f"Routing Advice : {truncate(advice.get('summary'), 200)}",
    ]
    rows: List[List[str]] = []
    for v in payload.get("vendors") or []:
        if not isinstance(v, dict):
            continue
        top_inc = v.get("topIncident") if isinstance(v.get("topIncident"), dict) else None
        rows.append([
            str(v.get("name") or v.get("slug") or "-"),
            str(v.get("category") or "-"),
            str(v.get("statusVerdict") or "-"),
            fmt_int(v.get("activeIncidentCount")),
            fmt_int(v.get("degradedComponentCount")),
            f"{fmt_int(v.get('latencyMs'))} ms",
            truncate(top_inc.get("name") if top_inc else v.get("description"), 42),
        ])
    lines.append(
        render_table(
            ["Vendor", "Category", "Verdict", "Inc", "Degraded", "Latency", "Top Incident / Status"],
            rows,
        )
    )
    return "\n".join(lines)


def format_stack(payload: Dict[str, Any]) -> str:
    alert = payload.get("alertSummary") or {}
    lines = [
        "=== Custom Multi-Vendor Stack Health & Blast-Radius Monitor ===",
        (
            f"Availability   : {fmt_int(payload.get('availabilityScore'))}/100 | "
            f"Blast Radius: {payload.get('blastRadiusTier') or '-'} | "
            f"Healthy: {fmt_int(payload.get('healthyCount'))}/{fmt_int(payload.get('totalChecked'))}"
        ),
        (
            f"Impact Counts  : Affected Vendors={fmt_int(payload.get('affectedCount'))} | "
            f"Active Incidents={fmt_int(payload.get('totalActiveIncidents'))} | "
            f"Degraded Components={fmt_int(payload.get('totalDegradedComponents'))}"
        ),
        f"PagerDuty Note : {truncate(alert.get('pagerDutySummary') or alert.get('title'), 180)}",
    ]
    rows: List[List[str]] = []
    for v in payload.get("vendors") or []:
        if not isinstance(v, dict):
            continue
        top_inc = v.get("topIncident") if isinstance(v.get("topIncident"), dict) else None
        rows.append([
            str(v.get("name") or v.get("slug") or "-"),
            str(v.get("category") or "-"),
            str(v.get("statusVerdict") or "-"),
            fmt_int(v.get("activeIncidentCount")),
            fmt_int(v.get("degradedComponentCount")),
            truncate(top_inc.get("name") if top_inc else v.get("description"), 46),
        ])
    lines.append(
        render_table(
            ["Vendor", "Category", "Verdict", "Inc", "Degraded", "Live Signal"],
            rows,
        )
    )
    return "\n".join(lines)


def format_incidents(payload: Dict[str, Any]) -> str:
    sev = payload.get("severityBreakdown") or {}
    lines = [
        f"=== Cross-Vendor Active Incidents Feed (Category: {payload.get('category') or 'all'}) ===",
        (
            f"Scan Coverage  : {fmt_int(payload.get('vendorsReachable'))}/{fmt_int(payload.get('vendorsScanned'))} reachable | "
            f"Vendors Affected: {fmt_int(payload.get('vendorsWithActiveIncidents'))} | "
            f"Active Incidents: {fmt_int(payload.get('totalActiveIncidents'))} (showing {fmt_int(payload.get('returnedCount'))})"
        ),
        (
            f"Severity Mix   : Critical={fmt_int(sev.get('critical'))} | "
            f"Major={fmt_int(sev.get('major'))} | "
            f"Minor={fmt_int(sev.get('minor'))} | "
            f"Maintenance={fmt_int(sev.get('maintenance'))}"
        ),
    ]
    rows: List[List[str]] = []
    for inc in payload.get("incidents") or []:
        if not isinstance(inc, dict):
            continue
        rows.append([
            str(inc.get("severity") or "-").upper(),
            str(inc.get("vendorName") or inc.get("vendorSlug") or "-"),
            str(inc.get("status") or "-"),
            truncate(inc.get("title"), 52),
            str(inc.get("updatedAt") or "-")[:19],
        ])
    lines.append(render_table(["Severity", "Vendor", "Status", "Incident Title", "Updated UTC"], rows))
    return "\n".join(lines)


def format_outages(payload: Dict[str, Any]) -> str:
    s = payload.get("summary") or {}
    lines = [
        "=== Georgia Tech IODA API v2 Global Internet Outage Radar ===",
        (
            f"Global Tier    : {payload.get('globalStabilityTier') or '-'} | "
            f"Window: {fmt_int(payload.get('windowHours'))}h | "
            f"Entity Filter: {payload.get('entityTypeFilter') or 'all'} | "
            f"Alerts: {fmt_int(payload.get('returnedCount'))}/{fmt_int(payload.get('totalAlertsFetched'))}"
        ),
        (
            f"Severity Counts: Critical={fmt_int(s.get('criticalCount'))} | "
            f"Warning={fmt_int(s.get('warningCount'))} | "
            f"Affected Countries={fmt_list(payload.get('affectedCountries'), max_items=6)} | "
            f"Affected ASNs={fmt_int(s.get('affectedAsnsCount'))}"
        ),
    ]
    rows: List[List[str]] = []
    for a in payload.get("alerts") or []:
        if not isinstance(a, dict):
            continue
        rows.append([
            str(a.get("severity") or "-").upper(),
            str(a.get("entityType") or "-").upper(),
            truncate(a.get("entityName") or a.get("entityCode"), 28),
            str(a.get("datasource") or "-"),
            fmt_float(a.get("dropPct"), 1, "%"),
            str(a.get("isoTime") or "-")[:19],
        ])
    lines.append(render_table(["Severity", "Type", "Entity / ASN / Region", "Source", "Drop %", "UTC Time"], rows))
    return "\n".join(lines)


def format_probe(payload: Dict[str, Any]) -> str:
    lines = [
        f"=== SSRF-Hardened Synthetic HTTPS Endpoint Probe: {payload.get('inputUrl') or '-'} ===",
        (
            f"Verdict        : {payload.get('verdict') or '-'} | "
            f"Reachable: {fmt_bool(payload.get('reachable'))} | "
            f"HTTP {fmt_int(payload.get('httpStatus'))} ({payload.get('statusText') or '-'}) | "
            f"TLS HTTPS: {fmt_bool(payload.get('tlsHttps'))}"
        ),
        (
            f"Latency & Edge : TTFB {fmt_int(payload.get('ttfbMs'))} ms | "
            f"Total {fmt_int(payload.get('totalLatencyMs'))} ms | "
            f"Redirects: {fmt_int(payload.get('redirectHops'))} | "
            f"CDN/Edge: {payload.get('cdnEdgeDetected') or '-'}"
        ),
        f"Final URL      : {payload.get('finalUrl') or '-'}",
    ]
    rows: List[List[str]] = []
    for h in payload.get("hops") or []:
        if not isinstance(h, dict):
            continue
        rows.append([
            f"#{fmt_int(h.get('hop'))}",
            f"HTTP {fmt_int(h.get('httpStatus'))}",
            f"{fmt_int(h.get('ttfbMs'))} ms",
            truncate(h.get("url"), 62),
        ])
    lines.append(render_table(["Hop", "HTTP Status", "TTFB", "URL"], rows))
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
        help="Slack or Discord webhook URL to alert on vendor outages, LLM failover triggers, AMBER/RED stack blast radius, critical/major incidents, IODA disruptions, or endpoint probe failures.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="status_radar.py",
        description=(
            "Real-Time Cloud, AI & SaaS Outage Radar, LLM Failover Health, Multi-Vendor Stack "
            "Blast-Radius Monitor, Georgia Tech IODA v2 Internet Outages & SSRF-Hardened Endpoint "
            "Probe CLI (Python stdlib-only, zero signup preview + instant --trial-key)."
        ),
    )
    _add_shared_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=False)

    p_vendor = sub.add_parser("vendor", help="Single-vendor real-time status across 20 Cloud/AI/SaaS providers")
    p_vendor.add_argument("slug", nargs="?", default="openai", help="Vendor slug (default: openai; e.g. anthropic, github, cloudflare, stripe, vercel, supabase)")
    _add_shared_flags(p_vendor, is_subparser=True)

    p_failover = sub.add_parser("failover", help="AI agent stack health & automated OpenAI/Anthropic LLM failover routing verdict")
    p_failover.add_argument("--preferred-llm", dest="preferred_llm", choices=("anthropic", "openai"), default="anthropic", help="Tie-breaker LLM provider when both are healthy (default: anthropic)")
    _add_shared_flags(p_failover, is_subparser=True)

    p_stack = sub.add_parser("stack", help="Custom 1-10 vendor stack availability score (0-100) & blast-radius tier")
    p_stack.add_argument("vendors", nargs="?", default="openai,anthropic,stripe,github,cloudflare,vercel", help="Comma-separated list of 1-10 vendor slugs")
    _add_shared_flags(p_stack, is_subparser=True)

    p_inc = sub.add_parser("incidents", help="Severity-sorted active incidents feed across 20 Cloud/AI/SaaS vendors")
    p_inc.add_argument("--category", choices=("all", "ai", "cloud", "devtools", "payments", "databases"), default="all", help="Vendor category filter (default: all)")
    p_inc.add_argument("--limit", type=int, default=None, help="Maximum active incidents to return (1-50)")
    _add_shared_flags(p_inc, is_subparser=True)

    p_out = sub.add_parser("outages", help="Global ISP, ASN & country internet outage alerts (Georgia Tech IODA API v2)")
    p_out.add_argument("--hours", type=int, default=24, help="Lookback window in hours (1-168, default: 24)")
    p_out.add_argument("--limit", type=int, default=None, help="Maximum outage alerts to return (1-50)")
    p_out.add_argument("--entity-type", dest="entity_type", choices=("all", "country", "asn", "region"), default="all", help="Entity filter (default: all)")
    _add_shared_flags(p_out, is_subparser=True)

    p_probe = sub.add_parser("probe", help="SSRF-hardened synthetic HTTPS endpoint health probe with TTFB & CDN detection")
    p_probe.add_argument("url", nargs="?", default="https://stripe.com", help="Public HTTP/HTTPS URL to probe (default: https://stripe.com)")
    _add_shared_flags(p_probe, is_subparser=True)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)

    client = CloudStatusClient(
        base_url=args.base_url,
        force_preview=bool(args.preview),
    )

    # Standalone --trial-key minting or pre-command trial provisioning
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
        if minted.get("apiKey") and not args.preview:
            client.api_key = str(minted["apiKey"])
            client.force_preview = False

    if not args.command:
        parser.print_help(sys.stderr)
        return 2

    endpoint_map = {
        "vendor": ("vendor", {"vendor": getattr(args, "slug", "openai")}, format_vendor),
        "failover": ("ai-failover", {"preferred_llm": getattr(args, "preferred_llm", "anthropic")}, format_failover),
        "stack": ("stack-health", {"vendors": getattr(args, "vendors", "openai,anthropic,stripe,github,cloudflare,vercel")}, format_stack),
        "incidents": (
            "incidents-feed",
            {"category": getattr(args, "category", "all"), "limit": getattr(args, "limit", None)},
            format_incidents,
        ),
        "outages": (
            "internet-outages",
            {
                "hours": getattr(args, "hours", 24),
                "limit": getattr(args, "limit", None),
                "entity_type": getattr(args, "entity_type", "all"),
            },
            format_outages,
        ),
        "probe": ("endpoint-probe", {"url": getattr(args, "url", "https://stripe.com")}, format_probe),
    }

    ep, params, formatter = endpoint_map[args.command]
    try:
        payload, raw = client.get(ep, params)
    except RuntimeError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    rendered = formatter(payload)
    if args.json:
        print(json.dumps(raw, indent=2, ensure_ascii=False))
    else:
        print(rendered)
        print_upgrade_footer(client, payload)

    if args.webhook:
        triggers = extract_alert_triggers(args.command, payload)
        if should_alert_webhook(triggers):
            ok, status_msg = send_webhook_alert(args.webhook, args.command, triggers, rendered, payload)
            tag_str = ",".join(triggers)
            if ok:
                print(f"[WEBHOOK SENT] triggers={tag_str} ({status_msg})", file=sys.stderr)
            else:
                print(f"[WEBHOOK FAILED] triggers={tag_str} ({status_msg})", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
