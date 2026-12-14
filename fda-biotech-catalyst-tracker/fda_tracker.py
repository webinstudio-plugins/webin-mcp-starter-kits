#!/usr/bin/env python3
"""US FDA Drug Approvals, Safety (FAERS), Recalls & ClinicalTrials.gov v2 Biotech Catalyst CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode, or unlocks full uncapped
datasets automatically when WEBIN_API_KEY (Polar $19/mo All-Access across all 58
Webin Studio APIs) or RAPIDAPI_KEY (RapidAPI Hub #7) is configured.

Powered by Webin Studio US FDA & ClinicalTrials.gov v2 Biotech API:
  https://webinstudio-fda-clinical-api.thenthenthen.workers.dev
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

DIRECT_BASE_URL = "https://webinstudio-fda-clinical-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "us-fda-drug-approvals-safety-clinicaltrials-api.p.rapidapi.com"
RAPIDAPI_HUB_URL = (
    "https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default/api/"
    "us-fda-drug-approvals-safety-clinicaltrials-api"
)
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_FDA_URL = "https://mcpize.com/mcp/us-fda-clinical-trials-biotech-mcp"
USER_AGENT = "webinstudio-fda-biotech-catalyst-tracker/1.0.0 (+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"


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


class FdaClinicalClient:
    """Zero-dependency HTTP client for Webin Studio US FDA & ClinicalTrials API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        rapidapi_key: Optional[str] = None,
        rapidapi_host: Optional[str] = None,
        base_url: str = DIRECT_BASE_URL,
        force_preview: bool = False,
        timeout: int = 25,
    ) -> None:
        self.api_key = (api_key or os.environ.get("WEBIN_API_KEY") or "").strip()
        self.rapidapi_key = (rapidapi_key or os.environ.get("RAPIDAPI_KEY") or "").strip()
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
            path = f"/v1/preview/fda/{ep}"
            url = f"{self.base_url}{path}"
        elif mode == "webin_api_key":
            path = f"/v1/fda/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/fda/{ep}"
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


def print_upgrade_footer(client: FdaClinicalClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (top 3 rows / trimmed label). "
            "Unlock uncapped catalysts, 50-row screens & full SPL labels:"
        )
        print(f"  - Polar $19/mo All-Access Pro Key (58 APIs, WEBIN_API_KEY): {POLAR_PRO_URL}")
        print(f"  - RapidAPI Hub #7 (US FDA & ClinicalTrials, RAPIDAPI_KEY):  {RAPIDAPI_HUB_URL}")
        print(f"  - MCPize 1-Click MCP Server (Claude/Cursor/VS Code):        {MCPIZE_FDA_URL}")


def format_catalysts(payload: Dict[str, Any]) -> str:
    win = payload.get("window") or {}
    urg = payload.get("urgencySummary") or {}
    lines = [
        (
            f"=== US Biotech Phase 2/3 Catalyst Calendar "
            f"({win.get('startDate', '-')} -> {win.get('endDate', '-')}, {win.get('monthsAhead', '-')}m) ==="
        ),
        (
            f"Matching Catalysts: {fmt_int(payload.get('totalMatchingCatalysts'))} | "
            f"Returned: {payload.get('catalystsCount', len(payload.get('catalysts') or []))} | "
            f"Imminent <=30d: {urg.get('imminent30d', 0)} | "
            f"Near-Term <=90d: {urg.get('nearTerm90d', 0)} | "
            f"Mid-Term: {urg.get('midTerm', 0)}"
        ),
    ]
    rows: List[List[str]] = []
    for c in payload.get("catalysts") or []:
        rows.append([
            str(c.get("primaryCompletionDate") or "-"),
            f"{c.get('daysRemaining', '-')}d",
            str(c.get("catalystUrgency") or "-"),
            str(c.get("nctId") or "-"),
            truncate(c.get("sponsor"), 20),
            str(c.get("phase") or "-"),
            truncate(c.get("drugInterventions"), 24),
            truncate(c.get("condition"), 26),
            fmt_int(c.get("enrollment")),
        ])
    lines.append(
        render_table(
            ["Readout", "T-Minus", "Urgency", "NCT ID", "Sponsor", "Phase", "Drug / Biologic", "Condition", "Enroll"],
            rows,
        )
    )
    return "\n".join(lines)


