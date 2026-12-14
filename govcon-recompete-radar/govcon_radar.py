#!/usr/bin/env python3
"""US Federal Contracts, Defense Awards, GovCon Recompete Radar & Federal Register CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode calling /v1/preview/govcon/*,
or unlocks full uncapped USASpending.gov v2 & Federal Register API v1 datasets (/v1/govcon/*)
automatically when WEBIN_API_KEY (Polar $19/mo All-Access across all 70 Webin Studio APIs)
or RAPIDAPI_KEY is set.

Powered by Webin Studio US Federal Contracts, Defense Awards & GovCon Intelligence API:
  https://webinstudio-govcon-intel-api.thenthenthen.workers.dev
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

DIRECT_BASE_URL = "https://webinstudio-govcon-intel-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "us-federal-contracts-defense-awards-govcon-api.p.rapidapi.com"
RAPIDAPI_STOREFRONT_URL = (
    "https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default"
    "/api/us-federal-contracts-defense-awards-govcon-api"
)
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_URL = "https://mcpize.com/mcp/us-federal-contracts-govcon-mcp"
PLAYGROUND_URL = "https://webinstudio-plugins.github.io/webin-studio-products/govcon-radar.html"
PRODUCTS_PORTAL_URL = "https://webinstudio-plugins.github.io/webin-studio-products/"
USER_AGENT = (
    "webinstudio-govcon-recompete-radar/1.0.0 "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)
ALERT_URGENCY = "IMMINENT_30D"
ALERT_SIZE_TIER = "MEGA_100M"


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
        return f"{int(val):,}"
    except (TypeError, ValueError):
        return str(val)


def fmt_usd(val: Any) -> str:
    if val is None or val == "":
        return "-"
    try:
        n = float(val)
    except (TypeError, ValueError):
        return str(val)
    sign = "-" if n < 0 else ""
    a = abs(n)
    if a >= 1e12:
        return f"{sign}${a / 1e12:.2f}T"
    if a >= 1e9:
        return f"{sign}${a / 1e9:.2f}B"
    if a >= 1e6:
        return f"{sign}${a / 1e6:.2f}M"
    if a >= 1e3:
        return f"{sign}${a / 1e3:.1f}K"
    return f"{sign}${a:,.0f}"


def fmt_pct(val: Any) -> str:
    if val is None or val == "":
        return "-"
    try:
        return f"{float(val):.2f}%"
    except (TypeError, ValueError):
        return str(val)


def truncate(text: Any, max_len: int) -> str:
    if text is None:
        return "-"
    if isinstance(text, list):
        items = []
        for x in text:
            if isinstance(x, dict):
                label = x.get("name") or x.get("slug") or x.get("agencyName")
                if label:
                    items.append(str(label))
            elif x:
                items.append(str(x))
        text = ", ".join(items)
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


class GovConRadarClient:
    """Zero-dependency HTTP client for Webin Studio US Federal Contracts & GovCon Intel API."""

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

    @property
    def auth_mode(self) -> str:
        if self.force_preview:
            return "preview"
        if self.api_key:
            return "webin_api_key"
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
            path = f"/v1/preview/govcon/{ep}"
            url = f"{self.base_url}{path}"
        elif mode == "webin_api_key":
            path = f"/v1/govcon/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/govcon/{ep}"
            url = f"https://{self.rapidapi_host}{path}"
            headers["X-RapidAPI-Key"] = self.rapidapi_key
            headers["X-RapidAPI-Host"] = self.rapidapi_host

        if qs:
            url = f"{url}?{qs}"
        return url, headers

    def get(self, endpoint: str, params: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        url, headers = self.build_request(endpoint, params)
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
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
    """Return high-signal GovCon alert tags (IMMINENT_30D and/or MEGA_100M) if present."""
    triggers: List[str] = []

    def _add(tag: str) -> None:
        if tag not in triggers:
            triggers.append(tag)

    records: List[Dict[str, Any]] = []
    if command == "expiring":
        urgency = payload.get("urgencySummary") or {}
        if isinstance(urgency, dict) and (urgency.get("imminent30d") or 0) > 0:
            _add(ALERT_URGENCY)
        records = [r for r in (payload.get("contracts") or []) if isinstance(r, dict)]
    elif command == "awards":
        tiers = payload.get("sizeTierBreakdown") or {}
        if isinstance(tiers, dict) and (tiers.get("mega100m") or 0) > 0:
            _add(ALERT_SIZE_TIER)
        records = [r for r in (payload.get("awards") or []) if isinstance(r, dict)]
    elif command == "contractor":
        records = [r for r in (payload.get("largestContracts") or []) if isinstance(r, dict)]
    elif command == "top":
        records = [r for r in (payload.get("contractors") or []) if isinstance(r, dict)]

    for rec in records:
        if str(rec.get("recompeteUrgency") or "").upper() == ALERT_URGENCY:
            _add(ALERT_URGENCY)
        days_rem = rec.get("daysRemaining")
        if rec.get("isActive") is True and isinstance(days_rem, (int, float)) and 0 <= days_rem <= 30:
            _add(ALERT_URGENCY)
        if str(rec.get("sizeTier") or "").upper() == ALERT_SIZE_TIER:
            _add(ALERT_SIZE_TIER)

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
    filters = payload.get("filters") or {}
    target = (
        payload.get("query")
        or filters.get("recipient")
        or (",".join(filters.get("naicsCodes") or []) if isinstance(filters.get("naicsCodes"), list) else None)
        or filters.get("agency")
        or command
    )
    tags = "+".join(triggers)
    header = f"[Webin GovCon Radar Alert: {tags}] cmd={command} target={target}"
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


def print_upgrade_footer(client: GovConRadarClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (capped at top 3 records). "
            "Unlock uncapped 50-record USASpending.gov v2 awards, recompete radar & Federal Register feeds:"
        )
        print(f"  - Polar $19/mo All-Access Pro Key (70 APIs across 5 gateways, WEBIN_API_KEY): {POLAR_PRO_URL}")
        print(f"  - RapidAPI #9 (US Federal Contracts & GovCon API, RAPIDAPI_KEY):              {RAPIDAPI_STOREFRONT_URL}")
        print(f"  - Live Browser Playground (Zero Signup):                                      {PLAYGROUND_URL}")
        print(f"  - MCPize Storefronts (Claude/Cursor/VS Code MCP):                             {MCPIZE_URL}")


def format_awards(payload: Dict[str, Any]) -> str:
    win = payload.get("window") or {}
    flt = payload.get("filters") or {}
    tiers = payload.get("sizeTierBreakdown") or {}
    naics_str = ",".join(flt.get("naicsCodes") or []) if isinstance(flt.get("naicsCodes"), list) else "ALL"
    lines = [
        (
            f"=== US Federal Prime Contracts & Defense Awards Search "
            f"({win.get('startDate', '-')} -> {win.get('endDate', '-')}) ==="
        ),
        (
            f"Recipient: {flt.get('recipient') or 'ALL'} | Agency: {flt.get('agency') or 'ALL'} | "
            f"NAICS: {naics_str or 'ALL'} | Returned: {payload.get('awardsCount', len(payload.get('awards') or []))} | "
            f"Total Value: {fmt_usd(payload.get('totalReturnedValueUsd'))}"
        ),
        (
            f"Size Tiers: MEGA_100M={tiers.get('mega100m', 0)} | LARGE_10M={tiers.get('large10m', 0)} | "
            f"MID_1M={tiers.get('mid1m', 0)} | SMALL={tiers.get('small', 0)}"
        ),
    ]
    rows: List[List[str]] = []
    for a in payload.get("awards") or []:
        agency_txt = a.get("awardingSubAgency") or a.get("awardingAgency") or "-"
        days_rem = a.get("daysRemaining")
        days_txt = f"{days_rem}d" if days_rem is not None else "-"
        rows.append([
            str(a.get("awardId") or "-"),
            truncate(a.get("recipientName"), 24),
            truncate(agency_txt, 24),
            fmt_usd(a.get("obligatedUsd")),
            str(a.get("sizeTier") or "-"),
            str(a.get("endDate") or "-")[:10],
            days_txt,
            str(a.get("naicsCode") or "-"),
            truncate(a.get("description"), 34),
        ])
    lines.append(
        render_table(
            ["Award ID", "Recipient", "Sub-Agency", "Obligated", "Tier", "End Date", "Days", "NAICS", "Description"],
            rows,
        )
    )
    return "\n".join(lines)


def format_expiring(payload: Dict[str, Any]) -> str:
    win = payload.get("window") or {}
    flt = payload.get("filters") or {}
    urg = payload.get("urgencySummary") or {}
    naics_str = ",".join(flt.get("naicsCodes") or []) if isinstance(flt.get("naicsCodes"), list) else "ALL"
    lines = [
        (
            f"=== GovCon Recompete Radar: Expiring Federal Prime Contracts "
            f"({win.get('startDate', '-')} -> {win.get('endDate', '-')}, {win.get('monthsAhead', '-')}mo) ==="
        ),
        (
            f"Agency: {flt.get('agency') or 'ALL'} | NAICS: {naics_str or 'ALL'} | "
            f"Scanned Active: {fmt_int(payload.get('scannedActiveAwardsCount'))} | "
            f"Matching Expiring: {fmt_int(payload.get('totalMatchingExpiringFound'))} | "
            f"Shown Value: {fmt_usd(payload.get('totalExpiringValueUsd'))}"
        ),
        (
            f"Urgency: IMMINENT_30D={urg.get('imminent30d', 0)} | "
            f"NEAR_TERM_90D={urg.get('nearTerm90d', 0)} | "
            f"PIPELINE_180D={urg.get('pipeline180d', 0)} | "
            f"EXTENDED={urg.get('extendedPipeline', 0)}"
        ),
    ]
    rows: List[List[str]] = []
    for c in payload.get("contracts") or []:
        agency_txt = c.get("awardingSubAgency") or c.get("awardingAgency") or "-"
        d_exp = c.get("daysUntilExpiration")
        d_txt = f"{d_exp}d" if d_exp is not None else "-"
        rows.append([
            str(c.get("awardId") or "-"),
            truncate(c.get("recipientName"), 22),
            truncate(agency_txt, 22),
            fmt_usd(c.get("obligatedUsd")),
            str(c.get("sizeTier") or "-"),
            str(c.get("endDate") or "-")[:10],
            d_txt,
            str(c.get("recompeteUrgency") or "-"),
            str(c.get("naicsCode") or "-"),
            truncate(c.get("description"), 30),
        ])
    lines.append(
        render_table(
            ["Award ID", "Incumbent", "Sub-Agency", "Obligated", "Tier", "Expires", "Left", "Urgency", "NAICS", "Description"],
            rows,
        )
    )
    return "\n".join(lines)


def format_contractor(payload: Dict[str, Any]) -> str:
    win = payload.get("window") or {}
    top_agencies = payload.get("topAwardingAgencies") or []
    top_naics = payload.get("primaryNaicsCodes") or []
    agency_summary = ", ".join(
        f"{a.get('agencyCode') or a.get('agencyName')} ({fmt_pct(a.get('sharePct'))})"
        for a in top_agencies[:3]
        if isinstance(a, dict)
    ) or "-"
    naics_summary = ", ".join(
        f"{n.get('naicsCode')} ({fmt_pct(n.get('sharePct'))})"
        for n in top_naics[:3]
        if isinstance(n, dict)
    ) or "-"
    lines = [
        (
            f"=== Federal Prime Contractor 360 Profile: {payload.get('query', '-')} "
            f"({win.get('startDate', '-')} -> {win.get('endDate', '-')}) ==="
        ),
        (
            f"Total Recent Obligations: {fmt_usd(payload.get('totalRecentObligationsUsd'))} | "
            f"Award Count: {fmt_int(payload.get('contractAwardCount'))} | "
            f"Matched Legal Entities: {fmt_int(payload.get('matchedEntitiesCount'))}"
        ),
        f"Top Awarding Agencies   : {agency_summary}",
        f"Primary NAICS Codes     : {naics_summary}",
    ]
    rows: List[List[str]] = []
    for c in payload.get("largestContracts") or []:
        agency_txt = c.get("awardingSubAgency") or c.get("awardingAgency") or "-"
        rows.append([
            str(c.get("awardId") or "-"),
            truncate(c.get("recipientName"), 24),
            truncate(agency_txt, 24),
            fmt_usd(c.get("obligatedUsd")),
            str(c.get("sizeTier") or "-"),
            str(c.get("endDate") or "-")[:10],
            str(c.get("naicsCode") or "-"),
            truncate(c.get("description"), 34),
        ])
    lines.append(
        render_table(
            ["Award ID", "Entity", "Sub-Agency", "Obligated", "Tier", "End Date", "NAICS", "Description"],
            rows,
        )
    )
    return "\n".join(lines)


def format_top(payload: Dict[str, Any]) -> str:
    win = payload.get("window") or {}
    flt = payload.get("filters") or {}
    naics_str = ",".join(flt.get("naicsCodes") or []) if isinstance(flt.get("naicsCodes"), list) else "ALL"
    lines = [
        (
            f"=== Top US Federal Prime Contractors Leaderboard "
            f"({win.get('startDate', '-')} -> {win.get('endDate', '-')}) ==="
        ),
        (
            f"Agency: {flt.get('agency') or 'ALL'} | NAICS: {naics_str or 'ALL'} | "
            f"Category Total: {fmt_usd(payload.get('totalCategoryObligatedUsd'))} | "
            f"Top Returned: {fmt_usd(payload.get('topContractorsObligatedUsd'))} "
            f"({fmt_pct(payload.get('topContractorsSharePct'))})"
        ),
    ]
    rows: List[List[str]] = []
    for c in payload.get("contractors") or []:
        rows.append([
            f"#{c.get('rank', '-')}",
            truncate(c.get("recipientName"), 38),
            str(c.get("recipientUei") or "-"),
            fmt_usd(c.get("obligatedUsd")),
            fmt_pct(c.get("marketSharePct")),
            str(c.get("sizeTier") or "-"),
        ])
    lines.append(
        render_table(
            ["Rank", "Prime Contractor", "UEI", "Obligated USD", "Market Share", "Size Tier"],
            rows,
        )
    )
    return "\n".join(lines)


def format_agencies(payload: Dict[str, Any]) -> str:
    flt = payload.get("filters") or {}
    summary = payload.get("returnedSummary") or {}
    lines = [
        (
            f"=== US Federal Agency Budget Authority, Obligations & Outlays "
            f"(FY{payload.get('activeFiscalYear', '-')} Q{payload.get('activeFiscalQuarter', '-')}) ==="
        ),
        (
            f"Query: {flt.get('query') or 'ALL'} | "
            f"Matching: {fmt_int(payload.get('matchingAgenciesCount'))} / "
            f"{fmt_int(payload.get('totalAgenciesInRegistry'))} Agencies | "
            f"Total Federal Budget: {fmt_usd(payload.get('totalFederalBudgetAuthorityUsd'))} | "
            f"Returned Auth: {fmt_usd(summary.get('budgetAuthorityUsd'))}"
        ),
    ]
    rows: List[List[str]] = []
    for a in payload.get("agencies") or []:
        rows.append([
            str(a.get("abbreviation") or "-"),
            truncate(a.get("agencyName"), 34),
            fmt_usd(a.get("budgetAuthorityUsd")),
            fmt_usd(a.get("obligatedUsd")),
            fmt_usd(a.get("outlayUsd")),
            fmt_pct(a.get("obligationRatePct")),
            fmt_pct(a.get("outlayRatePct")),
            fmt_pct(a.get("budgetSharePct")),
        ])
    lines.append(
        render_table(
            ["Abbr", "Federal Agency", "Budget Auth", "Obligated", "Outlays", "Oblig %", "Outlay %", "Fed Share"],
            rows,
        )
    )
    return "\n".join(lines)


def format_regulations(payload: Dict[str, Any]) -> str:
    flt = payload.get("filters") or {}
    types_str = ",".join(flt.get("types") or []) if isinstance(flt.get("types"), list) else "ALL"
    lines = [
        f"=== US Federal Register Regulatory Intelligence: {flt.get('query') or 'ALL'} ===",
        (
            f"Types: {types_str} | Agency: {flt.get('agency') or 'ALL'} | "
            f"Total Matches: {fmt_int(payload.get('totalMatches'))} | "
            f"Returned: {payload.get('documentsCount', len(payload.get('documents') or []))} | "
            f"Open for Comment: {fmt_int(payload.get('openForCommentCount'))}"
        ),
    ]
    rows: List[List[str]] = []
    for d in payload.get("documents") or []:
        c_status = str(d.get("commentStatus") or "-")
        c_days = d.get("commentDaysRemaining")
        if c_status == "OPEN" and c_days is not None:
            c_status = f"OPEN ({c_days}d)"
        rows.append([
            str(d.get("documentNumber") or "-"),
            str(d.get("type") or "-"),
            str(d.get("publicationDate") or "-")[:10],
            c_status,
            truncate(d.get("agencies"), 30),
            truncate(d.get("title"), 48),
        ])
    lines.append(
        render_table(
            ["Doc #", "Type", "Published", "Comments", "Agencies", "Title"],
            rows,
        )
    )
    return "\n".join(lines)


def _add_shared_flags(parser: argparse.ArgumentParser, is_subparser: bool = False) -> None:
    """Attach --preview, --json, --base-url, and --webhook so they work before or after subcommand."""
    default_preview = argparse.SUPPRESS if is_subparser else False
    default_json = argparse.SUPPRESS if is_subparser else False
    default_base = argparse.SUPPRESS if is_subparser else DIRECT_BASE_URL
    default_webhook = argparse.SUPPRESS if is_subparser else None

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
        "--base-url",
        default=default_base,
        help=f"Override API base URL (default: {DIRECT_BASE_URL}).",
    )
    parser.add_argument(
        "--webhook",
        default=default_webhook,
        help="Optional Slack/Discord webhook URL alerted automatically on IMMINENT_30D or MEGA_100M contracts.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="govcon_radar.py",
        description=(
            "Zero-dependency CLI for US Federal Contracts, Defense Prime Awards, "
            "GovCon Recompete Radar, Prime Contractor 360 Profiles, Federal Agency Budgets, "
            "and Federal Register Regulatory Intelligence (USASpending.gov v2 + Federal Register v1)."
        ),
    )
    _add_shared_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=True)

    p_aw = sub.add_parser("awards", help="Search US federal prime contracts & defense awards")
    p_aw.add_argument("recipient", nargs="?", default="Palantir", help="Contractor/recipient name (default: Palantir)")
    p_aw.add_argument("--agency", default="Department of Defense", help="Awarding agency or abbr (e.g. DoD, NASA, DHS)")
    p_aw.add_argument("--keyword", default=None, help="Contract scope keyword (e.g. AI, cloud, cybersecurity)")
    p_aw.add_argument("--naics", default=None, help="Comma-separated NAICS code(s) (e.g. 541511,541715)")
    p_aw.add_argument("--min-amount", type=float, default=None, help="Minimum obligated USD value")
    p_aw.add_argument("--days-back", type=int, default=365, help="Lookback window in days (default: 365)")
    p_aw.add_argument("--sort-by", default="amount", choices=["amount", "startDate", "endDate"], help="Sort order")
    p_aw.add_argument("--limit", type=int, default=15, help="Max awards (default: 15; preview caps at 3)")
    _add_shared_flags(p_aw, is_subparser=True)

    p_exp = sub.add_parser("expiring", help="GovCon Recompete Radar: soonest-expiring active prime contracts")
    p_exp.add_argument("naics", nargs="?", default="541511", help="NAICS code(s) (default: 541511 Custom Programming)")
    p_exp.add_argument("--agency", default="Department of Defense", help="Awarding agency (default: Department of Defense)")
    p_exp.add_argument("--recipient", default=None, help="Optional incumbent contractor filter")
    p_exp.add_argument("--keyword", default=None, help="Optional scope keyword filter")
    p_exp.add_argument("--months", "--months-ahead", dest="months_ahead", type=int, default=6, help="Months ahead (1-24, default: 6)")
    p_exp.add_argument("--min-amount", type=float, default=1000000, help="Min contract value USD (default: 1000000)")
    p_exp.add_argument("--limit", type=int, default=15, help="Max expiring contracts (default: 15; preview caps at 3)")
    _add_shared_flags(p_exp, is_subparser=True)

    p_con = sub.add_parser("contractor", help="360-degree US federal prime contractor obligations & awards profile")
    p_con.add_argument("name", nargs="?", default="Palantir", help="Contractor name (e.g. Palantir, SpaceX, Lockheed Martin)")
    p_con.add_argument("--days-back", type=int, default=365, help="Lookback window in days (default: 365)")
    p_con.add_argument("--limit", type=int, default=10, help="Max largest active contracts (default: 10; preview caps at 3)")
    _add_shared_flags(p_con, is_subparser=True)

    p_top = sub.add_parser("top", help="Top US federal prime contractors leaderboard with market share %")
    p_top.add_argument("agency", nargs="?", default="Department of Defense", help="Federal agency or abbr (default: Department of Defense)")
    p_top.add_argument("--naics", default="541511", help="NAICS code(s) (default: 541511)")
    p_top.add_argument("--keyword", default=None, help="Optional procurement keyword")
    p_top.add_argument("--days-back", type=int, default=365, help="Lookback window in days (default: 365)")
    p_top.add_argument("--limit", type=int, default=15, help="Max ranked contractors (default: 15; preview caps at 3)")
    _add_shared_flags(p_top, is_subparser=True)

    p_ag = sub.add_parser("agencies", help="Official US federal cabinet agency budget authority, obligations & outlays")
    p_ag.add_argument("query", nargs="?", default="Defense", help="Optional agency query/abbr (e.g. Defense, HHS, NASA)")
    p_ag.add_argument("--limit", type=int, default=20, help="Max agencies (default: 20; preview caps at 3)")
    _add_shared_flags(p_ag, is_subparser=True)

    p_reg = sub.add_parser("regulations", help="Live US Federal Register rules, executive orders & comment deadlines")
    p_reg.add_argument("query", nargs="?", default="artificial intelligence", help="Keyword query (default: artificial intelligence)")
    p_reg.add_argument("--type", dest="doc_type", default="RULE,PRORULE,PRESDOCU", help="Comma-separated types (RULE,PRORULE,PRESDOCU,NOTICE)")
    p_reg.add_argument("--agency", default=None, help="Federal agency slug or abbr (e.g. DoD, SEC, FDA, HHS)")
    p_reg.add_argument("--open-for-comment", action="store_true", default=False, help="Only rules currently open for public comment")
    p_reg.add_argument("--limit", type=int, default=15, help="Max regulatory documents (default: 15; preview caps at 3)")
    _add_shared_flags(p_reg, is_subparser=True)

    return parser


def dispatch_command(
    args: argparse.Namespace, client: GovConRadarClient
) -> Tuple[str, Dict[str, Any], Dict[str, Any]]:
    if args.command == "awards":
        payload, raw = client.get(
            "awards-search",
            {
                "recipient": args.recipient,
                "agency": args.agency,
                "keyword": args.keyword,
                "naics": args.naics,
                "minAmount": args.min_amount,
                "daysBack": args.days_back,
                "sortBy": args.sort_by,
                "limit": args.limit,
            },
        )
        return format_awards(payload), payload, raw

    if args.command == "expiring":
        payload, raw = client.get(
            "expiring-contracts",
            {
                "naics": args.naics,
                "agency": args.agency,
                "recipient": args.recipient,
                "keyword": args.keyword,
                "monthsAhead": args.months_ahead,
                "minAmount": args.min_amount,
                "limit": args.limit,
            },
        )
        return format_expiring(payload), payload, raw

    if args.command == "contractor":
        payload, raw = client.get(
            "contractor-profile",
            {
                "name": args.name,
                "daysBack": args.days_back,
                "limit": args.limit,
            },
        )
        return format_contractor(payload), payload, raw

    if args.command == "top":
        payload, raw = client.get(
            "top-contractors",
            {
                "agency": args.agency,
                "naics": args.naics,
                "keyword": args.keyword,
                "daysBack": args.days_back,
                "limit": args.limit,
            },
        )
        return format_top(payload), payload, raw

    if args.command == "agencies":
        payload, raw = client.get(
            "agency-spending",
            {
                "query": args.query,
                "limit": args.limit,
            },
        )
        return format_agencies(payload), payload, raw

    if args.command == "regulations":
        params: Dict[str, Any] = {
            "query": args.query,
            "type": args.doc_type,
            "agency": args.agency,
            "limit": args.limit,
        }
        if args.open_for_comment:
            params["openForComment"] = True
        payload, raw = client.get("federal-regulations", params)
        return format_regulations(payload), payload, raw

    raise ValueError(f"Unsupported command: {args.command}")


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    client = GovConRadarClient(base_url=args.base_url, force_preview=args.preview)

    try:
        rendered, payload, raw = dispatch_command(args, client)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    webhook_url = (args.webhook or "").strip()
    if webhook_url:
        triggers = extract_alert_triggers(args.command, payload)
        if should_alert_webhook(triggers):
            ok, detail = send_webhook_alert(webhook_url, args.command, triggers, rendered, payload)
            status_tag = "Sent" if ok else "Failed"
            print(f"[Webhook] {status_tag} {'+'.join(triggers)} alert ({detail})", file=sys.stderr)

    if args.json:
        print(json.dumps(raw, indent=2, ensure_ascii=False))
        return 0

    print(rendered)
    print_upgrade_footer(client, payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
