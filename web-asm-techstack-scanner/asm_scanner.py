#!/usr/bin/env python3
"""Website Tech Stack (BuiltWith/Wappalyzer Alt), HTTP Security Headers Grader,
TLS Certificate Transparency Subdomains & AI Crawler Policy CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode calling /v1/preview/asm/*,
or unlocks full uncapped 75+ technology & enterprise SaaS DNS-TXT fingerprinting,
full HTTP security header & Set-Cookie grading, up to 200 TLS CT subdomains,
complete 12-bot AI crawler / llms.txt / RFC 9116 security.txt policy audits,
SSRF-guarded 8-hop HTTP redirect tracing & unified ASM site dossiers (/v1/asm/*)
automatically when WEBIN_API_KEY (free instant 25-call WEBIN_TRIAL_... key via
--trial-key or Polar $19/mo All-Access across all 106 Webin Studio APIs / 11
gateways) or RAPIDAPI_KEY is set.

Powered by Webin Studio Website Tech Stack, Security Headers & ASM API:
  https://webinstudio-web-asm-techstack-api.thenthenthen.workers.dev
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

DIRECT_BASE_URL = "https://webinstudio-web-asm-techstack-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "website-tech-stack-security-headers-ct-subdomains-ai-policy-api.p.rapidapi.com"
RAPIDAPI_HUB_URL = "https://rapidapi.com/organization/webinstudio-plugins"
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_URL = "https://mcpize.com/marketplace"
PLAYGROUND_URL = "https://webinstudio-plugins.github.io/webin-studio-products/web-asm-scanner.html"
PRODUCTS_PORTAL_URL = "https://webinstudio-plugins.github.io/webin-studio-products/"
REGISTRY_SERVER_ID = "io.github.webinstudio-plugins/web-asm-techstack-mcp@1.0.0"
USER_AGENT = (
    "webinstudio-web-asm-techstack-scanner/1.0.0 "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)

ALERT_LOW_SECURITY_GRADE = "SECURITY_HEADERS_LOW_GRADE"
ALERT_CRITICAL_SUBDOMAIN = "CRITICAL_ATTACK_SURFACE_SUBDOMAIN"
ALERT_CERT_EXPIRING_30D = "TLS_CERT_EXPIRING_30D"
ALERT_HTTPS_NOT_ENFORCED = "HTTPS_NOT_ENFORCED"
ALERT_IDN_HOMOGRAPH = "IDN_HOMOGRAPH_RISK"
ALERT_HIGH_RISK_POSTURE = "HIGH_RISK_ASM_POSTURE"
ALERT_SECURITY_TXT_EXPIRED = "SECURITY_TXT_EXPIRED"
ALERT_AI_BLOCKED_ALL = "AI_CRAWLERS_BLOCKED_ALL"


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


def fmt_bool(val: Any, yes: str = "YES", no: str = "NO") -> str:
    if val is None:
        return "-"
    return yes if bool(val) else no


def fmt_list(vals: Any, max_items: int = 5) -> str:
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


def normalize_domain(raw: Optional[str], default: str = "stripe.com") -> str:
    """Strip scheme/path/port from a domain input while preserving raw strings for SSRF tests."""
    s = (raw or "").strip()
    if not s:
        return default
    if re.match(r"^https?://", s, re.I):
        parsed = urllib.parse.urlparse(s)
        if parsed.hostname:
            return parsed.hostname.lower().strip(".")
    s = s.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    if ":" in s and not s.startswith("["):
        s = s.split(":", 1)[0]
    return s.lower().strip(".") or default


def resolve_redirect_params(
    target: Optional[str] = None,
    url_flag: Optional[str] = None,
    domain_flag: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolve flexible redirects CLI arguments into /redirect-chain query params."""
    if url_flag and url_flag.strip():
        return {"url": url_flag.strip()}
    if domain_flag and domain_flag.strip():
        return {"domain": normalize_domain(domain_flag)}
    if target and target.strip():
        raw = target.strip()
        if re.match(r"^https?://", raw, re.I):
            return {"url": raw}
        return {"domain": normalize_domain(raw)}
    return {"url": "http://stripe.com"}


