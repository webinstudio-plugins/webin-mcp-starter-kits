#!/usr/bin/env python3
"""Global Corporate KYB (GLEIF LEI Ownership + US Treasury OFAC SDN Sanctions & Crypto Wallet) CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode calling /v1/preview/kyb/*,
or unlocks full uncapped screening (/v1/kyb/*) automatically when WEBIN_API_KEY
(Polar $19/mo All-Access across all 64 Webin Studio APIs) or RAPIDAPI_KEY is set.

Powered by Webin Studio Global Corporate KYB & OFAC SDN Sanctions API:
  https://webinstudio-kyb-sanctions-api.thenthenthen.workers.dev
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DIRECT_BASE_URL = "https://webinstudio-kyb-sanctions-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "global-corporate-kyb-lei-ofac-sanctions-api.p.rapidapi.com"
RAPIDAPI_HUB_URL = "https://rapidapi.com/organization/webinstudioplugins"
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_URL = "https://mcpize.com/mcp/webin-intelligence-security-suite"
PRODUCTS_PORTAL_URL = "https://webinstudio-plugins.github.io/webin-studio-products/"
USER_AGENT = (
    "webinstudio-kyb-sanctions-screener/1.0.0 "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)
LEI_PATTERN = re.compile(r"^[A-Z0-9]{20}$")
ALERT_VERDICTS = {"BLOCK", "REVIEW"}


def configure_stdout() -> None:
    """Ensure UTF-8 output does not fail on Windows legacy codepages."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def is_lei_code(value: Optional[str]) -> bool:
    if not value:
        return False
    return bool(LEI_PATTERN.match(value.strip().upper()))


def fmt_int(val: Any) -> str:
    if val is None or val == "":
        return "-"
    try:
        return f"{int(val):,}"
    except (TypeError, ValueError):
        return str(val)


def truncate(text: Any, max_len: int) -> str:
    if text is None:
        return "-"
    if isinstance(text, list):
        text = ", ".join(str(x) for x in text if x)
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


