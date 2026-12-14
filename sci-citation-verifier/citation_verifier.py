#!/usr/bin/env python3
"""AI Citation Hallucination Verifier, OpenAlex 250M+ Papers, NCBI PubMed & arXiv Research CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode calling /v1/preview/sci/*,
or unlocks full uncapped CrossRef + OpenAlex (250M+ works) citation/retraction checks,
25-paper OpenAlex search, 15-author ORCID/h-index disambiguation, live NCBI PubMed
clinical literature, newest arXiv preprints & unified 3-repository R&D topic frontier
briefings (/v1/sci/*) automatically when WEBIN_API_KEY (free instant 25-call
WEBIN_TRIAL_... key via --trial-key or Polar $19/mo All-Access across all 100 Webin
Studio APIs / 10 gateways) or RAPIDAPI_KEY is set.

Powered by Webin Studio AI Citation Hallucination Verifier, OpenAlex, PubMed & arXiv API:
  https://webinstudio-sci-citation-api.thenthenthen.workers.dev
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

DIRECT_BASE_URL = "https://webinstudio-sci-citation-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "ai-citation-hallucination-verifier-openalex-pubmed-arxiv-api.p.rapidapi.com"
RAPIDAPI_HUB_URL = "https://rapidapi.com/organization/webinstudio-plugins"
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_URL = "https://mcpize.com/marketplace"
PLAYGROUND_URL = "https://webinstudio-plugins.github.io/webin-studio-products/citation-verifier.html"
PRODUCTS_PORTAL_URL = "https://webinstudio-plugins.github.io/webin-studio-products/"
REGISTRY_SERVER_ID = "io.github.webinstudio-plugins/sci-citation-intel-mcp@1.0.0"
USER_AGENT = (
    "webinstudio-sci-citation-verifier/1.0.0 "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)

DOI_PATTERN = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?10\.\d{4,9}/\S+$", re.I)
ARXIV_CAT_PATTERN = re.compile(r"^[a-zA-Z0-9-]+\.[a-zA-Z0-9-]+$")

ALERT_HALLUCINATED = "LIKELY_HALLUCINATED_FAKE"
ALERT_RETRACTED = "RETRACTED_PAPER_WARNING"
ALERT_PARTIAL_MISMATCH = "PARTIAL_MISMATCH"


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


def fmt_pct(val: Any, digits: int = 1) -> str:
    if val is None or val == "":
        return "-"
    try:
        n = float(val)
        pct = n * 100.0 if 0.0 <= n <= 1.0 else n
        return f"{pct:.{digits}f}%"
    except (TypeError, ValueError):
        return str(val)


def fmt_float(val: Any, digits: int = 2) -> str:
    if val is None or val == "":
        return "-"
    try:
        return f"{float(val):,.{digits}f}"
    except (TypeError, ValueError):
        return str(val)


def fmt_bool(val: Any, yes: str = "YES", no: str = "NO") -> str:
    if val is None:
        return "-"
    return yes if bool(val) else no


def fmt_list(vals: Any, max_items: int = 4) -> str:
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


def looks_like_doi(text: Optional[str]) -> bool:
    if not text:
        return False
    return bool(DOI_PATTERN.match(text.strip()))


def looks_like_arxiv_category(text: Optional[str]) -> bool:
    if not text:
        return False
    return bool(ARXIV_CAT_PATTERN.match(text.strip()))


def resolve_verify_params(
    target: Optional[List[str]] = None,
    doi_flag: Optional[str] = None,
    title_flag: Optional[str] = None,
    author_flag: Optional[str] = None,
    year_flag: Optional[int] = None,
) -> Dict[str, Any]:
    """Resolve flexible verify CLI arguments into /verify-citation query params."""
    doi = (doi_flag or "").strip() or None
    title = (title_flag or "").strip() or None
    joined = " ".join(t.strip() for t in (target or []) if t and t.strip()).strip()

    if joined:
        if not doi and looks_like_doi(joined):
            doi = joined
        elif not title:
            title = joined

    if not doi and not title:
        doi = "10.1038/nature14539"

    params: Dict[str, Any] = {}
    if doi:
        params["doi"] = doi
    if title:
        params["title"] = title
    if author_flag and author_flag.strip():
        params["author"] = author_flag.strip()
    if year_flag is not None:
        params["year"] = int(year_flag)
    return params


def resolve_arxiv_params(
    target: Optional[List[str]] = None,
    category_flag: Optional[str] = None,
    query_flag: Optional[str] = None,
    limit: Optional[int] = None,
) -> Dict[str, Any]:
    """Resolve flexible arXiv radar args (category like cs.AI or keyword query)."""
    category = (category_flag or "").strip() or None
    query = (query_flag or "").strip() or None
    joined = " ".join(t.strip() for t in (target or []) if t and t.strip()).strip()

    if joined:
        if not category and looks_like_arxiv_category(joined):
            category = joined
        elif not query:
            query = joined

    if not category and not query:
        category = "cs.AI"

    params: Dict[str, Any] = {}
    if category:
        params["category"] = category
    if query:
        params["query"] = query
    if limit is not None:
        params["limit"] = int(limit)
    return params


class SciCitationClient:
    """Zero-dependency HTTP client for Webin Studio AI Citation Verifier & Research API."""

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
            path = f"/v1/preview/sci/{ep}"
            url = f"{self.base_url}{path}"
        elif mode in ("webin_api_key", "free_trial"):
            path = f"/v1/sci/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/sci/{ep}"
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
    """Return high-signal citation integrity triggers for Slack/Discord webhook alerts.

    Triggers on:
      - citationVerdict == LIKELY_HALLUCINATED_FAKE
      - citationVerdict == RETRACTED_PAPER_WARNING or isRetracted == True
      - citationVerdict == PARTIAL_MISMATCH
      - Any returned paper in search/frontier flagged with isRetracted == True
    """
    triggers: List[str] = []

    def _add(tag: str) -> None:
        if tag not in triggers:
            triggers.append(tag)

    verdict = str(payload.get("citationVerdict") or "").strip().upper()
    if verdict == ALERT_HALLUCINATED:
        _add(ALERT_HALLUCINATED)
    elif verdict == ALERT_RETRACTED:
        _add(ALERT_RETRACTED)
    elif verdict == ALERT_PARTIAL_MISMATCH:
        _add(ALERT_PARTIAL_MISMATCH)

    if payload.get("isRetracted") is True:
        _add(ALERT_RETRACTED)

    for list_key in ("papers", "topCitedFoundationalPapers"):
        items = payload.get(list_key)
        if isinstance(items, list):
            for p in items:
                if isinstance(p, dict) and p.get("isRetracted") is True:
                    _add(ALERT_RETRACTED)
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
    q = payload.get("query")
    if isinstance(q, dict):
        target = q.get("doi") or q.get("title") or "-"
    else:
        target = payload.get("topic") or q or payload.get("category") or "-"
    tags = "+".join(triggers)
    header = f"[Webin AI Citation Verifier Alert: {tags}] cmd={command} target={target}"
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


def print_upgrade_footer(client: SciCitationClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "free_trial":
        remaining = client.last_response_headers.get("x-webin-trial-remaining")
        rem_text = f" ({remaining} trial calls remaining)" if remaining is not None else ""
        print(
            f"\n[Free Trial Mode{rem_text}] Using instant 25-call WEBIN_TRIAL_ key across all 10 gateways (100 APIs)."
        )
        print(
            f"  - Upgrade anytime to Polar $19/mo All-Access Pro Key (100 APIs, unlimited daily cap): {POLAR_PRO_URL}"
        )
        return

    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (top 2-3 papers/authors/articles). "
            "Unlock full 25-paper OpenAlex/PubMed/arXiv queries & deep verification:"
        )
        print("  - Instant Free 25-Call Trial Key (no card, 10 gateways / 100 APIs):    python citation_verifier.py --trial-key")
        print(f"  - Polar $19/mo All-Access Pro Key (100 APIs across 10 gateways):       {POLAR_PRO_URL}")
        print(f"  - Live Browser Playground #12 (Zero Signup + 1-Click Trial Key):       {PLAYGROUND_URL}")
        print(f"  - Official MCP Registry #11:                                           {REGISTRY_SERVER_ID}")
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
        "  python citation_verifier.py verify 10.1038/nature14539",
        '  python citation_verifier.py frontier "GLP-1 receptor agonist"',
        "",
        f"Upgrade ($19/mo All-Access, 100 APIs): {POLAR_PRO_URL}",
    ]
    return "\n".join(lines)


def format_verify(payload: Dict[str, Any]) -> str:
    q = payload.get("query") or {}
    target_label = q.get("doi") or q.get("title") or "-"
    retracted = bool(payload.get("isRetracted"))
    retr_details = payload.get("retractionDetails") or {}
    checks = payload.get("checks") or {}

    lines = [
        f"=== AI Citation Hallucination & Retraction Verifier: {truncate(target_label, 72)} ===",
        (
            f"Verdict        : {payload.get('citationVerdict') or '-'} | "
            f"Confidence: {fmt_int(payload.get('matchConfidence'))}/100 | "
            f"Retracted: {fmt_bool(retracted, 'YES (WARNING!)', 'NO')}"
        ),
        (
            f"Similarity     : Title {fmt_pct(payload.get('titleSimilarity'))} | "
            f"Token Jaccard {fmt_pct(payload.get('tokenJaccard'))} | "
            f"Candidates Checked: {fmt_int(payload.get('candidatesChecked'))}"
        ),
        (
            f"Canonical Work : {truncate(payload.get('canonicalTitle'), 90)} "
            f"({payload.get('publicationYear') or '-'})"
        ),
        (
            f"DOI & Venue    : {payload.get('canonicalDoi') or '-'} | "
            f"Venue: {payload.get('venue') or '-'} | "
            f"Citations: {fmt_int(payload.get('citedByCount'))}"
        ),
        f"Authors        : {fmt_list(payload.get('authors'), max_items=6)}",
        f"Open Access PDF: {payload.get('openAccessPdfUrl') or '-'}",
        (
            f"Checks         : DOI={fmt_bool(checks.get('doiResolved'))} | "
            f"Title={fmt_bool(checks.get('titleMatched'))} | "
            f"Author={fmt_bool(checks.get('authorMatched'))} | "
            f"Year={fmt_bool(checks.get('yearMatched'))}"
        ),
    ]
    if retracted and isinstance(retr_details, dict):
        lines.append(
            f"Retraction Info: Notice DOI={retr_details.get('noticeDoi') or '-'} | "
            f"Date={retr_details.get('noticeDate') or '-'} | "
            f"Sources={fmt_list(retr_details.get('sources'), max_items=4)}"
        )
    closest = payload.get("closestCandidate")
    if isinstance(closest, dict) and not payload.get("canonicalDoi"):
        lines.append(
            f"Closest Real   : {truncate(closest.get('title'), 72)} "
            f"({closest.get('year') or '-'}, DOI: {closest.get('doi') or '-'})"
        )
    reasons = payload.get("verificationReasons") or []
    if reasons:
        lines.append("Verification Reasons:")
        for r in reasons:
            lines.append(f"  - {r}")
    return "\n".join(lines)


def format_search(payload: Dict[str, Any]) -> str:
    filters = payload.get("filters") or {}
    lines = [
        f"=== OpenAlex 250M+ Scholarly Paper Search: \"{payload.get('query', '-')}\" ===",
        (
            f"Matches        : {fmt_int(payload.get('totalCount'))} total "
            f"(showing {fmt_int(payload.get('returnedCount'))}) | "
            f"Sort: {payload.get('sort') or '-'} | "
            f"From Year: {filters.get('fromYear') or 'Any'} | "
            f"OA Only: {fmt_bool(filters.get('openAccessOnly'))}"
        ),
        f"Source         : {payload.get('source') or '-'}",
    ]
    rows: List[List[str]] = []
    for p in payload.get("papers") or []:
        if not isinstance(p, dict):
            continue
        rows.append([
            str(p.get("year") or "-"),
            fmt_int(p.get("citedByCount")),
            truncate(p.get("title"), 48),
            truncate(fmt_list(p.get("authors"), max_items=2), 26),
            truncate(p.get("venue"), 20),
            "RETRACTED" if p.get("isRetracted") else (p.get("doi") or "-"),
        ])
    lines.append(render_table(["Year", "Citations", "Title", "Authors", "Venue", "DOI / Status"], rows))
    return "\n".join(lines)


def format_author(payload: Dict[str, Any]) -> str:
    top = payload.get("topAuthor") or {}
    insts = [i.get("name") for i in (top.get("lastKnownInstitutions") or []) if isinstance(i, dict) and i.get("name")]
    lines = [
        f"=== OpenAlex Researcher Disambiguation & Bibliometrics: \"{payload.get('query', '-')}\" ===",
        (
            f"Top Match      : {top.get('displayName') or '-'} | "
            f"h-index: {fmt_int(top.get('hIndex'))} | "
            f"i10-index: {fmt_int(top.get('i10Index'))} | "
            f"2yr Mean Cited: {fmt_float(top.get('twoYearMeanCitedness'), 2)}"
        ),
        (
            f"Totals         : Works {fmt_int(top.get('worksCount'))} | "
            f"Citations {fmt_int(top.get('citedByCount'))} | "
            f"ORCID: {top.get('orcid') or '-'}"
        ),
        f"Institutions   : {fmt_list(insts, max_items=3)}",
        f"Source         : {payload.get('source') or '-'}",
    ]
    rows: List[List[str]] = []
    for a in payload.get("authors") or []:
        if not isinstance(a, dict):
            continue
        a_insts = [i.get("name") for i in (a.get("lastKnownInstitutions") or []) if isinstance(i, dict) and i.get("name")]
        rows.append([
            truncate(a.get("displayName"), 24),
            fmt_int(a.get("hIndex")),
            fmt_int(a.get("i10Index")),
            fmt_int(a.get("worksCount")),
            fmt_int(a.get("citedByCount")),
            truncate(a_insts[0] if a_insts else "-", 32),
        ])
    lines.append(render_table(["Researcher", "h-index", "i10", "Works", "Citations", "Primary Institution"], rows))
    return "\n".join(lines)


def format_pubmed(payload: Dict[str, Any]) -> str:
    lines = [
        f"=== Live NCBI PubMed Biomedical & Clinical Literature: \"{payload.get('query', '-')}\" ===",
        (
            f"Matches        : {fmt_int(payload.get('totalMatchingCount'))} PubMed records "
            f"(showing {fmt_int(payload.get('returnedCount'))}) | "
            f"Sort: {payload.get('sort') or '-'}"
        ),
    ]
    rows: List[List[str]] = []
    for art in payload.get("articles") or []:
        if not isinstance(art, dict):
            continue
        rows.append([
            str(art.get("pmid") or "-"),
            str(art.get("pubDate") or "-"),
            truncate(art.get("journalAbbrev") or art.get("journal"), 22),
            truncate(art.get("title"), 52),
            str(art.get("doi") or "-"),
        ])
    lines.append(render_table(["PMID", "Pub Date", "Journal", "Title", "DOI"], rows))
    return "\n".join(lines)


def format_arxiv(payload: Dict[str, Any]) -> str:
    scope = payload.get("category") or payload.get("query") or "-"
    lines = [
        f"=== Live arXiv Preprint Radar: {scope} ===",
        (
            f"Matches        : {fmt_int(payload.get('totalResults'))} preprints "
            f"(showing {fmt_int(payload.get('returnedCount'))}) | "
            f"Category: {payload.get('category') or 'All'} | "
            f"Query: {payload.get('query') or '-'}"
        ),
    ]
    rows: List[List[str]] = []
    for pre in payload.get("preprints") or []:
        if not isinstance(pre, dict):
            continue
        rows.append([
            str(pre.get("arxivId") or "-"),
            str(pre.get("published") or "-")[:10],
            str(pre.get("primaryCategory") or "-"),
            truncate(pre.get("title"), 50),
            truncate(fmt_list(pre.get("authors"), max_items=2), 26),
        ])
    lines.append(render_table(["arXiv ID", "Published", "Primary", "Title", "Authors"], rows))
    return "\n".join(lines)


def format_frontier(payload: Dict[str, Any]) -> str:
    brk = payload.get("signalBreakdown") or {}
    lines = [
        f"=== Unified R&D Topic Frontier Briefing: \"{payload.get('topic', '-')}\" ===",
        (
            f"Signals        : {fmt_int(payload.get('totalAcademicSignals'))} total | "
            f"Maturity: {payload.get('frontierMaturity') or '-'} | "
            f"Domain: {payload.get('domainProfile') or '-'}"
        ),
        (
            f"Repositories   : OpenAlex {fmt_int(brk.get('openAlexWorksTotal'))} | "
            f"arXiv {fmt_int(brk.get('arxivPreprintsTotal'))} | "
            f"PubMed {fmt_int(brk.get('pubmedClinicalTotal'))} | "
            f"Active: {fmt_list(brk.get('sourcesSucceeded'), max_items=3)}"
        ),
    ]
    highlights = payload.get("highlights") or []
    if highlights:
        lines.append("Executive Highlights:")
        for h in highlights:
            lines.append(f"  - {truncate(h, 115)}")

    rows: List[List[str]] = []
    for p in payload.get("topCitedFoundationalPapers") or []:
        if isinstance(p, dict):
            rows.append([
                "OpenAlex",
                str(p.get("year") or "-"),
                truncate(p.get("title"), 52),
                f"{fmt_int(p.get('citedByCount'))} cites",
            ])
    for pre in payload.get("newestArxivPreprints") or []:
        if isinstance(pre, dict):
            rows.append([
                "arXiv",
                str(pre.get("published") or "-")[:10],
                truncate(pre.get("title"), 52),
                str(pre.get("arxivId") or "-"),
            ])
    for art in payload.get("latestPubMedClinicalPapers") or []:
        if isinstance(art, dict):
            rows.append([
                "PubMed",
                str(art.get("pubDate") or "-"),
                truncate(art.get("title"), 52),
                f"PMID {art.get('pmid') or '-'}",
            ])
    lines.append(render_table(["Source", "Date / Year", "Work Title", "Metric / ID"], rows))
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
        help="Slack or Discord webhook URL to alert on LIKELY_HALLUCINATED_FAKE, RETRACTED_PAPER_WARNING, or PARTIAL_MISMATCH.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="citation_verifier.py",
        description=(
            "AI Citation Hallucination Verifier, OpenAlex 250M+ Papers, Researcher h-index, "
            "NCBI PubMed & arXiv Research CLI (Python stdlib-only, zero signup preview + instant --trial-key)."
        ),
    )
    _add_shared_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=False)

    p_verify = sub.add_parser("verify", help="Verify a citation DOI/title for hallucinations & retractions (CrossRef + OpenAlex)")
    p_verify.add_argument("target", nargs="*", help="DOI (e.g. 10.1038/nature14539) or paper title")
    p_verify.add_argument("--doi", dest="doi_flag", default=None, help="Canonical DOI to verify")
    p_verify.add_argument("--title", dest="title_flag", default=None, help="Paper title to cross-check")
    p_verify.add_argument("--author", dest="author_flag", default=None, help="Expected author name or surname")
    p_verify.add_argument("--year", dest="year_flag", type=int, default=None, help="Expected publication year")
    _add_shared_flags(p_verify, is_subparser=True)

    p_search = sub.add_parser("search", help="Search 250M+ OpenAlex scholarly works with year, OA & citation sorting")
    p_search.add_argument("query", nargs="*", help="Search query (default: 'attention is all you need')")
    p_search.add_argument("--from-year", dest="from_year", type=int, default=None, help="Minimum publication year")
    p_search.add_argument("--open-access", dest="open_access", action="store_true", default=False, help="Restrict to Open Access works")
    p_search.add_argument("--sort", default="cited_by_count", choices=["cited_by_count", "relevance", "publication_date"], help="Sort order")
    p_search.add_argument("--limit", type=int, default=None, help="Maximum papers to return (1-25)")
    _add_shared_flags(p_search, is_subparser=True)

    p_author = sub.add_parser("author", help="OpenAlex researcher disambiguation, ORCID, h-index & i10-index")
    p_author.add_argument("query", nargs="*", help="Researcher name (default: 'Yoshua Bengio')")
    p_author.add_argument("--limit", type=int, default=None, help="Maximum author profiles (1-15)")
    _add_shared_flags(p_author, is_subparser=True)

    p_pubmed = sub.add_parser("pubmed", help="Live NCBI PubMed biomedical & clinical literature search")
    p_pubmed.add_argument("query", nargs="*", help="Biomedical query (default: 'semaglutide')")
    p_pubmed.add_argument("--sort", default="date", choices=["date", "relevance"], help="PubMed sort order")
    p_pubmed.add_argument("--limit", type=int, default=None, help="Maximum articles to return (1-25)")
    _add_shared_flags(p_pubmed, is_subparser=True)

    p_arxiv = sub.add_parser("arxiv", help="Live newest arXiv preprint radar by category or keyword")
    p_arxiv.add_argument("target", nargs="*", help="arXiv category (e.g. cs.AI, cs.LG) or keyword query")
    p_arxiv.add_argument("--category", "-c", dest="category_flag", default=None, help="arXiv category (e.g. cs.AI)")
    p_arxiv.add_argument("--query", "-q", dest="query_flag", default=None, help="Keyword search query")
    p_arxiv.add_argument("--limit", type=int, default=None, help="Maximum preprints to return (1-25)")
    _add_shared_flags(p_arxiv, is_subparser=True)

    p_frontier = sub.add_parser("frontier", help="Unified R&D Topic Frontier Briefing (OpenAlex + arXiv + PubMed)")
    p_frontier.add_argument("topic", nargs="*", help="Research topic (default: 'GLP-1 receptor agonist')")
    p_frontier.add_argument("--limit", type=int, default=None, help="Items per repository (1-10)")
    _add_shared_flags(p_frontier, is_subparser=True)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command and not args.trial_key:
        parser.print_help(sys.stderr)
        return 2

    client = SciCitationClient(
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
        if cmd == "verify":
            params = resolve_verify_params(
                target=args.target,
                doi_flag=args.doi_flag,
                title_flag=args.title_flag,
                author_flag=args.author_flag,
                year_flag=args.year_flag,
            )
            payload, raw = client.get("verify-citation", params)
            rendered = format_verify(payload)
        elif cmd == "search":
            q = " ".join(args.query).strip() if args.query else "attention is all you need"
            params = {"query": q, "sort": args.sort}
            if args.from_year is not None:
                params["fromYear"] = args.from_year
            if args.open_access:
                params["openAccessOnly"] = True
            if args.limit is not None:
                params["limit"] = args.limit
            payload, raw = client.get("paper-search", params)
            rendered = format_search(payload)
        elif cmd == "author":
            q = " ".join(args.query).strip() if args.query else "Yoshua Bengio"
            params = {"query": q}
            if args.limit is not None:
                params["limit"] = args.limit
            payload, raw = client.get("author-profile", params)
            rendered = format_author(payload)
        elif cmd == "pubmed":
            q = " ".join(args.query).strip() if args.query else "semaglutide"
            params = {"query": q, "sort": args.sort}
            if args.limit is not None:
                params["limit"] = args.limit
            payload, raw = client.get("pubmed-clinical", params)
            rendered = format_pubmed(payload)
        elif cmd == "arxiv":
            params = resolve_arxiv_params(
                target=args.target,
                category_flag=args.category_flag,
                query_flag=args.query_flag,
                limit=args.limit,
            )
            payload, raw = client.get("arxiv-radar", params)
            rendered = format_arxiv(payload)
        elif cmd == "frontier":
            topic = " ".join(args.topic).strip() if args.topic else "GLP-1 receptor agonist"
            params = {"topic": topic}
            if args.limit is not None:
                params["limit"] = args.limit
            payload, raw = client.get("topic-frontier", params)
            rendered = format_frontier(payload)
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
