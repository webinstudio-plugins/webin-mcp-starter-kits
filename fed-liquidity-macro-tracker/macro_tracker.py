#!/usr/bin/env python3
"""US Fed Liquidity (TGA/ON RRP/SOFR), Treasury Debt, ECB FX & Global Macro CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode calling /v1/preview/macro/*,
or unlocks full uncapped 180-day liquidity/debt series, 15-currency ECB FX analytics,
and 10-country World Bank comparisons (/v1/macro/*) automatically when WEBIN_API_KEY
(Polar $19/mo All-Access across all 82 Webin Studio APIs / 7 gateways) or RAPIDAPI_KEY
is set.

Powered by Webin Studio US Fed Liquidity, Treasury Debt, ECB FX & Global Macro API:
  https://webinstudio-macro-liquidity-api.thenthenthen.workers.dev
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

DIRECT_BASE_URL = "https://webinstudio-macro-liquidity-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "us-fed-liquidity-treasury-fx-global-macro-api.p.rapidapi.com"
RAPIDAPI_STOREFRONT_URL = (
    "https://rapidapi.com/webinstudio-plugins-webinstudio-plugins-default"
    "/api/us-fed-liquidity-treasury-fx-global-macro-api"
)
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_URL = "https://mcpize.com/mcp/us-fed-liquidity-treasury-macro-mcp"
PLAYGROUND_URL = "https://webinstudio-plugins.github.io/webin-studio-products/macro-liquidity.html"
PRODUCTS_PORTAL_URL = "https://webinstudio-plugins.github.io/webin-studio-products/"
REGISTRY_SERVER_ID = "io.github.webinstudio-plugins/macro-liquidity-mcp@1.0.0"
USER_AGENT = (
    "webinstudio-fed-liquidity-macro-tracker/1.0.0 "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)

ALERT_DRAINING = "DRAINING"
ALERT_ELEVATED = "ELEVATED"
ALERT_STRESSED = "STRESSED"
ALERT_TIGHTENING = "TIGHTENING_HEADWIND"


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


def fmt_billions(val: Any, digits: int = 2, signed: bool = False) -> str:
    if val is None or val == "":
        return "-"
    try:
        n = float(val)
    except (TypeError, ValueError):
        return str(val)
    if signed:
        sign = "+" if n >= 0 else "-"
        return f"{sign}${abs(n):,.{digits}f}B"
    return f"${n:,.{digits}f}B"


def fmt_trillions(val: Any, digits: int = 2, signed: bool = False) -> str:
    if val is None or val == "":
        return "-"
    try:
        n = float(val)
    except (TypeError, ValueError):
        return str(val)
    if signed:
        sign = "+" if n >= 0 else "-"
        return f"{sign}${abs(n):,.{digits}f}T"
    return f"${n:,.{digits}f}T"


def fmt_pct(val: Any, digits: int = 2, signed: bool = False) -> str:
    if val is None or val == "":
        return "-"
    try:
        n = float(val)
    except (TypeError, ValueError):
        return str(val)
    if signed:
        sign = "+" if n >= 0 else "-"
        return f"{sign}{abs(n):.{digits}f}%"
    return f"{n:.{digits}f}%"


def fmt_bps(val: Any, digits: int = 1, signed: bool = True) -> str:
    if val is None or val == "":
        return "-"
    try:
        n = float(val)
    except (TypeError, ValueError):
        return str(val)
    if signed:
        sign = "+" if n > 0 else ("-" if n < 0 else "")
        body = f"{abs(n):.{digits}f}" if abs(n) % 1 != 0 else f"{int(abs(n))}"
        return f"{sign}{body} bps"
    body = f"{n:.{digits}f}" if abs(n) % 1 != 0 else f"{int(n)}"
    return f"{body} bps"


def fmt_fx_rate(val: Any) -> str:
    if val is None or val == "":
        return "-"
    try:
        n = float(val)
    except (TypeError, ValueError):
        return str(val)
    if abs(n) >= 100:
        return f"{n:,.2f}"
    if abs(n) >= 10:
        return f"{n:,.3f}"
    return f"{n:,.4f}"


def fmt_indicator(ind: Any, unit: str = "%", digits: int = 2) -> str:
    if not isinstance(ind, dict) or ind.get("value") is None:
        return "-"
    val = ind.get("value")
    yr = ind.get("year")
    if unit == "$B":
        formatted = fmt_billions(val, digits=digits)
    elif unit == "%":
        formatted = fmt_pct(val, digits=digits)
    else:
        formatted = fmt_float(val, digits=digits)
    return f"{formatted} ({yr})" if yr else formatted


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


class MacroLiquidityClient:
    """Zero-dependency HTTP client for Webin Studio US Fed Liquidity, Treasury, ECB FX & Macro API."""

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
            path = f"/v1/preview/macro/{ep}"
            url = f"{self.base_url}{path}"
        elif mode == "webin_api_key":
            path = f"/v1/macro/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/macro/{ep}"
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
    """Return high-signal macro regime alerts on DRAINING liquidity or ELEVATED/STRESSED SOFR-EFFR spreads."""
    triggers: List[str] = []

    def _add(tag: str) -> None:
        if tag not in triggers:
            triggers.append(tag)

    liq_regime = str(
        payload.get("liquidityRegime")
        or (payload.get("liquidity") or {}).get("liquidityRegime")
        or ""
    ).upper()
    if liq_regime == ALERT_DRAINING:
        _add(ALERT_DRAINING)

    funding_stress = str(
        payload.get("fundingStressLevel")
        or (payload.get("policyRates") or {}).get("fundingStressLevel")
        or ""
    ).upper()
    if funding_stress in (ALERT_ELEVATED, ALERT_STRESSED):
        _add(funding_stress)

    macro_regime = str(payload.get("macroRegime") or "").upper()
    if command == "dashboard" and macro_regime == ALERT_TIGHTENING:
        _add(ALERT_TIGHTENING)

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
    as_of = payload.get("asOfDate") or "-"
    tags = "+".join(triggers)
    header = f"[Webin Fed Macro Alert: {tags}] cmd={command} asOf={as_of}"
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


def print_upgrade_footer(client: MacroLiquidityClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (capped window / 3 FX pairs / 2 countries). "
            "Unlock 180-day liquidity/debt series, 15-currency ECB FX & 10-country World Bank comparisons:"
        )
        print(f"  - Polar $19/mo All-Access Pro Key (82 APIs across 7 gateways, WEBIN_API_KEY): {POLAR_PRO_URL}")
        print(f"  - RapidAPI #11 (US Fed Liquidity, Treasury, FX & Macro API, RAPIDAPI_KEY):    {RAPIDAPI_STOREFRONT_URL}")
        print(f"  - Live Browser Playground (Zero Signup):                                      {PLAYGROUND_URL}")
        print(f"  - MCPize #7 Managed MCP (Claude/Cursor/VS Code):                              {MCPIZE_URL}")
        print(f"  - Official MCP Registry #8:                                                   {REGISTRY_SERVER_ID}")


def format_liquidity(payload: Dict[str, Any]) -> str:
    latest = payload.get("latest") or {}
    comp = payload.get("componentChanges") or {}
    soma = payload.get("somaBreakdown") or {}
    lines = [
        f"=== US Fed Dollar Net Liquidity Pulse (As Of {payload.get('asOfDate', '-')}) ===",
        (
            f"Net Liquidity : {fmt_billions(latest.get('netLiquidityBillions'), 2)} "
            f"({fmt_trillions(latest.get('netLiquidityTrillions'), 4)}) | "
            f"Regime: {payload.get('liquidityRegime') or '-'}"
        ),
        (
            f"Components    : SOMA {fmt_billions(latest.get('somaTotalBillions'), 2)} "
            f"- TGA {fmt_billions(latest.get('tgaClosingBillions'), 2)} "
            f"- ON RRP {fmt_billions(latest.get('onRrpBillions'), 3)} "
            f"(Award {fmt_pct(latest.get('onRrpAwardRatePct'), 2)}, {fmt_int(latest.get('onRrpCounterparties'))} counterparties)"
        ),
        (
            f"Deltas        : Window {fmt_billions(payload.get('deltaBillions'), 2, signed=True)} "
            f"({fmt_pct(payload.get('deltaPct'), 2, signed=True)}) | "
            f"5-Session: {fmt_billions(payload.get('delta5dBillions'), 2, signed=True)}"
        ),
        (
            f"Drivers       : SOMA {fmt_billions(comp.get('somaDeltaBillions'), 2, signed=True)} | "
            f"TGA Liq Impact {fmt_billions(comp.get('tgaLiquidityImpactBillions'), 2, signed=True)} | "
            f"ON RRP Liq Impact {fmt_billions(comp.get('onRrpLiquidityImpactBillions'), 2, signed=True)}"
        ),
    ]
    if soma:
        lines.append(
            f"SOMA Mix      : Notes/Bonds {fmt_billions(soma.get('notesBondsBillions'), 1)} | "
            f"MBS {fmt_billions(soma.get('mbsBillions'), 1)} | "
            f"Bills {fmt_billions(soma.get('billsBillions'), 1)} | "
            f"TIPS {fmt_billions(soma.get('tipsBillions'), 1)}"
        )

    rows: List[List[str]] = []
    for row in payload.get("series") or []:
        if not isinstance(row, dict):
            continue
        rows.append([
            str(row.get("date") or "-"),
            fmt_billions(row.get("somaBillions"), 2),
            fmt_billions(row.get("tgaClosingBillions"), 2),
            fmt_billions(row.get("onRrpBillions"), 3),
            fmt_billions(row.get("netLiquidityBillions"), 2),
        ])
    lines.append(
        render_table(
            ["Date", "SOMA ($B)", "TGA ($B)", "ON RRP ($B)", "Net Liquidity ($B)"],
            rows,
        )
    )
    return "\n".join(lines)


def format_rates(payload: Dict[str, Any]) -> str:
    fomc = payload.get("fomcTargetRange") or {}
    spreads = payload.get("spreads") or {}
    sofr = payload.get("sofr") or {}
    effr = payload.get("effr") or {}
    obfr = payload.get("obfr") or {}
    tgcr = payload.get("tgcr") or {}
    bgcr = payload.get("bgcr") or {}

    target_str = (
        f"{fmt_pct(fomc.get('fromPct'), 2)} - {fmt_pct(fomc.get('toPct'), 2)} "
        f"(Mid {fmt_pct(fomc.get('midpointPct'), 3)})"
        if fomc.get("fromPct") is not None
        else "-"
    )
    spread_bps = payload.get("sofrMinusEffrBps")
    if spread_bps is None:
        spread_bps = spreads.get("sofrMinusEffrBps")

    lines = [
        f"=== NY Fed Policy & Overnight Repo Reference Rates (As Of {payload.get('asOfDate', '-')}) ===",
        (
            f"FOMC Target   : {target_str} | "
            f"SOFR-EFFR Spread: {fmt_bps(spread_bps)} | "
            f"Funding Stress: {payload.get('fundingStressLevel') or '-'}"
        ),
        (
            f"Spreads (bps) : Avg SOFR-EFFR {fmt_bps(spreads.get('avgPeriodSofrMinusEffrBps'))} | "
            f"SOFR-UpperTarget {fmt_bps(spreads.get('sofrToUpperTargetBps'))} | "
            f"SOFR-OBFR {fmt_bps(spreads.get('sofrMinusObfrBps'))} | "
            f"SOFR-TGCR {fmt_bps(spreads.get('sofrMinusTgcrBps'))}"
        ),
    ]

    rate_rows: List[List[str]] = []
    for label, rec in [
        ("SOFR", sofr),
        ("EFFR", effr),
        ("OBFR", obfr),
        ("TGCR", tgcr),
        ("BGCR", bgcr),
    ]:
        if not isinstance(rec, dict) or rec.get("ratePct") is None:
            continue
        p1 = rec.get("percentile1")
        p99 = rec.get("percentile99")
        band = f"{fmt_pct(p1, 2)} - {fmt_pct(p99, 2)}" if p1 is not None and p99 is not None else "-"
        rate_rows.append([
            label,
            fmt_pct(rec.get("ratePct"), 2),
            fmt_billions(rec.get("volumeBillions"), 0),
            band,
            fmt_bps(rec.get("dispersionBps"), signed=False),
            str(rec.get("effectiveDate") or "-"),
        ])
    lines.append(
        render_table(
            ["Benchmark", "Rate", "Daily Vol", "1st-99th Pctile", "Dispersion", "Effective Date"],
            rate_rows,
        )
    )

    hist_rows: List[List[str]] = []
    for h in payload.get("history") or []:
        if not isinstance(h, dict):
            continue
        hist_rows.append([
            str(h.get("effectiveDate") or "-"),
            fmt_pct(h.get("sofrPct"), 2),
            fmt_billions(h.get("sofrVolumeBillions"), 0),
            fmt_pct(h.get("effrPct"), 2),
            fmt_pct(h.get("obfrPct"), 2),
            fmt_bps(h.get("sofrMinusEffrBps")),
        ])
    if hist_rows:
        lines.append("Recent Sessions:")
        lines.append(
            render_table(
                ["Date", "SOFR", "SOFR Vol", "EFFR", "OBFR", "SOFR-EFFR"],
                hist_rows,
            )
        )
    return "\n".join(lines)


def format_debt(payload: Dict[str, Any]) -> str:
    debt = payload.get("debt") or {}
    rates = payload.get("averageInterestRates") or {}
    lines = [
        f"=== US Sovereign Debt to the Penny & Treasury Rates (As Of {payload.get('asOfDate', '-')}) ===",
        (
            f"Total Public Debt : {fmt_trillions(debt.get('totalPublicDebtTrillions'), 4)} "
            f"({fmt_billions(debt.get('totalPublicDebtBillions'), 2)}) | "
            f"Public Share: {fmt_pct(debt.get('publicSharePct'), 2)}"
        ),
        (
            f"Composition       : Held by Public {fmt_trillions(debt.get('debtHeldByPublicTrillions'), 4)} | "
            f"Intragovernmental {fmt_trillions(debt.get('intragovernmentalTrillions'), 4)}"
        ),
        (
            f"Fiscal Velocity   : Period Change {fmt_billions(debt.get('periodChangeBillions'), 2, signed=True)} "
            f"({fmt_pct(debt.get('periodChangePct'), 3, signed=True)}) | "
            f"Daily Run-Rate {fmt_billions(debt.get('dailyRunRateBillions'), 2, signed=True)} | "
            f"Est. Annual Interest {fmt_billions(debt.get('estimatedAnnualizedInterestBillions'), 2)}"
        ),
        (
            f"Avg Treasury Rate : Total Interest-Bearing {fmt_pct(rates.get('totalInterestBearingPct'), 3)} "
            f"(As Of {rates.get('asOfDate') or '-'}) | "
            f"Bills {fmt_pct(rates.get('treasuryBillsPct'), 3)} | "
            f"Notes {fmt_pct(rates.get('treasuryNotesPct'), 3)} | "
            f"Bonds {fmt_pct(rates.get('treasuryBondsPct'), 3)} | "
            f"TIPS {fmt_pct(rates.get('tipsPct'), 3)} | "
            f"Bills-Notes {fmt_bps(rates.get('billsMinusNotesBps'))}"
        ),
    ]

    sec_rows: List[List[str]] = []
    for sec in rates.get("bySecurity") or []:
        if not isinstance(sec, dict):
            continue
        sec_rows.append([
            truncate(sec.get("securityDesc"), 44),
            str(sec.get("securityType") or "-"),
            fmt_pct(sec.get("avgInterestRatePct"), 3),
            fmt_pct(sec.get("priorMonthPct"), 3),
            fmt_bps(sec.get("momChangeBps")),
        ])
    lines.append(
        render_table(
            ["US Treasury Security Class", "Type", "Avg Rate", "Prior Month", "MoM Change"],
            sec_rows,
        )
    )
    return "\n".join(lines)


def format_fx(payload: Dict[str, Any]) -> str:
    base = payload.get("base") or "USD"
    syms = payload.get("symbols") or []
    lines = [
        f"=== Official European Central Bank (ECB) FX Cross-Rates (Base: {base} | As Of {payload.get('asOfDate', '-')}) ===",
        (
            f"Symbols: {', '.join(str(s) for s in syms) if syms else '-'} | "
            f"Window: {fmt_int(payload.get('observationsAvailable'))} ECB trading sessions"
        ),
    ]
    rows: List[List[str]] = []
    for item in payload.get("summaryTable") or []:
        if not isinstance(item, dict):
            continue
        rows.append([
            str(item.get("pair") or f"{base}/{item.get('symbol', '-')}"),
            fmt_fx_rate(item.get("currentRate")),
            fmt_pct(item.get("periodChangePct"), 3, signed=True),
            fmt_fx_rate(item.get("periodLow")),
            fmt_fx_rate(item.get("periodHigh")),
            fmt_pct(item.get("annualizedVolatilityPct"), 2),
        ])
    lines.append(
        render_table(
            ["Pair", "Spot Rate", "Period Chg", "Period Low", "Period High", "Ann. Realized Vol"],
            rows,
        )
    )
    return "\n".join(lines)


def format_country(payload: Dict[str, Any]) -> str:
    requested = payload.get("countriesRequested") or []
    lines = [
        f"=== World Bank v2 Sovereign Macroeconomic Comparator ({', '.join(str(c) for c in requested) or '-'}) ===",
        f"Countries Returned: {fmt_int(payload.get('countriesCount'))} | Source: World Development Indicators (WDI)",
    ]
    rows: List[List[str]] = []
    for p in payload.get("profiles") or []:
        if not isinstance(p, dict):
            continue
        rows.append([
            f"{p.get('iso3') or '-'} ({truncate(p.get('countryName'), 18)})",
            fmt_indicator(p.get("gdpBillionsUsd"), unit="$B", digits=1),
            fmt_indicator(p.get("gdpGrowthPct"), unit="%", digits=2),
            fmt_indicator(p.get("cpiInflationPct"), unit="%", digits=2),
            fmt_indicator(p.get("unemploymentPct"), unit="%", digits=2),
            fmt_indicator(p.get("centralGovDebtPctGdp"), unit="%", digits=1),
            fmt_indicator(p.get("currentAccountPctGdp"), unit="%", digits=2),
        ])
    lines.append(
        render_table(
            ["Country", "Nominal GDP", "Real Growth", "CPI Inflation", "Unemployment", "Gov Debt %GDP", "Curr Acct %GDP"],
            rows,
        )
    )
    return "\n".join(lines)


def format_dashboard(payload: Dict[str, Any]) -> str:
    liq = payload.get("liquidity") or {}
    pr = payload.get("policyRates") or {}
    td = payload.get("treasuryDebt") or {}
    fx = payload.get("fxRates") or {}
    cm = payload.get("countryMacro") or {}
    signals = payload.get("regimeSignals") or []

    lines = [
        (
            f"=== Institutional Macro Regime Dashboard (As Of {payload.get('asOfDate', '-')} | "
            f"Base {payload.get('baseCurrency', 'USD')} | Focus {payload.get('focusCountry', 'USA')}) ==="
        ),
        (
            f"Macro Regime  : {payload.get('macroRegime') or '-'} | "
            f"Risk Bias: {payload.get('riskBias') or '-'} | "
            f"Score: {payload.get('regimeScore', '-')}"
        ),
        (
            f"Fed Liquidity : Net {fmt_billions(liq.get('netLiquidityBillions'), 2)} "
            f"(SOMA {fmt_billions(liq.get('somaTotalBillions'), 1)} - TGA {fmt_billions(liq.get('tgaClosingBillions'), 1)} "
            f"- RRP {fmt_billions(liq.get('onRrpBillions'), 3)}) | "
            f"30d {fmt_billions(liq.get('delta30dBillions'), 2, signed=True)} | "
            f"5d {fmt_billions(liq.get('delta5dBillions'), 2, signed=True)} | "
            f"Regime: {liq.get('liquidityRegime') or '-'}"
        ),
        (
            f"Policy Rates  : FOMC {pr.get('fomcTargetRangePct') or '-'}% | "
            f"SOFR {fmt_pct(pr.get('sofrPct'), 2)} (Vol {fmt_billions(pr.get('sofrVolumeBillions'), 0)}) | "
            f"EFFR {fmt_pct(pr.get('effrPct'), 2)} | "
            f"Spread {fmt_bps(pr.get('sofrMinusEffrBps'))} | "
            f"Stress: {pr.get('fundingStressLevel') or '-'}"
        ),
        (
            f"US Sovereign  : Total Debt {fmt_trillions(td.get('totalPublicDebtTrillions'), 4)} "
            f"(30d {fmt_billions(td.get('period30dChangeBillions'), 2, signed=True)}) | "
            f"T-Bills {fmt_pct(td.get('treasuryBillsAvgRatePct'), 3)} | "
            f"Notes {fmt_pct(td.get('treasuryNotesAvgRatePct'), 3)} | "
            f"Est. Interest {fmt_billions(td.get('estimatedAnnualizedInterestBillions'), 1)}/yr"
        ),
    ]

    if signals:
        lines.append("Regime Signals:")
        for s in signals:
            lines.append(f"  - {s}")

    fx_rows: List[List[str]] = []
    for pair, stats in (fx.get("pairs") or {}).items():
        if not isinstance(stats, dict):
            continue
        fx_rows.append([
            str(pair),
            fmt_fx_rate(stats.get("rate")),
            fmt_pct(stats.get("change14dPct"), 3, signed=True),
            fmt_pct(stats.get("annualizedVolPct"), 2),
        ])
    if fx_rows:
        lines.append(f"ECB FX Cross-Rates (As Of {fx.get('asOfDate') or '-'}):")
        lines.append(
            render_table(["Pair", "Spot Rate", "14d Change", "Ann. Vol"], fx_rows)
        )

    if isinstance(cm, dict) and cm.get("iso3"):
        lines.append(
            f"Focus Country : {cm.get('iso3')} ({cm.get('countryName') or '-'}) | "
            f"GDP {fmt_indicator(cm.get('gdpBillionsUsd'), unit='$B', digits=1)} | "
            f"Growth {fmt_indicator(cm.get('gdpGrowthPct'))} | "
            f"CPI {fmt_indicator(cm.get('cpiInflationPct'))} | "
            f"Unemp {fmt_indicator(cm.get('unemploymentPct'))} | "
            f"Debt {fmt_indicator(cm.get('centralGovDebtPctGdp'), digits=1)}"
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
        help=f"Override direct edge worker URL (default: {DIRECT_BASE_URL}).",
    )
    parser.add_argument(
        "--webhook",
        default=default_webhook,
        help="Slack or Discord webhook URL to alert on DRAINING liquidity or ELEVATED/STRESSED funding spreads.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="macro_tracker.py",
        description=(
            "US Fed Liquidity (TGA/ON RRP/SOFR), Treasury Debt, ECB FX & Global Macro CLI "
            "(Python stdlib-only, zero signup preview mode)."
        ),
    )
    _add_shared_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=True)

    p_liq = sub.add_parser("liquidity", help="US Dollar Net Liquidity (SOMA - TGA - ON RRP) & regime")
    p_liq.add_argument("--days", type=int, default=30, help="Daily observations (2-180, default 30)")
    _add_shared_flags(p_liq, is_subparser=True)

    p_rates = sub.add_parser("rates", help="NY Fed SOFR/EFFR/OBFR/TGCR/BGCR policy rates & funding stress")
    p_rates.add_argument("--days", type=int, default=10, help="Daily observations (1-90, default 10)")
    _add_shared_flags(p_rates, is_subparser=True)

    p_debt = sub.add_parser("debt", help="US Treasury Debt to the Penny ($40.8T) & Average Interest Rates")
    p_debt.add_argument("--days", type=int, default=30, help="Daily observations (2-180, default 30)")
    _add_shared_flags(p_debt, is_subparser=True)

    p_fx = sub.add_parser("fx", help="Official ECB FX cross-rates & annualized volatility")
    p_fx.add_argument("--base", default="USD", help="Base currency (default: USD; e.g. USD, EUR, KRW, JPY, GBP)")
    p_fx.add_argument(
        "--symbols",
        default="EUR,KRW,JPY,GBP,CNY",
        help="Comma-separated target currencies (default: EUR,KRW,JPY,GBP,CNY)",
    )
    p_fx.add_argument("--days", type=int, default=14, help="ECB trading sessions (2-120, default 14)")
    _add_shared_flags(p_fx, is_subparser=True)

    p_country = sub.add_parser("country", help="World Bank v2 sovereign macroeconomic comparator")
    p_country.add_argument(
        "countries_pos",
        nargs="?",
        default=None,
        help="Optional positional comma-separated ISO3 codes (e.g. USA,KOR,JPN,DEU)",
    )
    p_country.add_argument(
        "--countries",
        default="USA,KOR,JPN,DEU",
        help="Comma-separated ISO3 country codes (default: USA,KOR,JPN,DEU)",
    )
    _add_shared_flags(p_country, is_subparser=True)

    p_dash = sub.add_parser("dashboard", help="Single-call institutional macro regime snapshot")
    p_dash.add_argument("--base", default="USD", help="Base currency for FX panel (default: USD)")
    p_dash.add_argument("--country", default="USA", help="ISO3 focus country (default: USA)")
    _add_shared_flags(p_dash, is_subparser=True)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)

    client = MacroLiquidityClient(
        base_url=args.base_url,
        force_preview=bool(args.preview),
    )

    if args.command == "liquidity":
        endpoint = "fed-liquidity"
        params: Dict[str, Any] = {"days": args.days}
        formatter = format_liquidity
    elif args.command == "rates":
        endpoint = "policy-rates"
        params = {"days": args.days}
        formatter = format_rates
    elif args.command == "debt":
        endpoint = "treasury-debt"
        params = {"days": args.days}
        formatter = format_debt
    elif args.command == "fx":
        endpoint = "fx-rates"
        params = {"base": args.base.upper(), "symbols": args.symbols.upper(), "days": args.days}
        formatter = format_fx
    elif args.command == "country":
        endpoint = "country-macro"
        countries_val = (args.countries_pos or args.countries).upper()
        params = {"countries": countries_val}
        formatter = format_country
    elif args.command == "dashboard":
        endpoint = "macro-dashboard"
        params = {"base": args.base.upper(), "country": args.country.upper()}
        formatter = format_dashboard
    else:
        parser.error(f"Unknown command: {args.command}")
        return 2

    try:
        payload, raw = client.get(endpoint, params)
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
            ok, detail = send_webhook_alert(args.webhook, args.command, triggers, rendered, payload)
            status = "sent" if ok else "failed"
            print(
                f"[Webhook] Alert ({', '.join(triggers)}) {status}: {detail}",
                file=sys.stderr,
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