class KybSanctionsClient:
    """Zero-dependency HTTP client for Webin Studio Global KYB & OFAC SDN Sanctions API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        rapidapi_key: Optional[str] = None,
        rapidapi_host: Optional[str] = None,
        base_url: str = DIRECT_BASE_URL,
        force_preview: bool = False,
        timeout: int = 25,
    ) -> None:
        self.api_key = (api_key if api_key is not None else os.environ.get("WEBIN_API_KEY") or "").strip()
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
            path = f"/v1/preview/kyb/{ep}"
            url = f"{self.base_url}{path}"
        elif mode == "webin_api_key":
            path = f"/v1/kyb/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/kyb/{ep}"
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

        payload = raw.get("data") if isinstance(raw, dict) and isinstance(raw.get("data"), dict) else raw
        return payload, raw


def extract_verdict(command: str, payload: Dict[str, Any]) -> Optional[str]:
    if command in {"sanctions", "wallet", "screen"}:
        verdict = payload.get("verdict")
        return str(verdict).upper() if verdict else None
    if command == "batch":
        summary = payload.get("summary") or {}
        verdict = summary.get("overallVerdict")
        return str(verdict).upper() if verdict else None
    return None


def should_alert_webhook(verdict: Optional[str]) -> bool:
    return bool(verdict and verdict.upper() in ALERT_VERDICTS)


def build_webhook_payload(
    webhook_url: str,
    command: str,
    verdict: str,
    rendered: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    subject = (
        payload.get("query")
        or payload.get("address")
        or (payload.get("subject") or {}).get("resolvedLegalName")
        or (payload.get("subject") or {}).get("queryName")
        or f"batch ({payload.get('totalScreened', 0)} items)"
    )
    receipt = (payload.get("auditReceipt") or {}).get("auditReceiptHash")
    header = f"[Webin KYB Compliance Alert: {verdict}] cmd={command} target={subject}"
    if receipt:
        header += f" sha256={receipt[:16]}..."
    snippet = rendered[:1600]
    message = f"{header}\n```\n{snippet}\n```"

    url_lower = webhook_url.lower()
    if "discord.com/api/webhooks" in url_lower or "discordapp.com/api/webhooks" in url_lower:
        return {"content": message}
    return {"text": message}


def send_webhook_alert(
    webhook_url: str,
    command: str,
    verdict: str,
    rendered: str,
    payload: Dict[str, Any],
    timeout: int = 10,
) -> Tuple[bool, str]:
    body = json.dumps(
        build_webhook_payload(webhook_url, command, verdict, rendered, payload)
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


def print_upgrade_footer(client: KybSanctionsClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (capped at top 3 rows). "
            "Unlock uncapped GLEIF LEI trees, 25-item OFAC batches & full compliance rate limits:"
        )
        print(f"  - Polar $19/mo All-Access Pro Key (64 APIs, WEBIN_API_KEY): {POLAR_PRO_URL}")
        print(f"  - RapidAPI Hub (Credit-Card Subscriptions, RAPIDAPI_KEY):   {RAPIDAPI_HUB_URL}")
        print(f"  - MCPize & Product Catalog (Claude/Cursor/VS Code MCP):     {PRODUCTS_PORTAL_URL}")


def format_lei(payload: Dict[str, Any]) -> str:
    query = payload.get("query") or payload.get("lei") or payload.get("bic") or "-"
    lines = [
        (
            f"=== GLEIF Global LEI Corporate Lookup: {query} "
            f"(mode={payload.get('lookupMode', '-')}, country={payload.get('country') or 'ALL'}) ==="
        ),
        (
            f"Total Matches: {fmt_int(payload.get('totalMatches'))} | "
            f"Returned: {payload.get('entitiesCount', len(payload.get('entities') or []))} | "
            f"Golden Copy: {str(payload.get('gleifGoldenCopyDate') or '-')[:10]}"
        ),
    ]
    rows: List[List[str]] = []
    for ent in payload.get("entities") or []:
        hq = ent.get("headquartersAddress") or {}
        hq_city = ", ".join(p for p in [hq.get("city"), hq.get("country")] if p) or "-"
        rows.append([
            str(ent.get("lei") or "-"),
            truncate(ent.get("legalName"), 28),
            str(ent.get("entityStatus") or "-"),
            str(ent.get("registrationStatus") or "-"),
            str(ent.get("jurisdiction") or "-"),
            truncate(ent.get("bics"), 14),
            truncate(hq_city, 22),
            str(ent.get("nextRenewalDate") or "-")[:10],
        ])
    lines.append(
        render_table(
            ["LEI", "Legal Name", "Entity", "Reg", "Jurisd.", "BIC", "HQ", "Next Renewal"],
            rows,
        )
    )
    return "\n".join(lines)


def format_tree(payload: Dict[str, Any]) -> str:
    subj = payload.get("subject") or {}
    dp = payload.get("directParent")
    up = payload.get("ultimateParent")
    lines = [
        (
            f"=== GLEIF Level 2 Corporate Ownership Tree: {subj.get('legalName', '-')} "
            f"({payload.get('lei') or subj.get('lei') or '-'}) ==="
        ),
        (
            f"Corporate Role : {payload.get('corporateRole', '-')} | "
            f"Status: {subj.get('entityStatus', '-')}/{subj.get('registrationStatus', '-')} | "
            f"Jurisdiction: {subj.get('jurisdiction', '-')}"
        ),
        (
            f"Direct Parent  : "
            + (f"{dp.get('legalName')} ({dp.get('lei')})" if isinstance(dp, dict) else "None (Top-level / Reporting Exception)")
        ),
        (
            f"Ultimate Parent: "
            + (f"{up.get('legalName')} ({up.get('lei')})" if isinstance(up, dict) else "None (Ultimate Holding Entity)")
        ),
        (
            f"Direct Subsidiaries: {fmt_int(payload.get('totalDirectSubsidiaries'))} total "
            f"({payload.get('directSubsidiariesCount', len(payload.get('directSubsidiaries') or []))} shown)"
        ),
    ]
    rows: List[List[str]] = []
    for sub_ent in payload.get("directSubsidiaries") or []:
        hq = sub_ent.get("headquartersAddress") or {}
        hq_city = ", ".join(p for p in [hq.get("city"), hq.get("country")] if p) or "-"
        rows.append([
            str(sub_ent.get("lei") or "-"),
            truncate(sub_ent.get("legalName"), 34),
            str(sub_ent.get("entityStatus") or "-"),
            str(sub_ent.get("jurisdiction") or "-"),
            truncate(hq_city, 24),
        ])
    lines.append(render_table(["Subsidiary LEI", "Legal Name", "Status", "Jurisd.", "HQ"], rows))
    return "\n".join(lines)


def format_sanctions(payload: Dict[str, Any]) -> str:
    meta = payload.get("ofacIndexMeta") or {}
    verdict = str(payload.get("verdict") or "UNKNOWN")
    lines = [
        (
            f"=== US Treasury OFAC SDN & Consolidated Screening: {payload.get('query', '-')} "
            f"-> [{verdict}] ==="
        ),
        (
            f"Verdict: {verdict} | Top Score: {payload.get('topMatchScore', 0)}/100 | "
            f"Total Matches: {fmt_int(payload.get('totalMatches'))} | "
            f"Index: {fmt_int(meta.get('totalUniqueEntries'))} entries / "
            f"{fmt_int(meta.get('totalSanctionedWallets'))} wallets (Treasury {meta.get('treasuryPublishDate', '-')})"
        ),
    ]
    rows: List[List[str]] = []
    for m in payload.get("matches") or []:
        rows.append([
            str(m.get("ofacId") or "-"),
            truncate(m.get("name"), 30),
            str(m.get("entityType") or "-"),
            str(m.get("list") or "-"),
            truncate(m.get("programs"), 18),
            f"{m.get('matchScore', 0)} ({m.get('matchType', '-')})",
            str(m.get("sanctionedWalletCount", 0)),
        ])
    lines.append(
        render_table(
            ["OFAC ID", "Matched Name", "Type", "List", "Programs", "Score", "Wallets"],
            rows,
        )
    )
    return "\n".join(lines)


def format_wallet(payload: Dict[str, Any]) -> str:
    verdict = str(payload.get("verdict") or "UNKNOWN")
    ent = payload.get("entity")
    idx = payload.get("ofacWalletIndex") or {}
    lines = [
        f"=== US Treasury OFAC Sanctioned Crypto Wallet Check -> [{verdict}] ===",
        (
            f"Address   : {payload.get('address', '-')} | "
            f"Sanctioned: {payload.get('sanctioned')} | "
            f"Risk Score: {payload.get('riskScore', 0)}/100"
        ),
        (
            f"Chain Hint: {payload.get('chainHint', '-')} | "
            f"Currency Tag: {payload.get('currencyTag') or '-'} | "
            f"Indexed Wallets: {fmt_int(idx.get('totalSanctionedWalletsIndexed'))} "
            f"(Treasury {idx.get('treasuryPublishDate', '-')})"
        ),
    ]
    if isinstance(ent, dict):
        rows = [[
            str(ent.get("ofacId") or "-"),
            truncate(ent.get("name"), 32),
            str(ent.get("entityType") or "-"),
            str(ent.get("list") or "-"),
            truncate(ent.get("programs"), 24),
        ]]
        lines.append(render_table(["OFAC ID", "Owning SDN Entity", "Type", "List", "Programs"], rows))
    else:
        lines.append("Match     : No match found in US Treasury OFAC SDN Digital Currency Address Index.")
    return "\n".join(lines)


def format_screen(payload: Dict[str, Any]) -> str:
    verdict = str(payload.get("verdict") or "UNKNOWN")
    subj = payload.get("subject") or {}
    lei_v = payload.get("leiVerification") or {}
    lei_ent = lei_v.get("entity") or {}
    sanc = payload.get("sanctionsScreening") or {}
    dom = payload.get("domainVerification")
    receipt = payload.get("auditReceipt") or {}

    lines = [
        (
            f"=== All-in-One Corporate KYB & OFAC Compliance Verdict: "
            f"{subj.get('resolvedLegalName') or subj.get('queryName') or '-'} -> [{verdict}] ==="
        ),
        (
            f"Verdict    : {verdict} | Risk Score: {payload.get('riskScore', 0)}/100 | "
            f"LEI: {subj.get('lei') or '-'} ({lei_ent.get('entityStatus') or 'UNVERIFIED'}) | "
            f"Country: {subj.get('country') or lei_ent.get('jurisdiction') or '-'}"
        ),
        (
            f"OFAC Screen: {sanc.get('verdict', '-')} (topScore={sanc.get('topMatchScore', 0)}, "
            f"matches={sanc.get('totalMatches', 0)})"
        ),
    ]
    if isinstance(dom, dict):
        lines.append(
            f"Domain DNS : {dom.get('domain')} | Resolvable={dom.get('resolvable')} | "
            f"A={dom.get('hasA')} MX={dom.get('hasMx')} SPF={dom.get('hasSpf')} "
            f"DMARC={dom.get('hasDmarc')} (emailReadiness={dom.get('emailReadiness', '-')})"
        )
    if receipt.get("auditReceiptHash"):
        lines.append(
            f"SHA-256    : {receipt.get('auditReceiptHash')} "
            f"(screenedAt={receipt.get('screenedAt', '-')}, Treasury={receipt.get('treasuryPublishDate', '-')})"
        )

    rows: List[List[str]] = []
    for f in payload.get("findings") or []:
        rows.append([
            str(f.get("severity") or "-"),
            str(f.get("code") or "-"),
            truncate(f.get("message"), 72),
        ])
    lines.append(render_table(["Severity", "Finding Code", "Details"], rows))
    return "\n".join(lines)


def format_batch(payload: Dict[str, Any]) -> str:
    summary = payload.get("summary") or {}
    meta = payload.get("ofacIndexMeta") or {}
    overall = str(summary.get("overallVerdict") or "UNKNOWN")
    lines = [
        f"=== Batch US Treasury OFAC Entity & Wallet Screening -> [{overall}] ===",
        (
            f"Total Screened: {fmt_int(payload.get('totalScreened'))} | "
            f"BLOCK: {summary.get('blockCount', 0)} | "
            f"REVIEW: {summary.get('reviewCount', 0)} | "
            f"CLEAR: {summary.get('clearCount', 0)} | "
            f"OFAC Index: {fmt_int(meta.get('totalUniqueEntries'))} entries / "
            f"{fmt_int(meta.get('totalSanctionedWallets'))} wallets"
        ),
    ]
    rows: List[List[str]] = []
    for e in payload.get("entities") or []:
        top = e.get("topMatch") or {}
        rows.append([
            "ENTITY",
            truncate(e.get("query"), 28),
            str(e.get("verdict") or "-"),
            str(e.get("topMatchScore", 0)),
            truncate(top.get("name") or "-", 28),
            truncate(top.get("programs") or "-", 18),
        ])
    for w in payload.get("wallets") or []:
        ent = w.get("entity") or {}
        rows.append([
            "WALLET",
            truncate(w.get("address"), 28),
            str(w.get("verdict") or "-"),
            str(w.get("riskScore", 0)),
            truncate(ent.get("name") or "-", 28),
            truncate(ent.get("programs") or "-", 18),
        ])
    lines.append(
        render_table(["Kind", "Input", "Verdict", "Score", "Top OFAC Match", "Programs"], rows)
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
        help="Optional Slack/Discord webhook URL notified automatically on BLOCK or REVIEW verdicts.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kyb_screener.py",
        description=(
            "Zero-dependency CLI for Global Corporate KYB (GLEIF LEI Level 1 & Level 2 ownership trees), "
            "full 20,028-entry US Treasury OFAC SDN & Consolidated sanctions screening, and "
            "1,063 sanctioned crypto wallet checks with SHA-256 audit receipts."
        ),
    )
    _add_shared_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=True)

    p_lei = sub.add_parser("lei", help="Verify corporate entities via official GLEIF Global LEI registry")
    p_lei.add_argument("query", nargs="?", default="Apple Inc", help="Company legal name or 20-char LEI (default: Apple Inc)")
    p_lei.add_argument("--lei", default=None, help="Explicit 20-character ISO 17442 LEI code")
    p_lei.add_argument("--country", default=None, help="Optional 2-letter ISO-3166 country code (e.g. US, GB, DE)")
    p_lei.add_argument("--bic", default=None, help="Optional SWIFT/BIC filter (e.g. APLEUS66XXX)")
    p_lei.add_argument("--limit", type=int, default=10, help="Max LEI records (default: 10; preview caps at 3)")
    _add_shared_flags(p_lei, is_subparser=True)

    p_tree = sub.add_parser("tree", help="Resolve GLEIF Level 2 parent & direct subsidiaries ownership tree")
    p_tree.add_argument(
        "lei_or_query",
        nargs="?",
        default="HWUPKR0MPOU8FGXBT394",
        help="20-char LEI code or company legal name (default: HWUPKR0MPOU8FGXBT394)",
    )
    p_tree.add_argument("--country", default=None, help="Optional 2-letter country hint when resolving by name")
    _add_shared_flags(p_tree, is_subparser=True)

    p_sanc = sub.add_parser("sanctions", help="Screen a name against 20,028 US Treasury OFAC SDN & Consolidated entries")
    p_sanc.add_argument("name", nargs="?", default="Lazarus Group", help="Entity, individual, vessel, or aircraft name")
    p_sanc.add_argument("--type", dest="entity_type", default=None, choices=["entity", "individual", "vessel", "aircraft"], help="Optional OFAC entry type filter")
    p_sanc.add_argument("--min-score", type=int, default=70, help="Minimum fuzzy match score 50-100 (default: 70)")
    p_sanc.add_argument("--limit", type=int, default=15, help="Max matched records (default: 15; preview caps at 3)")
    _add_shared_flags(p_sanc, is_subparser=True)

    p_wal = sub.add_parser("wallet", help="Check a crypto wallet address against 1,063 OFAC SDN sanctioned addresses")
    p_wal.add_argument(
        "address",
        nargs="?",
        default="0x098B716B8Aaf21512996dC57EB0615e2383E2f96",
        help="EVM, BTC, TRON, SOL, LTC, XMR, ZEC, or stablecoin wallet address",
    )
    _add_shared_flags(p_wal, is_subparser=True)

    p_scr = sub.add_parser("screen", help="All-in-one KYB verdict (GLEIF LEI + 50% Rule parent + OFAC + DNS + SHA-256 receipt)")
    p_scr.add_argument("name", nargs="?", default="Apple Inc", help="Entity or individual name (default: Apple Inc)")
    p_scr.add_argument("--lei", default=None, help="Optional 20-char ISO 17442 LEI code")
    p_scr.add_argument("--country", default=None, help="Optional 2-letter country code (e.g. US)")
    p_scr.add_argument("--domain", default=None, help="Optional corporate domain for live DNS A/MX/SPF/DMARC check (e.g. apple.com)")
    p_scr.add_argument("--wallet", default=None, help="Optional wallet address to screen alongside the entity")
    _add_shared_flags(p_scr, is_subparser=True)

    p_bat = sub.add_parser("batch", help="Batch OFAC screening for multiple names and/or wallet addresses")
    p_bat.add_argument("--names", default=None, help='Comma-separated entity/individual names (e.g. "Apple Inc,Lazarus Group,Sberbank")')
    p_bat.add_argument("--wallets", default=None, help='Comma-separated wallet addresses (e.g. "0x098B716B8Aaf21512996dC57EB0615e2383E2f96")')
    p_bat.add_argument("--min-score", type=int, default=70, help="Minimum fuzzy match score 50-100 (default: 70)")
    _add_shared_flags(p_bat, is_subparser=True)

    return parser


def dispatch_command(args: argparse.Namespace, client: KybSanctionsClient) -> Tuple[str, Dict[str, Any], Dict[str, Any]]:
    if args.command == "lei":
        params: Dict[str, Any] = {
            "country": args.country,
            "bic": args.bic,
            "limit": args.limit,
        }
        if args.lei:
            params["lei"] = args.lei
        elif is_lei_code(args.query):
            params["lei"] = args.query.strip().upper()
        else:
            params["query"] = args.query
        payload, raw = client.get("lei-lookup", params)
        return format_lei(payload), payload, raw

    if args.command == "tree":
        params = {"country": args.country}
        if is_lei_code(args.lei_or_query):
            params["lei"] = args.lei_or_query.strip().upper()
        else:
            params["query"] = args.lei_or_query
        payload, raw = client.get("ownership-tree", params)
        return format_tree(payload), payload, raw

    if args.command == "sanctions":
        payload, raw = client.get(
            "sanctions-screen",
            {
                "name": args.name,
                "type": args.entity_type,
                "minScore": args.min_score,
                "limit": args.limit,
            },
        )
        return format_sanctions(payload), payload, raw

    if args.command == "wallet":
        payload, raw = client.get("wallet-sanctions", {"address": args.address})
        return format_wallet(payload), payload, raw

    if args.command == "screen":
        payload, raw = client.get(
            "screen-entity",
            {
                "name": args.name,
                "lei": args.lei,
                "country": args.country,
                "domain": args.domain,
                "wallet": args.wallet,
            },
        )
        return format_screen(payload), payload, raw

    if args.command == "batch":
        names = args.names
        wallets = args.wallets
        if not names and not wallets:
            names = "Apple Inc,Lazarus Group,Sberbank"
        payload, raw = client.get(
            "batch-screen",
            {
                "names": names,
                "wallets": wallets,
                "minScore": args.min_score,
            },
        )
        return format_batch(payload), payload, raw

    raise ValueError(f"Unsupported command: {args.command}")


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    client = KybSanctionsClient(base_url=args.base_url, force_preview=args.preview)

    try:
        rendered, payload, raw = dispatch_command(args, client)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    webhook_url = (args.webhook or "").strip()
    if webhook_url:
        verdict = extract_verdict(args.command, payload)
        if should_alert_webhook(verdict):
            ok, detail = send_webhook_alert(webhook_url, args.command, verdict or "REVIEW", rendered, payload)
            status_tag = "Sent" if ok else "Failed"
            print(f"[Webhook] {status_tag} {verdict} alert ({detail})", file=sys.stderr)

    if args.json:
        print(json.dumps(raw, indent=2, ensure_ascii=False))
        return 0

    print(rendered)
    print_upgrade_footer(client, payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