def format_trials(payload: Dict[str, Any]) -> str:
    flt = payload.get("filters") or {}
    lines = [
        (
            f"=== ClinicalTrials.gov v2 Search | "
            f"Condition: {flt.get('condition') or '*'} | "
            f"Sponsor: {flt.get('sponsor') or '*'} | "
            f"Phases: {','.join(flt.get('phases') or []) or 'ALL'} ==="
        ),
        f"Total Matches: {fmt_int(payload.get('totalMatches'))} | Returned: {payload.get('trialsCount', len(payload.get('trials') or []))}",
    ]
    rows: List[List[str]] = []
    for t in payload.get("trials") or []:
        intervs = [
            i.get("name") for i in (t.get("interventions") or []) if isinstance(i, dict) and i.get("name")
        ]
        rows.append([
            str(t.get("nctId") or "-"),
            truncate(t.get("sponsor"), 20),
            ",".join(t.get("phases") or []) or "-",
            str(t.get("status") or "-"),
            fmt_int(t.get("enrollment")),
            str(t.get("primaryCompletionDate") or "-"),
            f"{t.get('daysUntilPrimaryCompletion', '-')}d" if t.get("daysUntilPrimaryCompletion") is not None else "-",
            truncate(intervs, 22),
            truncate(t.get("title"), 34),
        ])
    lines.append(
        render_table(
            ["NCT ID", "Sponsor", "Phase", "Status", "Enroll", "Readout", "Countdown", "Interventions", "Title"],
            rows,
        )
    )
    return "\n".join(lines)


def format_approvals(payload: Dict[str, Any]) -> str:
    flt = payload.get("filters") or {}
    lines = [
        (
            f"=== US FDA Drugs@FDA Approvals | "
            f"Drug: {flt.get('drug') or '*'} | Sponsor: {flt.get('sponsor') or '*'} | "
            f"Updated: {payload.get('lastUpdated', '-')} ==="
        ),
        f"Total Matches: {fmt_int(payload.get('totalMatches'))} | Returned: {payload.get('approvalsCount', len(payload.get('approvals') or []))}",
    ]
    rows: List[List[str]] = []
    for a in payload.get("approvals") or []:
        rows.append([
            str(a.get("applicationNumber") or "-"),
            str(a.get("applicationType") or "-"),
            truncate(a.get("brandNames"), 20),
            truncate(a.get("activeIngredients") or a.get("genericNames"), 20),
            truncate(a.get("sponsorName"), 16),
            str(a.get("originalApprovalDate") or "-"),
            f"{a.get('latestSubmissionType', '-')}/{a.get('latestSubmissionStatus', '-')} ({a.get('latestSubmissionDate', '-')})",
            truncate(a.get("pharmClass"), 26),
        ])
    lines.append(
        render_table(
            ["App #", "Type", "Brand(s)", "Active Ingredient", "Sponsor", "Orig Appr", "Latest Submission", "Pharm Class"],
            rows,
        )
    )
    return "\n".join(lines)


def format_adverse(payload: Dict[str, Any]) -> str:
    lines = [
        (
            f"=== US FDA FAERS Adverse Event Safety Signal: {payload.get('drug', '-')} "
            f"(seriousOnly={payload.get('seriousOnly', False)}) ==="
        ),
        (
            f"Total Reports: {fmt_int(payload.get('totalReports'))} | "
            f"Serious: {fmt_int(payload.get('seriousReports'))} ({fmt_pct(payload.get('seriousRatePct'))}) | "
            f"Non-Serious: {fmt_int(payload.get('nonSeriousReports'))} | "
            f"Risk Tier: {payload.get('riskSignalTier', '-')}"
        ),
    ]
    rows: List[List[str]] = []
    for rx in payload.get("topReactions") or []:
        rows.append([
            truncate(rx.get("reaction"), 36),
            fmt_int(rx.get("count")),
            fmt_pct(rx.get("sharePct")),
        ])
    lines.append(render_table(["Top MedDRA Reaction", "Reports", "Share %"], rows))

    outcomes = payload.get("patientOutcomes") or []
    if outcomes:
        out_str = " | ".join(
            f"{o.get('outcome')}: {fmt_int(o.get('count'))} ({fmt_pct(o.get('sharePct'))})"
            for o in outcomes[:4]
        )
        lines.append(f"Patient Outcomes: {out_str}")
    return "\n".join(lines)


