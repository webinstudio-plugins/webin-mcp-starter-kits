#!/usr/bin/env python3
"""Offline unit tests for georisk_radar.py (Python stdlib unittest, zero external deps)."""
from __future__ import annotations

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import georisk_radar as geo  # noqa: E402


class TestClientRoutingAndLocation(unittest.TestCase):
    def test_01_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = geo.GeoRiskClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("weather-ops", {"city": "Busan"})
            self.assertEqual(
                url,
                f"{geo.DIRECT_BASE_URL}/v1/preview/geo/weather-ops?city=Busan",
            )
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)
            self.assertIn("webinstudio-georisk-supplychain-radar", headers["User-Agent"])

    def test_02_webin_api_key_routes_to_paid_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = geo.GeoRiskClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request("air-quality", {"city": "Seoul"})
            self.assertEqual(
                url,
                f"{geo.DIRECT_BASE_URL}/v1/geo/air-quality?city=Seoul",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_PRO_TEST_KEY")

    def test_03_trial_key_routes_to_paid_origin_as_free_trial(self) -> None:
        trial_token = "WEBIN_TRIAL_1797330000_deadbeef_0123456789abcdef"
        with patch.dict(os.environ, {"WEBIN_API_KEY": trial_token}, clear=True):
            client = geo.GeoRiskClient()
            self.assertEqual(client.auth_mode, "free_trial")
            url, headers = client.build_request("earthquakes", {"min_magnitude": 5.0, "days": 14, "limit": 50})
            self.assertIn("/v1/geo/earthquakes?", url)
            self.assertIn("limit=50", url)
            self.assertEqual(headers["X-Webin-Api-Key"], trial_token)

    def test_04_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = geo.GeoRiskClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("marine-sea-state", {"city": "Busan"})
            self.assertIn("/v1/preview/geo/marine-sea-state?", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_05_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_geo_key_999"}, clear=True):
            client = geo.GeoRiskClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("supply-chain-risk", {"city": "Busan", "radius_km": 500})
            self.assertEqual(
                url,
                f"https://{geo.DEFAULT_RAPIDAPI_HOST}/v1/geo/supply-chain-risk?city=Busan&radius_km=500",
            )
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_geo_key_999")
            self.assertEqual(headers["X-RapidAPI-Host"], geo.DEFAULT_RAPIDAPI_HOST)

    def test_06_build_location_params_city_vs_coordinates(self) -> None:
        self.assertEqual(geo.build_location_params("Tokyo", None, None, "Busan"), {"city": "Tokyo"})
        self.assertEqual(geo.build_location_params(None, None, None, "Busan"), {"city": "Busan"})
        self.assertEqual(geo.build_location_params(None, 51.96, 4.0, "Busan"), {"lat": 51.96, "lon": 4.0})
        self.assertEqual(geo.build_location_params("Rotterdam", 51.96, 4.0, "Busan"), {"lat": 51.96, "lon": 4.0, "city": "Rotterdam"})
        self.assertEqual(geo.build_location_params(None, None, None, None), {})

    def test_07_helper_formatters_handle_nulls_and_locations(self) -> None:
        self.assertEqual(geo.fmt_int(12345), "12,345")
        self.assertEqual(geo.fmt_int(None), "-")
        self.assertEqual(geo.fmt_float(1.482, 2, " m"), "1.48 m")
        self.assertEqual(geo.fmt_float(None, 2, " m"), "-")
        self.assertEqual(geo.fmt_bool(True), "YES")
        self.assertEqual(geo.fmt_bool(False), "NO")
        self.assertEqual(
            geo.fmt_location({"name": "Busan", "countryCode": "KR", "lat": 35.10, "lon": 129.03}),
            "Busan, KR (35.10, 129.03)",
        )
        self.assertEqual(geo.fmt_location({"lat": 51.96, "lon": 4.0}), "(51.96, 4.00)")


class TestSixFormatters(unittest.TestCase):
    def test_08_format_weather(self) -> None:
        out = geo.format_weather(
            {
                "location": {"name": "Busan", "countryCode": "KR", "lat": 35.10, "lon": 129.03},
                "observedAt": "2026-12-14T23:30",
                "operationsRisk": "CAUTION_WIND_RAIN",
                "riskFactors": ["Elevated surface wind/gusts (21.8 / 47.2 km/h)"],
                "current": {
                    "temperatureC": 7.5,
                    "feelsLikeC": 3.0,
                    "windSpeedKmh": 21.8,
                    "windGustsKmh": 47.2,
                    "precipitationMm": 0.0,
                    "visibilityKm": 16.0,
                    "weatherCode": 1,
                    "condition": "Mainly clear",
                },
                "suitability": {
                    "droneOps": {"suitable": False, "status": "NO_GO"},
                    "aviationVisual": {"suitable": True, "status": "VFR_FAVORABLE"},
                    "logisticsRoad": {"suitable": True, "status": "NORMAL_TRANSIT"},
                    "craneOutdoorOps": {"suitable": True, "status": "SAFE"},
                },
                "outlook48h": {"peakWindGustKmh": 52.0, "totalPrecipitationMm": 1.2},
                "daily7d": [
                    {
                        "date": "2026-12-14",
                        "condition": "Mainly clear",
                        "tempMinC": 2.4,
                        "tempMaxC": 10.1,
                        "precipitationSumMm": 0.0,
                        "precipitationProbabilityMaxPct": 10,
                        "windSpeedMaxKmh": 25.0,
                        "windGustsMaxKmh": 48.0,
                    }
                ],
            }
        )
        self.assertIn("Busan, KR", out)
        self.assertIn("CAUTION_WIND_RAIN", out)
        self.assertIn("VFR_FAVORABLE", out)
        self.assertIn("2026-12-14", out)
        self.assertNotIn("None", out)

    def test_09_format_aqi(self) -> None:
        out = geo.format_aqi(
            {
                "location": {"name": "Seoul", "countryCode": "KR", "lat": 37.57, "lon": 126.98},
                "observedAt": "2026-12-14T23:00",
                "whoHealthCategory": "GOOD",
                "healthRiskLevel": 1,
                "uvRiskLevel": "LOW",
                "outdoorWorkforceAdvisory": "Clean ambient air; normal outdoor workforce approved.",
                "metrics": {
                    "usAqi": 32,
                    "europeanAqi": 28,
                    "pm25UgM3": 7.8,
                    "pm10UgM3": 14.2,
                    "ozoneUgM3": 44.0,
                    "nitrogenDioxideUgM3": 18.4,
                    "sulphurDioxideUgM3": 4.2,
                    "carbonMonoxideUgM3": 210.0,
                    "uvIndex": 0.0,
                },
                "whoGuidelineExceedance": {
                    "pm25ExceedsWho24h15": False,
                    "pm10ExceedsWho24h45": False,
                    "no2ExceedsWho24h25": False,
                },
                "outlook48h": {"peakUsAqi": 54, "peakPm25UgM3": 14.5},
            }
        )
        self.assertIn("Seoul, KR", out)
        self.assertIn("GOOD", out)
        self.assertIn("7.80 ug/m3", out)
        self.assertNotIn("None", out)

    def test_10_format_marine_coastal_and_inland(self) -> None:
        out_coastal = geo.format_marine(
            {
                "location": {"name": "Busan", "countryCode": "KR", "lat": 35.10, "lon": 129.03},
                "marineDataAvailable": True,
                "douglasSeaScale": {"degree": 4, "description": "Moderate", "rangeMeters": "1.25–2.5"},
                "portDelayRisk": "MODERATE_SWELL",
                "maritimeAdvisory": "Moderate swell (1.48 m): monitor small-craft schedules.",
                "current": {
                    "waveHeightM": 1.48,
                    "wavePeriodS": 6.95,
                    "swellWaveHeightM": 0.98,
                    "oceanCurrentVelocityKmh": 0.6,
                },
                "peakWaveHeight3dM": 1.52,
                "outlook3d": [
                    {"date": "2026-12-14", "waveHeightMaxM": 1.52, "douglasMax": 4, "swellWaveHeightMaxM": 1.05, "wavePeriodMaxS": 7.2}
                ],
            }
        )
        self.assertIn("MODERATE_SWELL", out_coastal)
        self.assertIn("Degree 4 (Moderate", out_coastal)
        self.assertIn("1.48 m", out_coastal)
        self.assertNotIn("None", out_coastal)

        out_inland = geo.format_marine(
            {
                "location": {"name": "Rotterdam", "countryCode": "NL", "lat": 51.92, "lon": 4.48},
                "marineDataAvailable": False,
                "douglasSeaScale": None,
                "portDelayRisk": "NOT_APPLICABLE_INLAND",
                "maritimeAdvisory": "Coordinate is inland outside marine grid.",
                "current": {"waveHeightM": None},
                "peakWaveHeight3dM": None,
                "outlook3d": [],
            }
        )
        self.assertIn("NOT_APPLICABLE_INLAND", out_inland)
        self.assertIn("Inland coordinate", out_inland)
        self.assertNotIn("None", out_inland)

    def test_11_format_quakes(self) -> None:
        out = geo.format_quakes(
            {
                "query": {"minMagnitude": 4.5, "days": 7, "targetLocation": None, "radiusKm": None},
                "seismicAlertTier": "ELEVATED",
                "totalMatched": 30,
                "returnedCount": 1,
                "summary": {"maxMagnitude": 5.9, "tsunamiWarningCount": 0, "pagerOrangeRedCount": 0, "closestEventKm": None},
                "events": [
                    {
                        "id": "us6000uh7x",
                        "magnitude": 5.9,
                        "depthKm": 10.0,
                        "distanceKm": None,
                        "tsunamiWarning": False,
                        "pagerAlert": "green",
                        "place": "western Indian-Antarctic Ridge",
                        "timeIso": "2026-12-09T14:49:05.132Z",
                    }
                ],
            }
        )
        self.assertIn("ELEVATED", out)
        self.assertIn("M5.90", out)
        self.assertIn("western Indian-Antarctic Ridge", out)
        self.assertNotIn("None", out)

    def test_12_format_space(self) -> None:
        out = geo.format_space(
            {
                "observedAtUtc": "2026-12-14T09:00:00",
                "planetaryKp": 2.33,
                "peak24hKp": 2.67,
                "noaaGeomagneticScale": "G0",
                "geomagneticCondition": "Quiet / Nominal Geomagnetic Field",
                "gnssSatelliteRiskTier": "NOMINAL",
                "operationalImpact": {
                    "gnssGpsPrecision": "NOMINAL — Precision GNSS/RTK normal.",
                    "leoSatelliteDrag": "NOMINAL",
                    "hfRadioAviation": "NOMINAL",
                },
                "totalOfficialAlerts": 42,
                "latestAlerts": [
                    {
                        "productId": "AEEF",
                        "messageCode": "ALTK04",
                        "issuedAtUtc": "2026-12-14 08:15:00",
                        "headline": "ALERT: Geomagnetic K-index of 4",
                    }
                ],
            }
        )
        self.assertIn("2.33", out)
        self.assertIn("G0", out)
        self.assertIn("ALTK04", out)
        self.assertNotIn("None", out)

    def test_13_format_risk(self) -> None:
        out = geo.format_risk(
            {
                "location": {"name": "Busan", "countryCode": "KR", "lat": 35.10, "lon": 129.03},
                "radiusKm": 500,
                "disruptionScore": 24,
                "disruptionTier": "GUARDED",
                "executiveSummary": "Busan, KR supply-chain geo-risk is GUARDED (24/100) across 6 live feeds.",
                "riskDrivers": ["Weather caution (Mainly clear, wind 21.8 km/h)", "Moderate maritime swell (1.48 m wave)"],
                "riskBreakdown": {
                    "weatherPoints": 14,
                    "airQualityPoints": 0,
                    "marinePoints": 10,
                    "seismicPoints": 0,
                    "naturalHazardPoints": 0,
                    "spaceWeatherPoints": 0,
                },
                "weatherOps": {"operationsRisk": "CAUTION_WIND_RAIN", "condition": "Mainly clear", "temperatureC": 7.5, "windGustsKmh": 47.2},
                "airQuality": {"whoHealthCategory": "GOOD", "usAqi": 32, "pm25UgM3": 7.8, "uvIndex": 0.0},
                "marineOps": {"portDelayRisk": "MODERATE_SWELL", "waveHeightM": 1.48, "douglasSeaScale": {"degree": 4}, "peakWaveHeight3dM": 1.52},
                "nearbyEarthquakes": {"seismicAlertTier": "LOW", "countWithinRadius": 0, "maxMagnitude": None, "closestEventKm": None},
                "nearbyNaturalHazards": {"countWithinRadius": 0, "totalGlobalOpenSampled": 30},
                "spaceWeatherKp": {"planetaryKp": 2.33, "peak24hKp": 2.67, "noaaGeomagneticScale": "G0", "gnssSatelliteRiskTier": "NOMINAL"},
                "sourcesSucceeded": [
                    "open-meteo-weather",
                    "open-meteo-air-quality",
                    "open-meteo-marine",
                    "usgs-earthquakes",
                    "nasa-eonet-hazards",
                    "noaa-swpc-space-weather",
                ],
            }
        )
        self.assertIn("24/100", out)
        self.assertIn("GUARDED", out)
        self.assertIn("6/6", out)
        self.assertIn("NOAA Space Weather", out)
        self.assertNotIn("None", out)


class TestAlertsWebhooksTrialAndCli(unittest.TestCase):
    def test_14_extract_alert_triggers_weather_aqi_marine(self) -> None:
        self.assertEqual(
            geo.extract_alert_triggers("weather", {"operationsRisk": "SEVERE_WEATHER_DISRUPTION"}),
            [geo.ALERT_SEVERE_WEATHER],
        )
        self.assertEqual(
            geo.extract_alert_triggers("weather", {"operationsRisk": "NORMAL"}),
            [],
        )
        self.assertEqual(
            geo.extract_alert_triggers("aqi", {"whoHealthCategory": "HAZARDOUS", "healthRiskLevel": 5}),
            [geo.ALERT_UNHEALTHY_AQI],
        )
        self.assertEqual(
            geo.extract_alert_triggers("marine", {"portDelayRisk": "HIGH_SEA_DELAY_RISK"}),
            [geo.ALERT_HIGH_SEA_DELAY],
        )

    def test_15_extract_alert_triggers_quakes_space_and_risk(self) -> None:
        self.assertIn(
            geo.ALERT_MAJOR_SEISMIC,
            geo.extract_alert_triggers("quakes", {"seismicAlertTier": "HIGH_MAJOR_EVENT", "summary": {"tsunamiWarningCount": 1}}),
        )
        self.assertIn(
            geo.ALERT_SPACE_STORM,
            geo.extract_alert_triggers("space", {"gnssSatelliteRiskTier": "STORM_WARNING", "noaaGeomagneticScale": "G3"}),
        )
        risk_triggers = geo.extract_alert_triggers(
            "risk",
            {
                "disruptionScore": 68,
                "disruptionTier": "SEVERE",
                "weatherOps": {"operationsRisk": "SEVERE_WEATHER_DISRUPTION"},
                "marineOps": {"portDelayRisk": "HIGH_SEA_DELAY_RISK"},
                "spaceWeatherKp": {"gnssSatelliteRiskTier": "STORM_WARNING"},
            },
        )
        self.assertIn(geo.ALERT_SEVERE_WEATHER, risk_triggers)
        self.assertIn(geo.ALERT_HIGH_SEA_DELAY, risk_triggers)
        self.assertIn(geo.ALERT_SPACE_STORM, risk_triggers)
        self.assertIn(geo.ALERT_HIGH_DISRUPTION, risk_triggers)

    def test_16_webhook_payload_adapts_discord_vs_slack(self) -> None:
        discord = geo.build_webhook_payload(
            "https://discord.com/api/webhooks/111/aaa",
            "risk",
            [geo.ALERT_HIGH_DISRUPTION],
            "Busan disruption 68/100",
            {"location": {"name": "Busan", "countryCode": "KR", "lat": 35.1, "lon": 129.03}},
        )
        self.assertIn("content", discord)
        self.assertNotIn("text", discord)
        self.assertIn(geo.ALERT_HIGH_DISRUPTION, discord["content"])
        self.assertIn("Busan, KR", discord["content"])

        slack = geo.build_webhook_payload(
            "https://hooks.slack.com/services/T/B/X",
            "space",
            [geo.ALERT_SPACE_STORM],
            "NOAA G3 Storm",
            {"noaaGeomagneticScale": "G3"},
        )
        self.assertIn("text", slack)
        self.assertIn("[Webin GeoRisk Supply-Chain Radar Alert: NOAA_GEOMAGNETIC_STORM]", slack["text"])

    def test_17_webhook_fires_on_severe_and_skips_nominal(self) -> None:
        severe_res = {
            "preview": True,
            "data": {"ok": True, "location": {"name": "Busan", "countryCode": "KR"}, "disruptionScore": 72, "disruptionTier": "SEVERE"},
        }
        nominal_res = {
            "preview": True,
            "data": {"ok": True, "location": {"name": "Busan", "countryCode": "KR"}, "disruptionScore": 12, "disruptionTier": "LOW"},
        }
        with patch.object(geo.GeoRiskClient, "get", return_value=(severe_res["data"], severe_res)):
            with patch.object(geo, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = geo.main(["risk", "Busan", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn(geo.ALERT_HIGH_DISRUPTION, err_buf.getvalue())

        with patch.object(geo.GeoRiskClient, "get", return_value=(nominal_res["data"], nominal_res)):
            with patch.object(geo, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                with redirect_stdout(io.StringIO()):
                    rc = geo.main(["risk", "Busan", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_not_called()

    def test_18_standalone_trial_key_prints_112_apis_and_supports_json(self) -> None:
        minted = {
            "ok": True,
            "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789",
            "callsIncluded": 25,
            "ttlHours": 24,
            "expiresAt": "2026-12-15T14:30:00.000Z",
            "usageHeader": "X-Webin-Api-Key",
            "worksAcrossAllGateways": 12,
            "paidEndpointsUnlocked": 112,
        }
        with patch.object(geo.GeoRiskClient, "mint_trial_key", return_value=minted):
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = geo.main(["--trial-key"])
            self.assertEqual(rc, 0)
            self.assertIn(minted["apiKey"], out_buf.getvalue())
            self.assertIn("112 paid APIs across all 12", out_buf.getvalue())

            json_buf = io.StringIO()
            with redirect_stdout(json_buf):
                rc2 = geo.main(["--trial-key", "--json"])
            self.assertEqual(rc2, 0)
            parsed = json.loads(json_buf.getvalue())
            self.assertEqual(parsed["worksAcrossAllGateways"], 12)
            self.assertEqual(parsed["paidEndpointsUnlocked"], 112)

    def test_19_trial_key_with_subcommand_auto_upgrades_to_paid_route(self) -> None:
        minted = {"ok": True, "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789"}
        captured: dict = {}

        def fake_get(self_client, endpoint, params):
            captured["auth_mode"] = self_client.auth_mode
            captured["api_key"] = self_client.api_key
            captured["endpoint"] = endpoint
            captured["params"] = params
            self_client.last_response_headers = {"x-webin-trial-remaining": "24"}
            return {"ok": True, "operationsRisk": "NORMAL"}, {"ok": True}

        with patch.object(geo.GeoRiskClient, "mint_trial_key", return_value=minted):
            with patch.object(geo.GeoRiskClient, "get", fake_get):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = geo.main(["weather", "Busan", "--trial-key"])
                self.assertEqual(rc, 0)
                self.assertEqual(captured["auth_mode"], "free_trial")
                self.assertEqual(captured["api_key"], minted["apiKey"])
                self.assertEqual(captured["endpoint"], "weather-ops")
                self.assertIn("24 trial calls remaining", buf.getvalue())

    def test_20_cli_dispatch_all_six_subcommands_and_json_flag(self) -> None:
        captured: dict = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"ok": True}, {"preview": True, "ok": True}

        with patch.object(geo.GeoRiskClient, "get", fake_get):
            for argv, expected_ep, expected_params in [
                (["weather", "Busan", "--json"], "weather-ops", {"city": "Busan"}),
                (["aqi", "Seoul"], "air-quality", {"city": "Seoul"}),
                (["marine", "--lat", "51.96", "--lon", "4.0"], "marine-sea-state", {"lat": 51.96, "lon": 4.0}),
                (["quakes", "Tokyo", "--min-mag", "5.0", "--days", "14", "--radius", "600"], "earthquakes", {"city": "Tokyo", "min_magnitude": 5.0, "days": 14, "radius_km": 600.0}),
                (["space", "--alerts-limit", "5"], "space-weather", {"alerts_limit": 5}),
                (["risk", "Rotterdam", "--radius", "750", "--days", "10", "--json"], "supply-chain-risk", {"city": "Rotterdam", "radius_km": 750.0, "days": 10}),
            ]:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = geo.main(argv)
                self.assertEqual(rc, 0)
                self.assertEqual(captured["endpoint"], expected_ep)
                self.assertEqual(captured["params"], expected_params)
                if "--json" in argv:
                    self.assertTrue(json.loads(buf.getvalue())["ok"])

    def test_21_cli_returns_nonzero_on_runtime_error_and_missing_command(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_missing = geo.main([])
        self.assertEqual(rc_missing, 2)

        with patch.object(geo.GeoRiskClient, "get", side_effect=RuntimeError("HTTP 404 CITY_NOT_FOUND")):
            err_buf2 = io.StringIO()
            with redirect_stderr(err_buf2):
                rc_err = geo.main(["weather", "Atlantis99999"])
        self.assertEqual(rc_err, 1)
        self.assertIn("CITY_NOT_FOUND", err_buf2.getvalue())

    def test_22_trial_key_mint_error_returns_nonzero(self) -> None:
        with patch.object(geo.GeoRiskClient, "mint_trial_key", side_effect=RuntimeError("HTTP 429 trial_ip_limit_reached")):
            err_buf = io.StringIO()
            with redirect_stderr(err_buf):
                rc = geo.main(["--trial-key"])
        self.assertEqual(rc, 1)
        self.assertIn("429", err_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