class WebAsmClient:
    """Zero-dependency HTTP client for Webin Studio Website Tech Stack & ASM API."""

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
            path = f"/v1/preview/asm/{ep}"
            url = f"{self.base_url}{path}"
        elif mode in ("webin_api_key", "free_trial"):
            path = f"/v1/asm/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/asm/{ep}"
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
    """Return high-signal ASM security & attack-surface triggers for Slack/Discord alerts."""
    triggers: List[str] = []

    def _add(tag: str) -> None:
        if tag not in triggers:
            triggers.append(tag)

    # 1. HTTP Security Headers grade/score or insecure cookies
    grade = str(payload.get("grade") or "").strip().upper()
    sec_score = payload.get("securityScore")
    if grade in ("D", "F") or (isinstance(sec_score, (int, float)) and sec_score < 55):
        _add(ALERT_LOW_SECURITY_GRADE)
    cookie_audit = payload.get("cookieAudit")
    if isinstance(cookie_audit, dict) and (cookie_audit.get("missingSecureCount") or 0) > 0:
        _add(ALERT_LOW_SECURITY_GRADE)

    # 2. Critical CT subdomains or certificates expiring within 30d
    hv_list = payload.get("highValueSubdomains")
    if not isinstance(hv_list, list):
        ct_sum = payload.get("ctSubdomainSummary")
        hv_list = ct_sum.get("topHighValueSubdomains") if isinstance(ct_sum, dict) else []
    if isinstance(hv_list, list):
        if any(isinstance(s, dict) and str(s.get("riskLevel") or "").upper() == "CRITICAL" for s in hv_list):
            _add(ALERT_CRITICAL_SUBDOMAIN)

    exp_count = payload.get("expiringWithin30dCount")
    if exp_count is None and isinstance(payload.get("ctSubdomainSummary"), dict):
        exp_count = payload["ctSubdomainSummary"].get("expiringWithin30dCount")
    if isinstance(exp_count, (int, float)) and exp_count > 0:
        _add(ALERT_CERT_EXPIRING_30D)

    # 3. Redirect chain HTTPS enforcement / loops / IDN homograph risk
    redir = payload if "enforcesHttps" in payload else payload.get("redirectSummary")
    if isinstance(redir, dict):
        if redir.get("enforcesHttps") is False or redir.get("downgradedToHttp") is True or redir.get("hasRedirectLoop") is True:
            _add(ALERT_HTTPS_NOT_ENFORCED)
        idn = redir.get("idnHomographRisk")
        idn_level = (
            str(idn.get("riskLevel") or "").upper()
            if isinstance(idn, dict)
            else str(redir.get("idnRiskLevel") or "").upper()
        )
        if idn_level in ("HIGH", "MEDIUM"):
            _add(ALERT_IDN_HOMOGRAPH)

    # 4. AI crawler policy & RFC 9116 security.txt expiration
    posture = str(
        payload.get("aiTrainingPosture")
        or (payload.get("aiCrawlerSummary") or {}).get("aiTrainingPosture")
        or ""
    ).upper()
    if posture == "BLOCKED_ALL":
        _add(ALERT_AI_BLOCKED_ALL)

    sec_txt = payload.get("securityTxt")
    sec_txt_expired = (
        sec_txt.get("isExpired")
        if isinstance(sec_txt, dict)
        else (payload.get("aiCrawlerSummary") or {}).get("securityTxtExpired")
    )
    if sec_txt_expired is True:
        _add(ALERT_SECURITY_TXT_EXPIRED)

    # 5. Unified ASM Site Dossier posture / risk tier
    risk_tier = str(payload.get("attackSurfaceRiskTier") or "").upper()
    posture_grade = str(payload.get("postureGrade") or "").upper()
    if risk_tier == "HIGH" or posture_grade in ("D", "F"):
        _add(ALERT_HIGH_RISK_POSTURE)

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
    target = payload.get("domain") or payload.get("inputUrl") or payload.get("finalUrl") or "-"
    tags = "+".join(triggers)
    header = f"[Webin ASM & Tech Stack Scanner Alert: {tags}] cmd={command} target={target}"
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


