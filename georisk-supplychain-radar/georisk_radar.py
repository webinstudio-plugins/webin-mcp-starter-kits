#!/usr/bin/env python3
"""Global Supply-Chain Weather, Natural Hazards (USGS Earthquakes & NASA EONET),
Marine Sea-State, Air Quality & NOAA Space Weather Risk CLI.

Zero external dependencies (Python 3.9+ stdlib only).
Works out-of-the-box in zero-signup --preview mode calling /v1/preview/geo/*,
or unlocks full uncapped 7-day operational weather forecasts, 48h CAMS air
quality & WHO advisories, WMO Douglas Sea Scale marine forecasts, up to 100
USGS real-time earthquakes with tsunami/PAGER flags, full NOAA SWPC planetary
Kp & official alerts, and 6-source Supply-Chain Geo-Risk synthesis (/v1/geo/*)
automatically when WEBIN_API_KEY (free instant 25-call WEBIN_TRIAL_... key via
--trial-key or Polar $19/mo All-Access across all 112 Webin Studio APIs / 12
gateways) or RAPIDAPI_KEY is set.

Powered by Webin Studio Global Supply-Chain Weather & GeoRisk API:
  https://webinstudio-georisk-weather-api.thenthenthen.workers.dev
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

DIRECT_BASE_URL = "https://webinstudio-georisk-weather-api.thenthenthen.workers.dev"
DEFAULT_RAPIDAPI_HOST = "global-supply-chain-weather-natural-hazards-marine-space-risk.p.rapidapi.com"
RAPIDAPI_HUB_URL = "https://rapidapi.com/organization/webinstudio-plugins"
POLAR_PRO_URL = "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K"
MCPIZE_URL = "https://mcpize.com/marketplace"
PLAYGROUND_URL = "https://webinstudio-plugins.github.io/webin-studio-products/georisk-radar.html"
PRODUCTS_PORTAL_URL = "https://webinstudio-plugins.github.io/webin-studio-products/"
REGISTRY_SERVER_ID = "io.github.webinstudio-plugins/georisk-weather-mcp@1.0.0"
USER_AGENT = (
    "webinstudio-georisk-supplychain-radar/1.0.0 "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)

ALERT_SEVERE_WEATHER = "SEVERE_WEATHER_DISRUPTION"
ALERT_UNHEALTHY_AQI = "UNHEALTHY_AIR_QUALITY"
ALERT_HIGH_SEA_DELAY = "HIGH_SEA_DELAY_RISK"
ALERT_MAJOR_SEISMIC = "MAJOR_SEISMIC_OR_TSUNAMI"
ALERT_SPACE_STORM = "NOAA_GEOMAGNETIC_STORM"
ALERT_HIGH_DISRUPTION = "ELEVATED_SUPPLY_CHAIN_DISRUPTION"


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


def fmt_list(vals: Any, max_items: int = 6) -> str:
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


def fmt_location(loc: Any) -> str:
    if not isinstance(loc, dict):
        return "-"
    name = str(loc.get("name") or "").strip()
    cc = str(loc.get("countryCode") or "").strip()
    lat = loc.get("lat")
    lon = loc.get("lon")
    coords = (
        f"({fmt_float(lat, 2)}, {fmt_float(lon, 2)})"
        if lat is not None and lon is not None
        else ""
    )
    if name:
        label = f"{name}, {cc}" if cc else name
        return f"{label} {coords}".strip()
    return coords or "-"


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


def build_location_params(
    city: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    default_city: Optional[str] = None,
) -> Dict[str, Any]:
    """Build city or numeric lat/lon query parameters cleanly."""
    if lat is not None or lon is not None:
        params: Dict[str, Any] = {}
        if lat is not None:
            params["lat"] = lat
        if lon is not None:
            params["lon"] = lon
        if city and city.strip():
            params["city"] = city.strip()
        return params
    cleaned = (city or "").strip()
    if cleaned:
        return {"city": cleaned}
    if default_city:
        return {"city": default_city}
    return {}


class GeoRiskClient:
    """Zero-dependency HTTP client for Webin Studio GeoRisk & Weather API."""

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
            path = f"/v1/preview/geo/{ep}"
            url = f"{self.base_url}{path}"
        elif mode in ("webin_api_key", "free_trial"):
            path = f"/v1/geo/{ep}"
            url = f"{self.base_url}{path}"
            headers["X-Webin-Api-Key"] = self.api_key
        else:
            path = f"/v1/geo/{ep}"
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
    """Return high-signal environmental & supply-chain geo-risk triggers for Slack/Discord alerts."""
    triggers: List[str] = []

    def _add(tag: str) -> None:
        if tag not in triggers:
            triggers.append(tag)

    # 1. Severe Operational Weather Disruption
    ops_risk = str(
        payload.get("operationsRisk")
        or (payload.get("weatherOps") or {}).get("operationsRisk")
        or ""
    ).upper()
    if ops_risk == "SEVERE_WEATHER_DISRUPTION":
        _add(ALERT_SEVERE_WEATHER)

    # 2. Unhealthy or Hazardous Air Quality
    who_cat = str(
        payload.get("whoHealthCategory")
        or (payload.get("airQuality") or {}).get("whoHealthCategory")
        or ""
    ).upper()
    health_lvl = payload.get("healthRiskLevel")
    if who_cat in ("UNHEALTHY", "HAZARDOUS") or (
        isinstance(health_lvl, (int, float)) and health_lvl >= 4
    ):
        _add(ALERT_UNHEALTHY_AQI)

    # 3. High Sea Port-Delay Risk
    port_risk = str(
        payload.get("portDelayRisk")
        or (payload.get("marineOps") or {}).get("portDelayRisk")
        or ""
    ).upper()
    if port_risk == "HIGH_SEA_DELAY_RISK":
        _add(ALERT_HIGH_SEA_DELAY)

    # 4. Major Seismic Activity or Tsunami Warning
    seismic_tier = str(
        payload.get("seismicAlertTier")
        or (payload.get("nearbyEarthquakes") or {}).get("seismicAlertTier")
        or ""
    ).upper()
    summary = payload.get("summary") if isinstance(payload.get("summary"), dict) else {}
    tsunami_count = summary.get("tsunamiWarningCount") or 0
    if seismic_tier == "HIGH_MAJOR_EVENT" or (
        isinstance(tsunami_count, (int, float)) and tsunami_count > 0
    ):
        _add(ALERT_MAJOR_SEISMIC)

    # 5. NOAA SWPC Geomagnetic Storm Warning (G1-G5)
    space_tier = str(
        payload.get("gnssSatelliteRiskTier")
        or (payload.get("spaceWeatherKp") or {}).get("gnssSatelliteRiskTier")
        or ""
    ).upper()
    if space_tier == "STORM_WARNING":
        _add(ALERT_SPACE_STORM)

    # 6. Unified Supply-Chain Disruption Risk Tier / Score
    disruption_tier = str(payload.get("disruptionTier") or "").upper()
    disruption_score = payload.get("disruptionScore")
    if disruption_tier in ("ELEVATED", "SEVERE") or (
        isinstance(disruption_score, (int, float)) and disruption_score >= 40
    ):
        _add(ALERT_HIGH_DISRUPTION)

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
    loc = payload.get("location")
    target = (
        fmt_location(loc)
        if isinstance(loc, dict)
        else payload.get("noaaGeomagneticScale")
        or payload.get("seismicAlertTier")
        or "global"
    )
    tags = "+".join(triggers)
    header = f"[Webin GeoRisk Supply-Chain Radar Alert: {tags}] cmd={command} target={target}"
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


def print_upgrade_footer(client: GeoRiskClient, payload: Dict[str, Any]) -> None:
    if client.auth_mode == "free_trial":
        remaining = client.last_response_headers.get("x-webin-trial-remaining")
        rem_text = f" ({remaining} trial calls remaining)" if remaining is not None else ""
        print(
            f"\n[Free Trial Mode{rem_text}] Using instant 25-call WEBIN_TRIAL_ key across all 12 gateways (112 APIs)."
        )
        print(
            f"  - Upgrade anytime to Polar $19/mo All-Access Pro Key (112 APIs, unlimited daily cap): {POLAR_PRO_URL}"
        )
        return

    if client.auth_mode == "preview" or payload.get("previewTruncated"):
        print(
            "\n[Preview Mode] Free zero-signup sample (trimmed 7d forecast/quakes/alerts). "
            "Unlock full 7-day weather & 3-day marine forecasts, 100-event USGS seismic feeds & full NOAA SWPC alerts:"
        )
        print("  - Instant Free 25-Call Trial Key (no card, 12 gateways / 112 APIs):    python georisk_radar.py --trial-key")
        print(f"  - Polar $19/mo All-Access Pro Key (112 APIs across 12 gateways):       {POLAR_PRO_URL}")
        print(f"  - Live Browser Playground #14 (Zero Signup + 1-Click Trial Key):       {PLAYGROUND_URL}")
        print(f"  - Official MCP Registry #13:                                           {REGISTRY_SERVER_ID}")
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
        "  python georisk_radar.py weather Busan",
        "  python georisk_radar.py risk Busan",
        "",
        f"Upgrade ($19/mo All-Access, 112 APIs): {POLAR_PRO_URL}",
    ]
    return "\n".join(lines)


def format_weather(payload: Dict[str, Any]) -> str:
    cur = payload.get("current") or {}
    suit = payload.get("suitability") or {}
    out48 = payload.get("outlook48h") or {}
    lines = [
        f"=== Operational Weather Risk & Logistics Suitability: {fmt_location(payload.get('location'))} ===",
        (
            f"Operations Risk: {payload.get('operationsRisk') or '-'} | "
            f"Condition: {cur.get('condition') or '-'} (WMO {cur.get('weatherCode') if cur.get('weatherCode') is not None else '-'}) | "
            f"Observed: {payload.get('observedAt') or '-'}"
        ),
        (
            f"Current Telemetry: Temp {fmt_float(cur.get('temperatureC'), 1, 'C')} "
            f"(Feels {fmt_float(cur.get('feelsLikeC'), 1, 'C')}) | "
            f"Wind {fmt_float(cur.get('windSpeedKmh'), 1)} / Gusts {fmt_float(cur.get('windGustsKmh'), 1, ' km/h')} | "
            f"Precip {fmt_float(cur.get('precipitationMm'), 2, ' mm')} | "
            f"Vis {fmt_float(cur.get('visibilityKm'), 1, ' km')}"
        ),
        (
            f"Suitability    : Drone={(suit.get('droneOps') or {}).get('status') or '-'} | "
            f"Aviation={(suit.get('aviationVisual') or {}).get('status') or '-'} | "
            f"Road={(suit.get('logisticsRoad') or {}).get('status') or '-'} | "
            f"Crane={(suit.get('craneOutdoorOps') or {}).get('status') or '-'}"
        ),
        (
            f"48h Outlook    : Peak Gusts {fmt_float(out48.get('peakWindGustKmh'), 1, ' km/h')} | "
            f"Total Precip {fmt_float(out48.get('totalPrecipitationMm'), 2, ' mm')}"
        ),
    ]
    factors = payload.get("riskFactors") or []
    if factors:
        lines.append(f"Risk Factors   : {fmt_list(factors, max_items=4)}")

    rows: List[List[str]] = []
    for d in payload.get("daily7d") or []:
        if not isinstance(d, dict):
            continue
        rows.append([
            str(d.get("date") or "-"),
            truncate(d.get("condition"), 28),
            f"{fmt_float(d.get('tempMinC'), 1)} / {fmt_float(d.get('tempMaxC'), 1)} C",
            f"{fmt_float(d.get('precipitationSumMm'), 1)} mm ({fmt_int(d.get('precipitationProbabilityMaxPct'))}%)",
            f"{fmt_float(d.get('windSpeedMaxKmh'), 1)} / {fmt_float(d.get('windGustsMaxKmh'), 1)} km/h",
        ])
    lines.append(render_table(["Date", "Condition", "Min/Max Temp", "Precip (Prob)", "Wind/Gust Max"], rows))
    return "\n".join(lines)


def format_aqi(payload: Dict[str, Any]) -> str:
    m = payload.get("metrics") or {}
    who = payload.get("whoGuidelineExceedance") or {}
    out48 = payload.get("outlook48h") or {}
    lines = [
        f"=== Global Air Quality, UV & WHO Workforce Advisory: {fmt_location(payload.get('location'))} ===",
        (
            f"WHO Category   : {payload.get('whoHealthCategory') or '-'} "
            f"(Risk Level {fmt_int(payload.get('healthRiskLevel'))}/5) | "
            f"UV Risk: {payload.get('uvRiskLevel') or '-'} (UV {fmt_float(m.get('uvIndex'), 1)})"
        ),
        (
            f"48h Peak AQI   : US AQI {fmt_int(out48.get('peakUsAqi'))} | "
            f"Peak PM2.5 {fmt_float(out48.get('peakPm25UgM3'), 1, ' ug/m3')} | "
            f"Observed: {payload.get('observedAt') or '-'}"
        ),
        f"Workforce Note : {truncate(payload.get('outdoorWorkforceAdvisory'), 160)}",
    ]
    rows = [
        ["US AQI", fmt_int(m.get("usAqi")), "EPA 0-500 scale"],
        ["European AQI", fmt_int(m.get("europeanAqi")), "CAMS EU scale"],
        ["PM2.5", fmt_float(m.get("pm25UgM3"), 2, " ug/m3"), f"WHO 24h >15 exceeded: {fmt_bool(who.get('pm25ExceedsWho24h15'))}"],
        ["PM10", fmt_float(m.get("pm10UgM3"), 2, " ug/m3"), f"WHO 24h >45 exceeded: {fmt_bool(who.get('pm10ExceedsWho24h45'))}"],
        ["Ozone (O3)", fmt_float(m.get("ozoneUgM3"), 2, " ug/m3"), "Ground-level ozone"],
        ["NO2", fmt_float(m.get("nitrogenDioxideUgM3"), 2, " ug/m3"), f"WHO 24h >25 exceeded: {fmt_bool(who.get('no2ExceedsWho24h25'))}"],
        ["SO2 / CO", f"{fmt_float(m.get('sulphurDioxideUgM3'), 1)} / {fmt_float(m.get('carbonMonoxideUgM3'), 1)} ug/m3", "Industrial / combustion tracers"],
    ]
    lines.append(render_table(["Metric", "Current Reading", "WHO Threshold / Context"], rows))
    return "\n".join(lines)


def format_marine(payload: Dict[str, Any]) -> str:
    cur = payload.get("current") or {}
    doug = payload.get("douglasSeaScale") or {}
    avail = bool(payload.get("marineDataAvailable"))
    doug_str = (
        f"Degree {doug.get('degree')} ({doug.get('description')}, {doug.get('rangeMeters')} m)"
        if avail and isinstance(doug, dict) and doug.get("degree") is not None
        else "N/A (Inland coordinate)"
    )
    lines = [
        f"=== Maritime Sea-State, WMO Douglas Scale & Port-Delay Risk: {fmt_location(payload.get('location'))} ===",
        (
            f"Port Delay Risk: {payload.get('portDelayRisk') or '-'} | "
            f"Marine Grid: {fmt_bool(avail, 'AVAILABLE', 'INLAND')} | "
            f"Douglas Scale: {doug_str}"
        ),
        (
            f"Wave Telemetry : Height {fmt_float(cur.get('waveHeightM'), 2, ' m')} | "
            f"Period {fmt_float(cur.get('wavePeriodS'), 2, ' s')} | "
            f"Swell {fmt_float(cur.get('swellWaveHeightM'), 2, ' m')} | "
            f"Current {fmt_float(cur.get('oceanCurrentVelocityKmh'), 2, ' km/h')} | "
            f"3d Peak {fmt_float(payload.get('peakWaveHeight3dM'), 2, ' m')}"
        ),
        f"Advisory       : {truncate(payload.get('maritimeAdvisory'), 180)}",
    ]
    rows: List[List[str]] = []
    for d in payload.get("outlook3d") or []:
        if not isinstance(d, dict):
            continue
        rows.append([
            str(d.get("date") or "-"),
            fmt_float(d.get("waveHeightMaxM"), 2, " m"),
            f"Douglas {d.get('douglasMax')}" if d.get("douglasMax") is not None else "-",
            fmt_float(d.get("swellWaveHeightMaxM"), 2, " m"),
            fmt_float(d.get("wavePeriodMaxS"), 2, " s"),
        ])
    lines.append(render_table(["Date", "Max Wave", "Douglas Max", "Max Swell", "Max Period"], rows))
    return "\n".join(lines)


def format_quakes(payload: Dict[str, Any]) -> str:
    q = payload.get("query") or {}
    s = payload.get("summary") or {}
    loc = q.get("targetLocation")
    scope = (
        f"{fmt_location(loc)} (radius {fmt_int(q.get('radiusKm'))} km)"
        if isinstance(loc, dict)
        else "Global USGS Feed"
    )
    lines = [
        f"=== USGS Real-Time Earthquakes & Seismic Alert Tier: {scope} ===",
        (
            f"Seismic Tier   : {payload.get('seismicAlertTier') or '-'} | "
            f"Matched: {fmt_int(payload.get('totalMatched'))} (showing {fmt_int(payload.get('returnedCount'))}) | "
            f"Filter: M>={fmt_float(q.get('minMagnitude'), 1)} ({fmt_int(q.get('days'))}d)"
        ),
        (
            f"Summary        : Max Mag M{fmt_float(s.get('maxMagnitude'), 2)} | "
            f"Tsunami Warnings: {fmt_int(s.get('tsunamiWarningCount'))} | "
            f"PAGER Orange/Red: {fmt_int(s.get('pagerOrangeRedCount'))} | "
            f"Closest: {fmt_float(s.get('closestEventKm'), 1, ' km')}"
        ),
    ]
    rows: List[List[str]] = []
    for ev in payload.get("events") or []:
        if not isinstance(ev, dict):
            continue
        rows.append([
            f"M{fmt_float(ev.get('magnitude'), 2)}",
            fmt_float(ev.get("depthKm"), 1, " km"),
            fmt_float(ev.get("distanceKm"), 1, " km"),
            "TSUNAMI" if ev.get("tsunamiWarning") else (str(ev.get("pagerAlert") or "-").upper()),
            truncate(ev.get("place"), 42),
            str(ev.get("timeIso") or "-")[:19],
        ])
    lines.append(render_table(["Mag", "Depth", "Distance", "Alert", "Location", "UTC Time"], rows))
    return "\n".join(lines)


def format_space(payload: Dict[str, Any]) -> str:
    impact = payload.get("operationalImpact") or {}
    lines = [
        "=== NOAA SWPC Planetary Kp Index, Geomagnetic Storm & GNSS Drift Risk ===",
        (
            f"Planetary Kp   : {fmt_float(payload.get('planetaryKp'), 2)} | "
            f"24h Peak Kp: {fmt_float(payload.get('peak24hKp'), 2)} | "
            f"NOAA Scale: {payload.get('noaaGeomagneticScale') or '-'} ({payload.get('geomagneticCondition') or '-'})"
        ),
        (
            f"GNSS/Sat Risk  : {payload.get('gnssSatelliteRiskTier') or '-'} | "
            f"Observed UTC: {payload.get('observedAtUtc') or '-'} | "
            f"Official SWPC Alerts: {fmt_int(payload.get('totalOfficialAlerts'))}"
        ),
        f"GNSS Precision : {truncate(impact.get('gnssGpsPrecision'), 120)}",
        f"LEO Drag / HF  : LEO={truncate(impact.get('leoSatelliteDrag'), 50)} | HF={truncate(impact.get('hfRadioAviation'), 50)}",
    ]
    rows: List[List[str]] = []
    for a in payload.get("latestAlerts") or []:
        if not isinstance(a, dict):
            continue
        rows.append([
            str(a.get("messageCode") or a.get("productId") or "-"),
            str(a.get("issuedAtUtc") or "-")[:19],
            truncate(a.get("headline"), 74),
        ])
    lines.append(render_table(["SWPC Code", "Issued UTC", "Official Alert Headline"], rows))
    return "\n".join(lines)


def format_risk(payload: Dict[str, Any]) -> str:
    w = payload.get("weatherOps") or {}
    aq = payload.get("airQuality") or {}
    m = payload.get("marineOps") or {}
    eq = payload.get("nearbyEarthquakes") or {}
    eo = payload.get("nearbyNaturalHazards") or {}
    sp = payload.get("spaceWeatherKp") or {}
    bd = payload.get("riskBreakdown") or {}

    lines = [
        f"=== Unified 6-Source Supply-Chain Geo-Risk Assessment: {fmt_location(payload.get('location'))} ===",
        (
            f"Disruption     : {fmt_int(payload.get('disruptionScore'))}/100 | "
            f"Tier: {payload.get('disruptionTier') or '-'} | "
            f"Radius: {fmt_int(payload.get('radiusKm'))} km | "
            f"Feeds Active: {len(payload.get('sourcesSucceeded') or [])}/6"
        ),
        f"Summary        : {truncate(payload.get('executiveSummary'), 220)}",
    ]
    drivers = payload.get("riskDrivers") or []
    if drivers:
        lines.append(f"Active Drivers : {fmt_list(drivers, max_items=4)}")

    doug = m.get("douglasSeaScale") if isinstance(m.get("douglasSeaScale"), dict) else {}
    rows = [
        [
            "Weather Ops",
            f"+{fmt_int(bd.get('weatherPoints'))} pts",
            str(w.get("operationsRisk") or "-"),
            f"{w.get('condition') or '-'}, {fmt_float(w.get('temperatureC'), 1, 'C')}, gusts {fmt_float(w.get('windGustsKmh'), 1, ' km/h')}",
        ],
        [
            "Air Quality",
            f"+{fmt_int(bd.get('airQualityPoints'))} pts",
            str(aq.get("whoHealthCategory") or "-"),
            f"US AQI {fmt_int(aq.get('usAqi'))}, PM2.5 {fmt_float(aq.get('pm25UgM3'), 1, ' ug/m3')}, UV {fmt_float(aq.get('uvIndex'), 1)}",
        ],
        [
            "Marine Sea-State",
            f"+{fmt_int(bd.get('marinePoints'))} pts",
            str(m.get("portDelayRisk") or "-"),
            f"Wave {fmt_float(m.get('waveHeightM'), 2, ' m')}, Douglas {doug.get('degree') if doug.get('degree') is not None else '-'}, 3d peak {fmt_float(m.get('peakWaveHeight3dM'), 2, ' m')}",
        ],
        [
            "USGS Earthquakes",
            f"+{fmt_int(bd.get('seismicPoints'))} pts",
            str(eq.get("seismicAlertTier") or "-"),
            f"{fmt_int(eq.get('countWithinRadius'))} within radius, max M{fmt_float(eq.get('maxMagnitude'), 2)}, closest {fmt_float(eq.get('closestEventKm'), 1, ' km')}",
        ],
        [
            "NASA EONET Hazards",
            f"+{fmt_int(bd.get('naturalHazardPoints'))} pts",
            f"{fmt_int(eo.get('countWithinRadius'))} nearby",
            f"Sampled {fmt_int(eo.get('totalGlobalOpenSampled'))} global open wildfires/storms/volcanoes",
        ],
        [
            "NOAA Space Weather",
            f"+{fmt_int(bd.get('spaceWeatherPoints'))} pts",
            str(sp.get("gnssSatelliteRiskTier") or "-"),
            f"Kp {fmt_float(sp.get('planetaryKp'), 2)} (24h peak {fmt_float(sp.get('peak24hKp'), 2)}), Scale {sp.get('noaaGeomagneticScale') or '-'}",
        ],
    ]
    lines.append(render_table(["GeoRisk Pillar", "Score", "Tier / Status", "Live Signal Summary"], rows))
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
        help="Slack or Discord webhook URL to alert on severe weather, unhealthy AQI, high sea delays, major earthquakes/tsunamis, NOAA geomagnetic storms, or elevated supply-chain disruption.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="georisk_radar.py",
        description=(
            "Global Supply-Chain Weather Ops, WHO Air Quality, Maritime Douglas Sea-State, "
            "USGS Real-Time Earthquakes, NOAA SWPC Space Weather Kp & 6-Source Supply-Chain "
            "Disruption Risk CLI (Python stdlib-only, zero signup preview + instant --trial-key)."
        ),
    )
    _add_shared_flags(parser, is_subparser=False)

    sub = parser.add_subparsers(dest="command", required=False)

    p_weather = sub.add_parser("weather", help="Operational weather risk, WMO codes & drone/aviation/road suitability")
    p_weather.add_argument("city", nargs="?", default=None, help="City name (default: Busan unless --lat/--lon supplied)")
    p_weather.add_argument("--lat", type=float, default=None, help="WGS-84 latitude (-90 to 90)")
    p_weather.add_argument("--lon", type=float, default=None, help="WGS-84 longitude (-180 to 180)")
    _add_shared_flags(p_weather, is_subparser=True)

    p_aqi = sub.add_parser("aqi", help="Global US/EU AQI, PM2.5/PM10/UV & WHO outdoor workforce advisory")
    p_aqi.add_argument("city", nargs="?", default=None, help="City name (default: Seoul unless --lat/--lon supplied)")
    p_aqi.add_argument("--lat", type=float, default=None, help="WGS-84 latitude (-90 to 90)")
    p_aqi.add_argument("--lon", type=float, default=None, help="WGS-84 longitude (-180 to 180)")
    _add_shared_flags(p_aqi, is_subparser=True)

    p_marine = sub.add_parser("marine", help="Maritime wave height, swell, WMO Douglas Scale (0-9) & port-delay risk")
    p_marine.add_argument("city", nargs="?", default=None, help="Coastal port city (default: Busan unless --lat/--lon supplied)")
    p_marine.add_argument("--lat", type=float, default=None, help="Coastal/offshore WGS-84 latitude")
    p_marine.add_argument("--lon", type=float, default=None, help="Coastal/offshore WGS-84 longitude")
    _add_shared_flags(p_marine, is_subparser=True)

    p_quakes = sub.add_parser("quakes", help="Real-time USGS earthquakes with tsunami flags, PAGER alerts & Haversine distance")
    p_quakes.add_argument("city", nargs="?", default=None, help="Optional target city for regional radius filter")
    p_quakes.add_argument("--min-mag", dest="min_mag", type=float, default=4.5, help="Minimum magnitude (0-10, default: 4.5)")
    p_quakes.add_argument("--days", type=int, default=7, help="Lookback window in days (1-30, default: 7)")
    p_quakes.add_argument("--limit", type=int, default=None, help="Max events to return (1-100)")
    p_quakes.add_argument("--lat", type=float, default=None, help="Optional target latitude")
    p_quakes.add_argument("--lon", type=float, default=None, help="Optional target longitude")
    p_quakes.add_argument("--radius", type=float, default=None, help="Radius in km when city or lat/lon is provided (10-20000)")
    _add_shared_flags(p_quakes, is_subparser=True)

    p_space = sub.add_parser("space", help="NOAA SWPC planetary Kp index, G0-G5 storm scale & GNSS/satellite risk")
    p_space.add_argument("--alerts-limit", dest="alerts_limit", type=int, default=None, help="Max official SWPC alerts (1-30)")
    _add_shared_flags(p_space, is_subparser=True)

    p_risk = sub.add_parser("risk", help="Unified 6-source Supply-Chain Geo-Risk score (Weather+AQI+Marine+USGS+EONET+NOAA)")
    p_risk.add_argument("city", nargs="?", default=None, help="Target port/factory/city (default: Busan unless --lat/--lon supplied)")
    p_risk.add_argument("--lat", type=float, default=None, help="WGS-84 latitude (-90 to 90)")
    p_risk.add_argument("--lon", type=float, default=None, help="WGS-84 longitude (-180 to 180)")
    p_risk.add_argument("--radius", type=float, default=500, help="Hazard/seismic search radius in km (50-2500, default: 500)")
    p_risk.add_argument("--days", type=int, default=7, help="Seismic lookback window in days (1-30, default: 7)")
    _add_shared_flags(p_risk, is_subparser=True)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command and not args.trial_key:
        parser.print_help(sys.stderr)
        return 2

    client = GeoRiskClient(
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
        if cmd == "weather":
            params = build_location_params(args.city, args.lat, args.lon, default_city="Busan")
            payload, raw = client.get("weather-ops", params)
            rendered = format_weather(payload)
        elif cmd == "aqi":
            params = build_location_params(args.city, args.lat, args.lon, default_city="Seoul")
            payload, raw = client.get("air-quality", params)
            rendered = format_aqi(payload)
        elif cmd == "marine":
            params = build_location_params(args.city, args.lat, args.lon, default_city="Busan")
            payload, raw = client.get("marine-sea-state", params)
            rendered = format_marine(payload)
        elif cmd == "quakes":
            params = build_location_params(args.city, args.lat, args.lon, default_city=None)
            params["min_magnitude"] = args.min_mag
            params["days"] = args.days
            if args.limit is not None:
                params["limit"] = args.limit
            if args.radius is not None:
                params["radius_km"] = args.radius
            payload, raw = client.get("earthquakes", params)
            rendered = format_quakes(payload)
        elif cmd == "space":
            params = {}
            if args.alerts_limit is not None:
                params["alerts_limit"] = args.alerts_limit
            payload, raw = client.get("space-weather", params)
            rendered = format_space(payload)
        elif cmd == "risk":
            params = build_location_params(args.city, args.lat, args.lon, default_city="Busan")
            params["radius_km"] = args.radius
            params["days"] = args.days
            payload, raw = client.get("supply-chain-risk", params)
            rendered = format_risk(payload)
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