def format_recalls(payload: Dict[str, Any]) -> str:
    sb = payload.get("severityBreakdown") or {}
    lines = [
        f"=== US FDA Drug Enforcement & Recalls Monitor (Updated: {payload.get('lastUpdated', '-')}) ===",
        (
            f"Matches: {fmt_int(payload.get('totalMatches'))} | Returned: {payload.get('recallsCount', len(payload.get('recalls') or []))} | "
            f"Severity Totals -> Class I: {fmt_int(sb.get('classI'))} | "
            f"Class II: {fmt_int(sb.get('classII'))} | Class III: {fmt_int(sb.get('classIII'))}"
        ),
    ]
    rows: List[List[str]] = []
    for r in payload.get("recalls") or []:
        rows.append([
            str(r.get("reportDate") or "-"),
            str(r.get("recallNumber") or "-"),
            str(r.get("classification") or "-"),
            str(r.get("status") or "-"),
            truncate(r.get("recallingFirm"), 22),
            truncate(r.get("brandNames") or r.get("productDescription"), 24),
            truncate(r.get("reasonForRecall"), 34),
        ])
    lines.append(
        render_table(
            ["Report Date", "Recall #", "Class", "Status", "Recalling Firm", "Product", "Reason for Recall"],
            rows,
        )
    )
    return "\n".join(lines)