def print_upgrade_footer(client: WebAsmClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "free_trial":
        remaining = client.last_response_headers.get("x-webin-trial-remaining")
        rem_text = f" ({remaining} trial calls remaining)" if remaining is not None else ""
        print(
            f"\n[Free Trial Mode{rem_text}] Using instant 25-call WEBIN_TRIAL_ key across all 11 gateways (106 APIs)."
        )
        print(
            f"  - Upgrade anytime to Polar $19/mo All-Access Pro Key (106 APIs, unlimited daily cap): {POLAR_PRO_URL}"
        )
        return

    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (trimmed tech/subdomains/crawlers). "
            "Unlock full 200-subdomain CT logs, complete 75+ tech stacks & full cookie/remediation audits:"
        )
        print("  - Instant Free 25-Call Trial Key (no card, 11 gateways / 106 APIs):    python asm_scanner.py --trial-key")
        print(f"  - Polar $19/mo All-Access Pro Key (106 APIs across 11 gateways):       {POLAR_PRO_URL}")
        print(f"  - Live Browser Playground #13 (Zero Signup + 1-Click Trial Key):       {PLAYGROUND_URL}")
        print(f"  - Official MCP Registry #12:                                           {REGISTRY_SERVER_ID}")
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
        "  python asm_scanner.py tech stripe.com",
        "  python asm_scanner.py dossier stripe.com",
        "",
        f"Upgrade ($19/mo All-Access, 106 APIs): {POLAR_PRO_URL}",
    ]
    return "\n".join(lines)


def format_tech(payload: Dict[str, Any]) -> str:
    dns = payload.get("dnsSummary") or {}
    lines = [
        f"=== Website Tech Stack & Enterprise SaaS Signals: {payload.get('domain', '-')} ===",
        (
            f"Final URL      : {payload.get('finalUrl') or '-'} (HTTP {payload.get('httpStatus') or '-'}) | "
            f"HTML Inspected: {fmt_int(payload.get('htmlBytesInspected'))} B"
        ),
        (
            f"Detected       : {fmt_int(payload.get('techCount'))} technologies "
            f"(catalog {fmt_int(payload.get('signatureCatalogSize'))}) | "
            f"SaaS DNS TXT Signals: {fmt_int(payload.get('saasSignalCount'))} | "
            f"SPF: {fmt_bool(dns.get('hasSpf'))}"
        ),
        f"Nameservers    : {fmt_list(dns.get('nameservers'), max_items=4)}",
    ]

    tech_rows: List[List[str]] = []
    for t in payload.get("technologies") or []:
        if not isinstance(t, dict):
            continue
        tech_rows.append([
            str(t.get("name") or "-"),
            str(t.get("category") or "-"),
            str(t.get("confidence") or "-").upper(),
            truncate(fmt_list(t.get("evidence"), max_items=2), 54),
        ])
    lines.append(render_table(["Technology", "Category", "Confidence", "Evidence"], tech_rows))

    saas = payload.get("saasSignals") or []
    if saas:
        saas_rows: List[List[str]] = []
        for s in saas:
            if not isinstance(s, dict):
                continue
            saas_rows.append([
                str(s.get("vendor") or "-"),
                str(s.get("category") or "-"),
                str(s.get("recordPrefix") or "-"),
            ])
        lines.append("Enterprise SaaS DNS TXT Verification Signals:")
        lines.append(render_table(["SaaS Vendor", "Category", "DNS TXT Prefix"], saas_rows))

    return "\n".join(lines)


def format_headers(payload: Dict[str, Any]) -> str:
    parsed = payload.get("parsedHeaders") or {}
    hsts = parsed.get("hsts") or {}
    csp = parsed.get("csp") or {}
    cookies = payload.get("cookieAudit") or {}
    info_leak = parsed.get("infoLeak") or {}

    lines = [
        f"=== HTTP Security Headers & Set-Cookie Grader: {payload.get('domain', '-')} ===",
        (
            f"Security Score : {fmt_int(payload.get('securityScore'))}/100 | "
            f"Grade: {payload.get('grade') or '-'} | "
            f"HTTP {payload.get('httpStatus') or '-'} ({payload.get('finalUrl') or '-'})"
        ),
        (
            f"HSTS           : {fmt_bool(hsts.get('present'))} (max-age={fmt_int(hsts.get('maxAge'))}, "
            f"subdomains={fmt_bool(hsts.get('includeSubDomains'))}, preload={fmt_bool(hsts.get('preload'))})"
        ),
        (
            f"CSP            : {fmt_bool(csp.get('present'))} ({fmt_int(csp.get('directiveCount'))} directives, "
            f"unsafe-inline={fmt_bool(csp.get('hasUnsafeInline'))}, unsafe-eval={fmt_bool(csp.get('hasUnsafeEval'))})"
        ),
        (
            f"Cookies & Leak : {fmt_int(cookies.get('totalCookies'))} Set-Cookie(s) "
            f"(missing Secure={fmt_int(cookies.get('missingSecureCount'))}, SameSite={fmt_int(cookies.get('missingSameSiteCount'))}) | "
            f"Server/Header Leak: {fmt_bool(info_leak.get('detected'))}"
        ),
        f"Missing Headers: {fmt_list(payload.get('missingHeaders'), max_items=8)}",
    ]

    passed = payload.get("passedChecks") or []
    if passed:
        lines.append("Passed Security Checks:")
        for chk in passed:
            lines.append(f"  + {truncate(chk, 100)}")

    warnings = payload.get("warnings") or []
    if warnings:
        lines.append("Warnings:")
        for w in warnings:
            lines.append(f"  ! {truncate(w, 100)}")

    remed = payload.get("remediation") or []
    if remed:
        rows = [
            [
                str(r.get("priority") or "-"),
                str(r.get("header") or "-"),
                truncate(r.get("recommendation"), 72),
            ]
            for r in remed
            if isinstance(r, dict)
        ]
        lines.append(render_table(["Priority", "Header", "Recommended Remediation"], rows))

    return "\n".join(lines)


