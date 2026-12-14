# Global Supply-Chain Weather, Natural Hazards (USGS & NASA EONET), Marine Sea-State, Air Quality & NOAA Space Weather CLI

Zero-dependency Python 3.9+ CLI (`stdlib` only — zero `pip install`, zero signup needed for live previews) powered by **[Webin Studio's Global Supply-Chain Weather, Natural Hazards, Marine Sea-State, Air Quality & Space Weather Risk API](https://webinstudio-georisk-weather-api.thenthenthen.workers.dev/)** — our **12th Edge Gateway (`112` Paid Commercial APIs)**.

Monitor **operational weather risk & drone/aviation/road/crane suitability** (Open-Meteo NWP Forecast & Geocoding), **US/EU Air Quality, PM2.5/PM10/UV & WHO outdoor workforce advisories** (CAMS), **maritime wave height, swell, ocean currents, WMO Douglas Sea Scale (0–9) & port-delay risk** (Open-Meteo Marine), **real-time USGS earthquakes with tsunami flags, PAGER alerts & Haversine distance**, **NOAA SWPC planetary Kp index, G0–G5 geomagnetic storms & GNSS/satellite drift risk**, and **unified 6-source Supply-Chain Geo-Risk disruption scores** (fusing Weather + AQI + Marine + USGS + NASA EONET active wildfires/storms/volcanoes + NOAA Kp) — with built-in **1-command free 25-call cross-gateway trial key minting (`--trial-key`)** and automatic **Slack or Discord webhook alerts**.

> **Try it in your browser (zero signup + 1-Click Free 25-Call Trial Key):** [Live Global Supply-Chain Weather, Marine, Seismic & Space Weather GeoRisk Playground #14 (`georisk-radar.html`) →](https://webinstudio-plugins.github.io/webin-studio-products/georisk-radar.html)

---

## 2-Second Quickstart (Zero Signup · Zero `pip install`)

```bash
# 1. Operational weather risk, WMO codes & drone/aviation/road/crane suitability
python georisk_radar.py weather Busan

# 2. Global US/EU AQI, PM2.5/PM10/UV & WHO outdoor workforce advisory
python georisk_radar.py aqi Seoul

# 3. Maritime wave height, swell, WMO Douglas Sea Scale (0-9) & port-delay risk
python georisk_radar.py marine Busan
python georisk_radar.py marine --lat 51.96 --lon 4.00

# 4. Real-time USGS earthquakes with tsunami flags, PAGER alerts & Haversine distance
python georisk_radar.py quakes
python georisk_radar.py quakes Tokyo --min-mag 4.5 --days 14 --radius 600

# 5. NOAA SWPC planetary Kp index, G0-G5 storm scale & GNSS/satellite drift risk
python georisk_radar.py space

# 6. Unified 6-source Supply-Chain Geo-Risk synthesis (Weather + AQI + Marine + USGS + NASA EONET + NOAA Kp)
python georisk_radar.py risk Busan
python georisk_radar.py risk Tokyo --radius 500
```

Need uncapped full payloads right away? Mint a **free 25-call / 24-hour cross-gateway trial key** (works across **all 12 Webin Studio gateways / 112 paid APIs**, no credit card required) in one command:

```bash
# Mint and print your free 25-call cross-gateway WEBIN_TRIAL_... key
python georisk_radar.py --trial-key

# Or auto-mint a free trial key and immediately execute a full uncapped paid assessment!
python georisk_radar.py risk Busan --trial-key --json
```

Add `--json` to any subcommand for machine-readable logistics/ERP/insurance pipelines, or `--webhook https://hooks.slack.com/...` (or a Discord webhook URL) to fire instant alerts on **`SEVERE_WEATHER_DISRUPTION`**, **`UNHEALTHY_AIR_QUALITY`**, **`HIGH_SEA_DELAY_RISK`**, **`MAJOR_SEISMIC_OR_TSUNAMI`**, **`NOAA_GEOMAGNETIC_STORM`**, or **`ELEVATED_SUPPLY_CHAIN_DISRUPTION`**:

```bash
# Machine-readable JSON + automatic Slack/Discord supply-chain disruption alert
python georisk_radar.py risk Busan --webhook "$SLACK_WEBHOOK_URL" --json
```

---

## Verified Live Terminal Outputs

### 1. Operational Weather & Maritime Sea-State (`Busan`)

```bash
python georisk_radar.py weather Busan
python georisk_radar.py marine Busan
```

```text
=== Operational Weather Risk & Logistics Suitability: Busan, KR (35.10, 129.03) ===
Operations Risk: CAUTION_WIND_RAIN | Condition: Mainly clear (WMO 1)
Suitability    : Drone=NO_GO | Aviation=VFR_FAVORABLE | Road=NORMAL_TRANSIT | Crane=SAFE

=== Maritime Sea-State, WMO Douglas Scale & Port-Delay Risk: Busan, KR (35.10, 129.03) ===
Port Delay Risk: MODERATE_SWELL | Marine Grid: AVAILABLE | Douglas Scale: Degree 4 (Moderate, 1.25–2.5 m)
Wave Telemetry : Height 1.48 m | Period 6.95 s | Swell 0.98 m | Current 0.60 km/h | 3d Peak 1.52 m
```

### 2. Unified 6-Source Supply-Chain Geo-Risk (`Busan`)

```bash
python georisk_radar.py risk Busan
```

```text
=== Unified 6-Source Supply-Chain Geo-Risk Assessment: Busan, KR (35.10, 129.03) ===
Disruption     : 24/100 | Tier: GUARDED | Radius: 500 km | Feeds Active: 6/6
Summary        : Busan, KR supply-chain geo-risk is GUARDED (24/100) across 6 live feeds.
```

---

## Unlock Full Uncapped GeoRisk Feeds (Instant Free Trial, Polar `$19/mo` All-112, RapidAPI, MCPize)

Without an API key, `georisk_radar.py` runs in free `--preview` mode calling `/v1/preview/geo/*` (trimmed 3-day weather, top 5 earthquakes, top 3 SWPC alerts). Upgrade automatically to uncapped `/v1/geo/*` endpoints (full 7-day forecasts, 100-event USGS seismic feeds, up to 30 official NOAA SWPC bulletins & complete NASA EONET hazard lists) using **any** of these 3 rails:

```bash
# Option A: Free 25-Call Cross-Gateway Trial Key (instant, no credit card, works across all 12 gateways / 112 APIs)
python georisk_radar.py --trial-key
export WEBIN_API_KEY="WEBIN_TRIAL_..."
python georisk_radar.py quakes Tokyo --limit 50

# Option B: Polar $19/mo All-Access Pro Key (unlocks ALL 112 Webin Studio APIs across all 12 gateways)
export WEBIN_API_KEY="WEBIN_API_..."
python georisk_radar.py risk Busan

# Option C: RapidAPI subscription key
export RAPIDAPI_KEY="your_rapidapi_key"
python georisk_radar.py weather Busan
```

Pass `--preview` anytime to force free zero-signup preview mode even when keys are configured.

### Billing, Live Playground & MCP Integration Rails

| Rail | Pricing / Access | Link |
| :--- | :--- | :--- |
| **Live Browser Playground #14** | **`$0`** Zero Signup + 1-Click 25-Call Free Trial Key (Weather Ops, AQI, Marine Douglas Scale, USGS Quakes, NOAA Space Weather, 6-Source Supply-Chain Risk) | [**Open Live GeoRisk Supply-Chain Radar (`georisk-radar.html`) →**](https://webinstudio-plugins.github.io/webin-studio-products/georisk-radar.html) |
| **Instant Free 25-Call Trial Key** | **`$0`** (No Card · 24h · All **112 APIs across all 12 gateways**) | `POST https://webinstudio-georisk-weather-api.thenthenthen.workers.dev/v1/trial-key` |
| **Polar.sh All-Access Pro Key** | **`$19/mo`** flat (unlocks **all 112 APIs across all 12 edge gateways**) | [**Get All-Access Pro Key →**](https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K) |
| **Official MCP Registry (#13)** | `io.github.webinstudio-plugins/georisk-weather-mcp@1.0.0` | `POST https://webinstudio-georisk-weather-api.thenthenthen.workers.dev/mcp` |
| **RapidAPI Hub (16 Storefronts)** | **`$0` Free → Paid Tiers** (Credit Card) | [**Webin Studio RapidAPI Organization →**](https://rapidapi.com/organization/webinstudio-plugins) |
| **MCPize Managed MCP (12 Servers)** | Claude Desktop / Cursor / VS Code (Stripe + Base USDC) | [**MCPize Marketplace →**](https://mcpize.com/marketplace) |
| **x402 Autonomous Agent Rail** | **`$0.008–$0.02`** Base Mainnet USDC (`eip155:8453`) | [x402 Manifest](https://webinstudio-georisk-weather-api.thenthenthen.workers.dev/.well-known/x402) |
| **Webin Studio Product Portal** | 14 Live Playgrounds, 13 Starter Bots & 112 Paid APIs | [**Open Product Portal →**](https://webinstudio-plugins.github.io/webin-studio-products/) |

---

## Run Unit Tests

```bash
python -m unittest discover -s . -v
```

---

## Publisher & Support

- **Publisher:** Webin Studio (`145-65-00656`)
- **Support:** support@webinstudio.co.kr
