#!/usr/bin/env python3
"""Domain Security, Email Deliverability (SPF/DMARC/DKIM/BIMI), RDAP WHOIS & BGP/RPKI ASN CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode calling /v1/preview/net/*,
or unlocks full uncapped SPF/DMARC/DKIM, ICANN RDAP, RIPE Stat BGP/RPKI & SOC risk triage
(/v1/net/*) automatically when WEBIN_API_KEY (free instant 25-call WEBIN_TRIAL_... key via
--trial-key or Polar $19/mo All-Access across all 88 Webin Studio APIs / 8 gateways) or
RAPIDAPI_KEY is set.

Powered by Webin Studio Domain Security, Email Deliverability, RDAP WHOIS & BGP/RPKI ASN API:
  https://webinstudio-domain-bgp-intel-api.thenthenthen.workers.dev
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

DIRECT_BASE_URL = "https://webinstudio-domain-bgp-intel-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "domain-security-email-auth-rdap-bgp-rpki-api.p.rapidapi.com"
RAPIDAPI_STOREFRONT_URL = (
    "https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default"
    "/api/domain-security-email-auth-rdap-bgp-rpki-api"
)
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_URL = "https://mcpize.com/mcp/domain-email-auth-rdap-bgp-mcp"
PLAYGROUND_URL = "https://webinstudio-plugins.github.io/webin-studio-products/domain-audit.html"
PRODUCTS_PORTAL_URL = "https://webinstudio-plugins.github.io/webin-studio-products/"
REGISTRY_SERVER_ID = "io.github.webinstudio-plugins/domain-bgp-intel-mcp@1.0.0"
USER_AGENT = (
    "webinstudio-domain-email-bgp-auditor/1.0.0 "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)

ALERT_HIGH_RISK_PHISHING = "HIGH_RISK_PHISHING"
ALERT_ELEVATED_RISK = "ELEVATED_RISK"
ALERT_RPKI_INVALID = "RPKI_INVALID"
ALERT_EMAIL_GRADE_D = "EMAIL_GRADE_D"
ALERT_EMAIL_GRADE_F = "EMAIL_GRADE_F"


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


def fmt_float(val: Any, digits: int = 2) -> str:
    if val is None or val == "":
        return "-"
    try:
        return f"{float(val):,.{digits}f}"
    except (TypeError, ValueError):
        return str(val)


def fmt_pct(val: Any, digits: int = 2) -> str:
    if val is None or val == "":
        return "-"
    try:
        return f"{float(val):.{digits}f}%"
    except (TypeError, ValueError):
        return str(val)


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


class DomainBgpClient:
    """Zero-dependency HTTP client for Webin Studio Domain Security, Email Auth, RDAP & BGP/RPKI API."""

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
            path = f"/v1/preview/net/{ep}"
            url = f"{self.base_url}{path}"
        elif mode in ("webin_api_key", "free_trial"):
            path = f"/v1/net/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/net/{ep}"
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
    """Return high-signal SecOps/deliverability triggers for Slack/Discord webhook alerts.

    Triggers on:
      - trustVerdict == HIGH_RISK_PHISHING or ELEVATED_RISK
      - rpkiStatus == invalid (on ip or triage primaryIpBgp / summary.primaryRpkiStatus)
      - email deliverability grade D or F (on email or triage)
    """
    triggers: List[str] = []

    def _add(tag: str) -> None:
        if tag not in triggers:
            triggers.append(tag)

    verdict = str(payload.get("trustVerdict") or "").upper()
    if verdict == ALERT_HIGH_RISK_PHISHING:
        _add(ALERT_HIGH_RISK_PHISHING)
    elif verdict == ALERT_ELEVATED_RISK:
        _add(ALERT_ELEVATED_RISK)

    rpki_candidates = [
        payload.get("rpkiStatus"),
        (payload.get("primaryIpBgp") or {}).get("rpkiStatus")
        if isinstance(payload.get("primaryIpBgp"), dict)
        else None,
        (payload.get("summary") or {}).get("primaryRpkiStatus")
        if isinstance(payload.get("summary"), dict)
        else None,
    ]
    for rpki_val in rpki_candidates:
        if str(rpki_val or "").strip().lower() == "invalid":
            _add(ALERT_RPKI_INVALID)
            break

    email_grade: Optional[str] = None
    if command == "email":
        email_grade = str(payload.get("grade") or "").strip().upper()
    elif command == "triage":
        summary_grade = (
            (payload.get("summary") or {}).get("emailDeliverabilityGrade")
            if isinstance(payload.get("summary"), dict)
            else None
        )
        auth_grade = (
            (payload.get("emailAuth") or {}).get("grade")
            if isinstance(payload.get("emailAuth"), dict)
            else None
        )
        email_grade = str(summary_grade or auth_grade or "").strip().upper()

    if email_grade == "F":
        _add(ALERT_EMAIL_GRADE_F)
    elif email_grade == "D":
        _add(ALERT_EMAIL_GRADE_D)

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
    target = payload.get("domain") or payload.get("ip") or payload.get("asn") or "-"
    tags = "+".join(triggers)
    header = f"[Webin Domain/BGP Security Alert: {tags}] cmd={command} target={target}"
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


def print_upgrade_footer(client: DomainBgpClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "free_trial":
        remaining = client.last_response_headers.get("x-webin-trial-remaining")
        rem_text = f" ({remaining} trial calls remaining)" if remaining is not None else ""
        print(
            f"\n[Free Trial Mode{rem_text}] Using instant 25-call WEBIN_TRIAL_ key across all 8 gateways (88 APIs)."
        )
        print(f"  - Upgrade anytime to Polar $19/mo All-Access Pro Key (unlimited daily cap): {POLAR_PRO_URL}")
        return

    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (trimmed MX/SPF/RDAP/BGP arrays). "
            "Unlock full uncapped records & custom DKIM/SOC triage:"
        )
        print("  - Instant Free 25-Call Trial Key (no card, 8 gateways / 88 APIs):        python domain_auditor.py --trial-key")
        print(f"  - Polar $19/mo All-Access Pro Key (88 APIs across 8 gateways):           {POLAR_PRO_URL}")
        print(f"  - RapidAPI #12 (Domain Security, Email Auth, RDAP & BGP/RPKI API):       {RAPIDAPI_STOREFRONT_URL}")
        print(f"  - Live Browser Playground #10 (Zero Signup + 1-Click Trial Key):         {PLAYGROUND_URL}")
        print(f"  - MCPize #8 Managed MCP (Claude/Cursor/VS Code):                         {MCPIZE_URL}")
        print(f"  - Official MCP Registry #9:                                              {REGISTRY_SERVER_ID}")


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
        "  python domain_auditor.py email stripe.com",
        "  python domain_auditor.py triage stripe.com",
        "",
        f"Upgrade ($19/mo All-Access): {POLAR_PRO_URL}",
    ]
    return "\n".join(lines)


def format_email(payload: Dict[str, Any]) -> str:
    mx = payload.get("mx") or {}
    spf = payload.get("spf") or {}
    dmarc = payload.get("dmarc") or {}
    mta_sts = payload.get("mtaSts") or {}
    bimi = payload.get("bimi") or {}
    dkim = payload.get("dkim") or {}

    spf_lookups = spf.get("dnsLookupCount")
    spf_max = spf.get("maxDnsLookups", 10)
    spf_limit_str = (
        f"{fmt_int(spf_lookups)}/{fmt_int(spf_max)} "
        f"({'OVER LIMIT!' if spf.get('exceedsLookupLimit') else 'OK'})"
        if spf.get("present")
        else "MISSING"
    )

    lines = [
        f"=== Email Deliverability & Auth Audit: {payload.get('domain', '-')} ===",
        (
            f"Deliverability : {fmt_int(payload.get('deliverabilityScore'))}/100 "
            f"(Grade {payload.get('grade') or '-'}) | Mail Provider: {payload.get('mailProvider') or '-'}"
        ),
        (
            f"MX Records     : {fmt_int(mx.get('count'))} host(s) | "
            f"Primary: {mx.get('primaryHost') or '-'}"
        ),
        (
            f"SPF (RFC 7208) : {fmt_bool(spf.get('present'), 'PRESENT', 'MISSING')} | "
            f"Policy: {spf.get('allQualifier') or '-'} | Lookups: {spf_limit_str}"
        ),
        (
            f"DMARC Policy   : {fmt_bool(dmarc.get('present'), 'PRESENT', 'MISSING')} | "
            f"p={dmarc.get('policy') or '-'} | sp={dmarc.get('subdomainPolicy') or '-'} | "
            f"pct={fmt_int(dmarc.get('pct'))}% | RUA: {fmt_bool(dmarc.get('hasRua'))}"
        ),
        (
            f"MTA-STS / BIMI : MTA-STS {fmt_bool(mta_sts.get('present'), 'PRESENT', 'MISSING')} | "
            f"BIMI {fmt_bool(bimi.get('present'), 'PRESENT', 'MISSING')} "
            f"(VMC: {fmt_bool(bimi.get('hasVmc'))}) | "
            f"DKIM Selectors: {fmt_list(dkim.get('foundSelectors'))}"
        ),
    ]

    mx_rows: List[List[str]] = []
    for rec in mx.get("records") or []:
        if not isinstance(rec, dict):
            continue
        mx_rows.append([
            fmt_int(rec.get("priority")),
            str(rec.get("host") or "-"),
            fmt_int(rec.get("ttl")),
        ])
    if mx_rows:
        lines.append(render_table(["Priority", "MX Host", "TTL"], mx_rows))

    actions = payload.get("remediationActions") or []
    if actions:
        lines.append("Remediation Actions:")
        for act in actions:
            lines.append(f"  - {act}")
    return "\n".join(lines)


def format_whois(payload: Dict[str, Any]) -> str:
    caa = payload.get("caa") or {}
    lines = [
        f"=== ICANN RDAP Domain WHOIS & Registration Intel: {payload.get('domain', '-')} ===",
        (
            f"Registrar      : {payload.get('registrar') or '-'} "
            f"(IANA ID: {payload.get('registrarIanaId') or '-'}) | "
            f"RDAP: {fmt_bool(payload.get('rdapAvailable'), 'AVAILABLE', 'FALLBACK')}"
        ),
        (
            f"Domain Age     : {fmt_int(payload.get('domainAgeDays'))} days "
            f"({fmt_float(payload.get('domainAgeYears'), 2)} yrs) | "
            f"Registered: {payload.get('registeredAt') or '-'}"
        ),
        (
            f"Expiration     : {payload.get('expiresAt') or '-'} "
            f"({fmt_int(payload.get('daysUntilExpiry'))} days remaining) | "
            f"Newly Registered (<30d): {fmt_bool(payload.get('newlyRegisteredFlag'))}"
        ),
        (
            f"Security Locks : Transfer Lock {fmt_bool(payload.get('transferLockActive'), 'ACTIVE', 'NONE')} | "
            f"Delete Lock {fmt_bool(payload.get('deleteLockActive'), 'ACTIVE', 'NONE')} | "
            f"DNSSEC: {fmt_bool(payload.get('dnssecEnabled'), 'SIGNED', 'UNSIGNED')} "
            f"(DS={fmt_int(payload.get('dsRecordCount'))})"
        ),
        (
            f"DNS & CAA      : NS Provider: {payload.get('nameserverProvider') or '-'} | "
            f"CAA Issuers: {fmt_list(caa.get('issueIssuers'))}"
        ),
    ]

    rows: List[List[str]] = [
        ["EPP Statuses", truncate(fmt_list(payload.get("statuses"), max_items=6), 72)],
        ["Nameservers", truncate(fmt_list(payload.get("nameservers"), max_items=6), 72)],
        ["CAA IODEF", truncate(fmt_list(caa.get("iodefTargets"), max_items=3), 72)],
    ]
    lines.append(render_table(["Field", "Value"], rows))
    return "\n".join(lines)


def format_ip(payload: Dict[str, Any]) -> str:
    rdap = payload.get("rdapAllocation") or {}
    lines = [
        f"=== RIPE Stat IP BGP Origin ASN & RPKI Intel: {payload.get('ip', '-')} (IPv{payload.get('ipVersion', '-')}) ===",
        (
            f"Origin ASN     : {payload.get('asn') or '-'} — {payload.get('asHolder') or '-'} | "
            f"Prefix: {payload.get('announcedPrefix') or '-'}"
        ),
        (
            f"RPKI ROA State : {str(payload.get('rpkiStatus') or '-').upper()} | "
            f"Announced: {fmt_bool(payload.get('announced'))} | "
            f"Hosting Class: {payload.get('hostingClassification') or '-'}"
        ),
        (
            f"Geo & Registry : Country {payload.get('country') or '-'} | "
            f"RIR: {payload.get('rir') or '-'} | "
            f"Abuse: {fmt_list(payload.get('abuseContacts'))}"
        ),
        (
            f"RDAP Block     : {rdap.get('networkName') or '-'} "
            f"({rdap.get('handle') or '-'}) | Org: {truncate(rdap.get('registrantOrg'), 48)}"
        ),
    ]

    roa_rows: List[List[str]] = []
    for roa in payload.get("rpkiValidatingRoas") or []:
        if not isinstance(roa, dict):
            continue
        roa_rows.append([
            f"AS{roa.get('origin')}" if roa.get("origin") else "-",
            str(roa.get("prefix") or "-"),
            fmt_int(roa.get("max_length")),
            str(roa.get("validity") or "-").upper(),
        ])
    if roa_rows:
        lines.append(render_table(["ROA Origin", "Prefix", "Max Length", "Validity"], roa_rows))
    return "\n".join(lines)


def format_asn(payload: Dict[str, Any]) -> str:
    pfx = payload.get("prefixCounts") or {}
    iana = payload.get("ianaBlock") or {}
    lines = [
        f"=== RIPE Stat ASN Routing Profile: {payload.get('asn', '-')} ===",
        (
            f"AS Holder      : {payload.get('holder') or '-'} | "
            f"Announced: {fmt_bool(payload.get('announced'))} | RIR: {payload.get('rir') or '-'}"
        ),
        (
            f"Classification : {payload.get('hostingClassification') or '-'} | "
            f"Scale: {payload.get('networkScale') or '-'} | "
            f"Cloud/Hosting: {fmt_bool(payload.get('isCloudOrHosting'))}"
        ),
        (
            f"Prefix Counts  : Total {fmt_int(pfx.get('total'))} "
            f"(IPv4 {fmt_int(pfx.get('ipv4'))} | IPv6 {fmt_int(pfx.get('ipv6'))} | "
            f"IPv6 Share {fmt_pct(pfx.get('ipv6SharePct'), 2)})"
        ),
        (
            f"Abuse / IANA   : Abuse {fmt_list(payload.get('abuseContacts'))} | "
            f"IANA Block: {iana.get('range') or '-'} ({iana.get('description') or '-'})"
        ),
    ]

    rows: List[List[str]] = []
    v4 = payload.get("sampleIpv4Prefixes") or []
    v6 = payload.get("sampleIpv6Prefixes") or []
    max_rows = max(len(v4), len(v6))
    for i in range(max_rows):
        rows.append([
            str(v4[i]) if i < len(v4) else "-",
            str(v6[i]) if i < len(v6) else "-",
        ])
    lines.append(render_table(["Sample IPv4 Prefixes", "Sample IPv6 Prefixes"], rows))
    return "\n".join(lines)


def format_dns(payload: Dict[str, Any]) -> str:
    dnssec = payload.get("dnssec") or {}
    ipv6 = payload.get("ipv6Readiness") or {}
    ns = payload.get("nameservers") or {}
    caa = payload.get("caa") or {}
    email_sum = payload.get("emailAuthSummary") or {}

    lines = [
        f"=== DNS Security Posture Audit: {payload.get('domain', '-')} ===",
        (
            f"DNS Sec Score  : {fmt_int(payload.get('dnsSecurityScore'))}/100 "
            f"(Grade {payload.get('grade') or '-'}) | "
            f"CDN/WAF Hints: {fmt_list(payload.get('cdnWafHints'))}"
        ),
        (
            f"DNSSEC / IPv6  : DNSSEC {fmt_bool(dnssec.get('enabled'), 'ENABLED', 'DISABLED')} "
            f"(DS={fmt_int(dnssec.get('dsRecordCount'))}, AD={fmt_bool(dnssec.get('adBitAuthenticated'))}) | "
            f"IPv6 {fmt_bool(ipv6.get('enabled'), 'READY', 'IPv4-ONLY')} "
            f"(A={fmt_int(ipv6.get('aCount'))}, AAAA={fmt_int(ipv6.get('aaaaCount'))})"
        ),
        (
            f"Nameservers    : {fmt_int(ns.get('count'))} hosts ({ns.get('provider') or '-'}, "
            f"Redundant: {fmt_bool(ns.get('redundant'))})"
        ),
        (
            f"CAA & Email    : CAA {fmt_bool(caa.get('configured'), 'CONFIGURED', 'MISSING')} "
            f"({fmt_list(caa.get('issueIssuers'))}) | "
            f"SPF {email_sum.get('spfAllQualifier') or '-'} | DMARC p={email_sum.get('dmarcPolicy') or '-'}"
        ),
    ]

    rows: List[List[str]] = [
        ["IPv4 A Records", truncate(fmt_list(ipv6.get("aRecords")), 68)],
        ["IPv6 AAAA Records", truncate(fmt_list(ipv6.get("aaaaRecords")), 68)],
        ["Nameserver Hosts", truncate(fmt_list(ns.get("hosts")), 68)],
    ]
    lines.append(render_table(["Check", "Observed Records"], rows))

    recs = payload.get("recommendations") or []
    if recs:
        lines.append("Recommendations:")
        for rec in recs:
            lines.append(f"  - {rec}")
    return "\n".join(lines)


def format_triage(payload: Dict[str, Any]) -> str:
    summary = payload.get("summary") or {}
    ip_bgp = payload.get("primaryIpBgp") or {}
    lines = [
        f"=== Unified SOC / Phishing / KYB Domain Risk Triage: {payload.get('domain', '-')} ===",
        (
            f"Trust Verdict  : {payload.get('trustVerdict') or '-'} | "
            f"Risk Score: {fmt_int(payload.get('riskScore'))}/100"
        ),
        (
            f"RDAP & Locks   : Registrar {summary.get('registrar') or '-'} | "
            f"Age {fmt_int(summary.get('domainAgeDays'))}d ({fmt_float(summary.get('domainAgeYears'), 2)}y) | "
            f"Expiry {fmt_int(summary.get('daysUntilExpiry'))}d | "
            f"Transfer Lock: {fmt_bool(summary.get('transferLockActive'), 'ACTIVE', 'NONE')}"
        ),
        (
            f"Email & DNS    : Email {fmt_int(summary.get('emailDeliverabilityScore'))}/100 "
            f"({summary.get('emailDeliverabilityGrade') or '-'}, {summary.get('mailProvider') or '-'}, "
            f"DMARC p={summary.get('dmarcPolicy') or '-'}) | "
            f"DNS {fmt_int(summary.get('dnsSecurityScore'))}/100 ({summary.get('dnsSecurityGrade') or '-'})"
        ),
        (
            f"Primary IP/BGP : {summary.get('primaryIp') or '-'} | "
            f"{summary.get('primaryAsn') or '-'} ({truncate(summary.get('primaryAsHolder') or ip_bgp.get('asHolder'), 36)}) | "
            f"Prefix {summary.get('primaryPrefix') or '-'} | "
            f"RPKI: {str(summary.get('primaryRpkiStatus') or '-').upper()}"
        ),
    ]

    sig_rows: List[List[str]] = []
    for sig in payload.get("signals") or []:
        if not isinstance(sig, dict):
            continue
        impact = sig.get("impact")
        imp_str = f"{int(impact):+d}" if isinstance(impact, (int, float)) else "-"
        sig_rows.append([
            str(sig.get("severity") or "-"),
            imp_str,
            str(sig.get("factor") or "-"),
            truncate(sig.get("detail"), 58),
        ])
    lines.append(render_table(["Severity", "Impact", "Signal Factor", "Detail"], sig_rows))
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
        help="Slack or Discord webhook URL to alert on HIGH_RISK_PHISHING, ELEVATED_RISK, RPKI invalid, or email grade D/F.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="domain_auditor.py",
        description=(
            "Domain Security, Email Deliverability (SPF/DMARC/DKIM/BIMI), ICANN RDAP WHOIS & "
            "RIPE Stat BGP/RPKI ASN CLI (Python stdlib-only, zero signup preview + instant --trial-key)."
        ),
    )
    _add_shared_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=False)

    p_email = sub.add_parser("email", help="Email deliverability & SPF/DMARC/DKIM/MTA-STS/BIMI audit")
    p_email.add_argument("domain", nargs="?", default="stripe.com", help="Target domain (default: stripe.com)")
    p_email.add_argument("--dkim-selector", "--selector", dest="dkim_selector", default=None, help="Optional custom DKIM selector (e.g. google, selector1, k1)")
    _add_shared_flags(p_email, is_subparser=True)

    p_whois = sub.add_parser("whois", help="ICANN RDAP domain WHOIS, registration age, transfer locks & CAA")
    p_whois.add_argument("domain", nargs="?", default="stripe.com", help="Target domain (default: stripe.com)")
    _add_shared_flags(p_whois, is_subparser=True)

    p_ip = sub.add_parser("ip", help="RIPE Stat IP BGP origin ASN, RPKI ROA validation & RIR RDAP intel")
    p_ip.add_argument("ip", nargs="?", default="1.1.1.1", help="Public IPv4 or IPv6 address (default: 1.1.1.1)")
    _add_shared_flags(p_ip, is_subparser=True)

    p_asn = sub.add_parser("asn", help="RIPE Stat ASN routing profile, IPv4/IPv6 prefixes & abuse contacts")
    p_asn.add_argument("asn", nargs="?", default="AS13335", help="ASN with or without AS prefix (default: AS13335)")
    _add_shared_flags(p_asn, is_subparser=True)

    p_dns = sub.add_parser("dns", help="Parallel DNSSEC, CAA, IPv6, NS redundancy & CDN/WAF audit")
    p_dns.add_argument("domain", nargs="?", default="stripe.com", help="Target domain (default: stripe.com)")
    _add_shared_flags(p_dns, is_subparser=True)

    p_triage = sub.add_parser("triage", help="Unified SOC, phishing & KYB domain risk verdict")
    p_triage.add_argument("domain", nargs="?", default="stripe.com", help="Target domain (default: stripe.com)")
    _add_shared_flags(p_triage, is_subparser=True)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command and not args.trial_key:
        parser.print_help(sys.stderr)
        return 2

    client = DomainBgpClient(
        base_url=args.base_url,
        force_preview=bool(args.preview),
    )

    # On-demand instant 25-call free trial key issuance via POST /v1/trial-key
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
        # Auto-upgrade the subsequent command to authenticated paid /v1/net/* route
        if minted.get("apiKey"):
            client.api_key = str(minted["apiKey"]).strip()
            client.force_preview = False

    cmd = args.command
    try:
        if cmd == "email":
            params: Dict[str, Any] = {"domain": args.domain}
            if args.dkim_selector:
                params["dkimSelector"] = args.dkim_selector
            payload, raw = client.get("email-deliverability", params)
            rendered = format_email(payload)
        elif cmd == "whois":
            payload, raw = client.get("domain-whois", {"domain": args.domain})
            rendered = format_whois(payload)
        elif cmd == "ip":
            payload, raw = client.get("ip-bgp-intel", {"ip": args.ip})
            rendered = format_ip(payload)
        elif cmd == "asn":
            payload, raw = client.get("asn-profile", {"asn": args.asn})
            rendered = format_asn(payload)
        elif cmd == "dns":
            payload, raw = client.get("dns-security-audit", {"domain": args.domain})
            rendered = format_dns(payload)
        elif cmd == "triage":
            payload, raw = client.get("domain-risk-triage", {"domain": args.domain})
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