def format_subdomains(payload: Dict[str, Any]) -> str:
    issuers = [
        f"{c.get('issuer')} ({fmt_int(c.get('certificateCount'))})"
        for c in (payload.get("caIssuers") or [])
        if isinstance(c, dict) and c.get("issuer")
    ]
    lines = [
        f"=== TLS Certificate Transparency Subdomains & Attack Surface: {payload.get('domain', '-')} ===",
        (
            f"Discovered     : {fmt_int(payload.get('totalUniqueSubdomains'))} unique subdomains "
            f"(showing {fmt_int(payload.get('returnedCount'))}) | "
            f"CT Issuances: {fmt_int(payload.get('issuancesAnalyzed'))}"
        ),
        (
            f"Attack Surface : High-Value Prefixes={fmt_int(payload.get('highValueCount'))} | "
            f"Wildcard Certs={fmt_int(payload.get('wildcardCertCount'))} | "
            f"Expiring <=30d={fmt_int(payload.get('expiringWithin30dCount'))}"
        ),
        f"CA Issuers     : {fmt_list(issuers, max_items=4)}",
        f"Source         : {payload.get('source') or '-'} (Fallback: {fmt_bool(payload.get('usedFallback'))})",
    ]

    hv_rows: List[List[str]] = []
    for hv in payload.get("highValueSubdomains") or []:
        if not isinstance(hv, dict):
            continue
        hv_rows.append([
            str(hv.get("riskLevel") or "-"),
            str(hv.get("matchedPrefix") or "-"),
            truncate(hv.get("subdomain"), 42),
            truncate(hv.get("reason"), 44),
        ])
    if hv_rows:
        lines.append("High-Value Attack Surface Subdomains:")
        lines.append(render_table(["Risk", "Prefix", "Subdomain", "Classification Reason"], hv_rows))

    subs = payload.get("subdomains") or []
    if subs:
        lines.append(f"Sample Subdomains ({len(subs)}): {fmt_list(subs, max_items=10)}")

    return "\n".join(lines)


def format_ai_policy(payload: Dict[str, Any]) -> str:
    summary = payload.get("crawlerSummary") or {}
    llms = payload.get("llmsTxt") or {}
    sec = payload.get("securityTxt") or {}
    lines = [
        f"=== AI Crawler Policy (robots.txt / llms.txt / RFC 9116 security.txt): {payload.get('domain', '-')} ===",
        (
            f"AI Posture     : {payload.get('aiTrainingPosture') or '-'} | "
            f"robots.txt: {fmt_bool(payload.get('robotsTxtPresent'))} | "
            f"Bots (12): ALLOW={fmt_int(summary.get('allowed'))}, PARTIAL={fmt_int(summary.get('partial'))}, "
            f"DISALLOW={fmt_int(summary.get('disallowed'))}, UNSPEC={fmt_int(summary.get('unspecified'))}"
        ),
        (
            f"llms.txt       : {fmt_bool(llms.get('present'))} | "
            f"Title: {truncate(llms.get('title'), 36)} | "
            f"Size: {fmt_int(llms.get('byteLength'))} B | "
            f"Links: {fmt_int(llms.get('linkCount'))} | Sections: {fmt_int(llms.get('sectionCount'))}"
        ),
        (
            f"security.txt   : {fmt_bool(sec.get('present'))} | "
            f"Expired: {fmt_bool(sec.get('isExpired'))} | "
            f"Expires: {sec.get('expires') or '-'} | "
            f"Contacts: {fmt_list(sec.get('contacts'), max_items=2)}"
        ),
    ]

    rows: List[List[str]] = []
    for bot in payload.get("crawlers") or []:
        if not isinstance(bot, dict):
            continue
        rows.append([
            str(bot.get("bot") or "-"),
            str(bot.get("status") or "-"),
            str(bot.get("matchedBy") or "-"),
            truncate(fmt_list(bot.get("disallowRules"), max_items=3), 46),
        ])
    lines.append(render_table(["AI Crawler", "Status", "Matched By", "Disallow Rules"], rows))
    return "\n".join(lines)