def format_label(payload: Dict[str, Any]) -> str:
    has_bw = bool(payload.get("hasBoxedWarning"))
    bw_badge = "YES [BLACK BOX WARNING]" if has_bw else "NO"
    lines = [
        (
            f"=== US FDA SPL Drug Label: {payload.get('brandName', '-')} "
            f"({payload.get('genericName', '-')}) | {payload.get('applicationNumber', '-')} ==="
        ),
        (
            f"Manufacturer: {payload.get('manufacturer', '-')} | "
            f"Effective: {payload.get('effectiveTime', '-')} | "
            f"Route: {truncate(payload.get('route'), 24)} | "
            f"Boxed Warning: {bw_badge}"
        ),
        f"Pharm Class : {truncate(payload.get('pharmClass'), 90)}",
    ]
    if has_bw and payload.get("boxedWarning"):
        lines.append(f"Boxed Warn  : {truncate(payload.get('boxedWarning'), 260)}")
    if payload.get("indicationsAndUsage"):
        lines.append(f"Indications : {truncate(payload.get('indicationsAndUsage'), 260)}")
    if payload.get("contraindications"):
        lines.append(f"Contra-ind  : {truncate(payload.get('contraindications'), 220)}")
    if payload.get("dosageSummary"):
        lines.append(f"Dosage      : {truncate(payload.get('dosageSummary'), 220)}")
    if payload.get("dailyMedUrl"):
        lines.append(f"DailyMed    : {payload.get('dailyMedUrl')}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fda_tracker.py",
        description=(
            "Zero-dependency CLI for US ClinicalTrials.gov v2 biotech catalysts & "
            "openFDA drug approvals, FAERS adverse events, Class I/II/III recalls & SPL boxed warnings."
        ),
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Force free zero-signup preview mode even if WEBIN_API_KEY or RAPIDAPI_KEY is set.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print raw structured JSON response instead of formatted tables.",
    )
    parser.add_argument(
        "--base-url",
        default=DIRECT_BASE_URL,
        help=f"Override API base URL (default: {DIRECT_BASE_URL}).",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    p_cat = sub.add_parser("catalysts", help="Upcoming Phase 2/3 industry biotech readout catalyst calendar")
    p_cat.add_argument("--months", type=int, default=6, help="Months ahead (1-36, default: 6)")
    p_cat.add_argument("--phase", default="PHASE3", help="Phase filter: PHASE3, PHASE2, or PHASE2,PHASE3")
    p_cat.add_argument("--sponsor", default=None, help="Optional biopharma sponsor filter (e.g. Amgen, Eli Lilly)")
    p_cat.add_argument("--condition", default=None, help="Optional disease/condition filter (e.g. oncology, obesity)")
    p_cat.add_argument("--limit", type=int, default=15, help="Max catalysts to return (default: 15; preview caps at 3)")

    p_tr = sub.add_parser("trials", help="Search ClinicalTrials.gov v2 studies with completion countdowns")
    p_tr.add_argument("--condition", default="obesity", help="Disease/condition (default: obesity)")
    p_tr.add_argument("--sponsor", default=None, help="Lead sponsor organization (e.g. 'Eli Lilly')")
    p_tr.add_argument("--phase", default="PHASE3", help="Trial phase (default: PHASE3)")
    p_tr.add_argument("--status", default="RECRUITING", help="Recruitment status (default: RECRUITING)")
    p_tr.add_argument("--intervention", default=None, help="Drug or biologic intervention name")
    p_tr.add_argument("--limit", type=int, default=15, help="Max trials to return (default: 15)")

    p_app = sub.add_parser("approvals", help="Query Drugs@FDA NDA/BLA/ANDA approvals & submissions")
    p_app.add_argument("drug", nargs="?", default="ozempic", help="Brand, generic, or active ingredient (default: ozempic)")
    p_app.add_argument("--sponsor", default=None, help="Optional applicant/manufacturer name")
    p_app.add_argument("--limit", type=int, default=10, help="Max approval applications (default: 10)")

    p_adv = sub.add_parser("adverse", help="Query FAERS pharmacovigilance adverse event safety signals")
    p_adv.add_argument("drug", nargs="?", default="semaglutide", help="Drug name (default: semaglutide)")
    p_adv.add_argument("--serious-only", action="store_true", help="Restrict reactions/outcomes to serious reports only")
    p_adv.add_argument("--limit", type=int, default=15, help="Max top MedDRA reactions (default: 15)")

    p_rec = sub.add_parser("recalls", help="Monitor newest-first FDA Class I/II/III drug recalls")
    p_rec.add_argument("--classification", default="Class I", help="Class I, Class II, or Class III (default: Class I)")
    p_rec.add_argument("--status", default="Ongoing", help="Ongoing, Completed, Terminated, or Pending (default: Ongoing)")
    p_rec.add_argument("--query", default=None, help="Optional keyword matching drug, reason, or firm")
    p_rec.add_argument("--limit", type=int, default=15, help="Max recalls to return (default: 15)")

    p_lbl = sub.add_parser("label", help="Fetch FDA SPL prescribing label, indications & boxed warning check")
    p_lbl.add_argument("drug", nargs="?", default="Ozempic", help="Brand or generic drug name (default: Ozempic)")

    return parser


def dispatch_command(args: argparse.Namespace, client: FdaClinicalClient) -> Tuple[str, Dict[str, Any], Dict[str, Any]]:
    if args.command == "catalysts":
        payload, raw = client.get(
            "catalyst-calendar",
            {
                "monthsAhead": args.months,
                "phase": args.phase,
                "sponsor": args.sponsor,
                "condition": args.condition,
                "limit": args.limit,
            },
        )
        return format_catalysts(payload), payload, raw

    if args.command == "trials":
        payload, raw = client.get(
            "clinical-trials",
            {
                "condition": args.condition,
                "sponsor": args.sponsor,
                "phase": args.phase,
                "status": args.status,
                "intervention": args.intervention,
                "limit": args.limit,
            },
        )
        return format_trials(payload), payload, raw

    if args.command == "approvals":
        payload, raw = client.get(
            "drug-approvals",
            {"drug": args.drug, "sponsor": args.sponsor, "limit": args.limit},
        )
        return format_approvals(payload), payload, raw

    if args.command == "adverse":
        payload, raw = client.get(
            "adverse-events",
            {
                "drug": args.drug,
                "seriousOnly": True if args.serious_only else None,
                "limit": args.limit,
            },
        )
        return format_adverse(payload), payload, raw

    if args.command == "recalls":
        payload, raw = client.get(
            "drug-recalls",
            {
                "classification": args.classification,
                "status": args.status,
                "query": args.query,
                "limit": args.limit,
            },
        )
        return format_recalls(payload), payload, raw

    if args.command == "label":
        payload, raw = client.get("drug-label", {"drug": args.drug})
        return format_label(payload), payload, raw

    raise ValueError(f"Unsupported command: {args.command}")


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)
    client = FdaClinicalClient(base_url=args.base_url, force_preview=args.preview)

    try:
        rendered, payload, raw = dispatch_command(args, client)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(raw, indent=2, ensure_ascii=False))
        return 0

    print(rendered)
    print_upgrade_footer(client, payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