def format_redirects(payload: Dict[str, Any]) -> str:
    idn = payload.get("idnHomographRisk") or {}
    lines = [
        f"=== SSRF-Guarded HTTP Redirect Chain & IDN Homograph Audit: {payload.get('inputUrl', '-')} ===",
        (
            f"HTTPS Enforced : {fmt_bool(payload.get('enforcesHttps'))} | "
            f"Hops: {fmt_int(payload.get('hopCount'))} | "
            f"Loop: {fmt_bool(payload.get('hasRedirectLoop'))} | "
            f"Downgraded: {fmt_bool(payload.get('downgradedToHttp'))}"
        ),
        (
            f"Final URL      : {payload.get('finalUrl') or '-'} (HTTP {payload.get('finalStatus') or '-'})"
        ),
        f"Canonical URL  : {payload.get('canonicalUrl') or '-'}",
        (
            f"IDN Homograph  : Risk={idn.get('riskLevel') or '-'} | "
            f"Punycode={fmt_bool(idn.get('isPunycode'))} | "
            f"Mixed Script={fmt_bool(idn.get('mixedScriptWarning'))}"
        ),
    ]

    rows: List[List[str]] = []
    for hop in payload.get("hops") or []:
        if not isinstance(hop, dict):
            continue
        rows.append([
            str(hop.get("step") or "-"),
            str(hop.get("status") or "-"),
            f"{fmt_int(hop.get('latencyMs'))} ms",
            truncate(hop.get("url"), 42),
            truncate(hop.get("location"), 38),
        ])
    lines.append(render_table(["Hop", "HTTP", "Latency", "Request URL", "Location Target"], rows))
    return "\n".join(lines)


def format_dossier(payload: Dict[str, Any]) -> str:
    tech = payload.get("techStackSummary") or {}
    sec = payload.get("securityHeadersSummary") or {}
    ai = payload.get("aiCrawlerSummary") or {}
    redir = payload.get("redirectSummary") or {}
    ct = payload.get("ctSubdomainSummary") or {}

    lines = [
        f"=== Unified Attack Surface Management (ASM) Site Dossier: {payload.get('domain', '-')} ===",
        (
            f"Posture Score  : {fmt_int(payload.get('postureScore'))}/100 | "
            f"Grade: {payload.get('postureGrade') or '-'} | "
            f"Attack Surface Risk Tier: {payload.get('attackSurfaceRiskTier') or '-'}"
        ),
        f"Probes Active  : {fmt_list(payload.get('sourcesSucceeded'), max_items=5)}",
        f"Executive Note : {truncate(payload.get('executiveSummary'), 220)}",
    ]

    top_tech_names = [
        str(t.get("name")) for t in (tech.get("topTechnologies") or []) if isinstance(t, dict) and t.get("name")
    ]
    rows = [
        [
            "Tech Stack & SaaS",
            f"{fmt_int(tech.get('techCount'))} techs · {fmt_int(tech.get('saasSignalCount'))} SaaS DNS",
            truncate(fmt_list(top_tech_names, max_items=5), 56),
        ],
        [
            "Security Headers",
            f"{fmt_int(sec.get('securityScore'))}/100 ({sec.get('grade') or '-'})",
            truncate(f"Missing: {fmt_list(sec.get('missingHeaders'), max_items=3)}", 56),
        ],
        [
            "AI Crawler Policy",
            str(ai.get("aiTrainingPosture") or "-"),
            f"robots={fmt_bool(ai.get('robotsTxtPresent'))} · llms.txt={fmt_bool(ai.get('llmsTxtPresent'))} · security.txt={fmt_bool(ai.get('securityTxtPresent'))}",
        ],
        [
            "Redirect & HTTPS",
            f"HTTPS={fmt_bool(redir.get('enforcesHttps'))} ({fmt_int(redir.get('hopCount'))} hops)",
            truncate(f"{redir.get('finalUrl') or '-'} (IDN={redir.get('idnRiskLevel') or 'NONE'})", 56),
        ],
        [
            "CT Subdomains",
            f"{fmt_int(ct.get('totalUniqueSubdomains'))} unique · {fmt_int(ct.get('highValueCount'))} high-val",
            f"Wildcards={fmt_int(ct.get('wildcardCertCount'))} · Expiring<=30d={fmt_int(ct.get('expiringWithin30dCount'))}",
        ],
    ]
    lines.append(render_table(["ASM Pillar", "Score / Metric", "Key Findings"], rows))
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
        help="Slack or Discord webhook URL to alert on critical subdomains, low security header grades, expiring TLS certs, HTTP downgrades, or high ASM risk.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="asm_scanner.py",
        description=(
            "Website Tech Stack (75+ BuiltWith/Wappalyzer Alt), HTTP Security Headers Grader, "
            "TLS CT Subdomains, AI Crawler Policy (robots.txt/llms.txt/security.txt), Redirect Chain & "
            "Unified ASM Site Dossier CLI (Python stdlib-only, zero signup preview + instant --trial-key)."
        ),
    )
    _add_shared_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=False)

    p_tech = sub.add_parser("tech", help="Fingerprint 75+ website technologies & SaaS DNS TXT signals")
    p_tech.add_argument("domain", nargs="?", default="stripe.com", help="Public domain to fingerprint (default: stripe.com)")
    _add_shared_flags(p_tech, is_subparser=True)

    p_headers = sub.add_parser("headers", help="Audit HTTPS security headers & Set-Cookie flags (0-100 score, A+..F)")
    p_headers.add_argument("domain", nargs="?", default="stripe.com", help="Public domain to grade (default: stripe.com)")
    _add_shared_flags(p_headers, is_subparser=True)

    p_sub = sub.add_parser("subdomains", help="Discover TLS Certificate Transparency subdomains & high-value attack surfaces")
    p_sub.add_argument("domain", nargs="?", default="stripe.com", help="Root public domain (default: stripe.com)")
    p_sub.add_argument("--limit", type=int, default=None, help="Maximum subdomains to return (1-200)")
    _add_shared_flags(p_sub, is_subparser=True)

    p_ai = sub.add_parser("ai-policy", help="Audit 12 AI crawlers in robots.txt, llms.txt & RFC 9116 security.txt")
    p_ai.add_argument("domain", nargs="?", default="stripe.com", help="Public domain to audit (default: stripe.com)")
    _add_shared_flags(p_ai, is_subparser=True)

    p_redir = sub.add_parser("redirects", help="SSRF-guarded manual HTTP redirect tracer (up to 8 hops) & IDN check")
    p_redir.add_argument("target", nargs="?", default=None, help="URL (http://stripe.com) or bare domain (stripe.com)")
    p_redir.add_argument("--url", dest="url_flag", default=None, help="Explicit http:// or https:// URL to trace")
    p_redir.add_argument("--domain", dest="domain_flag", default=None, help="Bare domain to trace from http://<domain>/")
    _add_shared_flags(p_redir, is_subparser=True)

    p_dossier = sub.add_parser("dossier", help="Unified single-call ASM Site Dossier (all 5 probes in parallel)")
    p_dossier.add_argument("domain", nargs="?", default="stripe.com", help="Public domain for unified ASM synthesis (default: stripe.com)")
    _add_shared_flags(p_dossier, is_subparser=True)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command and not args.trial_key:
        parser.print_help(sys.stderr)
        return 2

    client = WebAsmClient(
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
        if cmd == "tech":
            payload, raw = client.get("tech-stack", {"domain": normalize_domain(args.domain)})
            rendered = format_tech(payload)
        elif cmd == "headers":
            payload, raw = client.get("security-headers", {"domain": normalize_domain(args.domain)})
            rendered = format_headers(payload)
        elif cmd == "subdomains":
            params: Dict[str, Any] = {"domain": normalize_domain(args.domain)}
            if args.limit is not None:
                params["limit"] = args.limit
            payload, raw = client.get("ct-subdomains", params)
            rendered = format_subdomains(payload)
        elif cmd == "ai-policy":
            payload, raw = client.get("ai-crawler-policy", {"domain": normalize_domain(args.domain)})
            rendered = format_ai_policy(payload)
        elif cmd == "redirects":
            params = resolve_redirect_params(
                target=args.target,
                url_flag=args.url_flag,
                domain_flag=args.domain_flag,
            )
            payload, raw = client.get("redirect-chain", params)
            rendered = format_redirects(payload)
        elif cmd == "dossier":
            payload, raw = client.get("site-dossier", {"domain": normalize_domain(args.domain)})
            rendered = format_dossier(payload)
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
