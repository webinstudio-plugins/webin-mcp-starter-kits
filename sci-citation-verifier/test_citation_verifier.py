#!/usr/bin/env python3
"""Offline unit tests for citation_verifier.py (Python stdlib unittest, zero external deps)."""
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
import citation_verifier as cv  # noqa: E402


class TestClientRoutingAndParsing(unittest.TestCase):
    def test_01_default_preview_mode_without_keys(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = cv.SciCitationClient()
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("verify-citation", {"doi": "10.1038/nature14539"})
            self.assertEqual(
                url,
                f"{cv.DIRECT_BASE_URL}/v1/preview/sci/verify-citation?doi=10.1038%2Fnature14539",
            )
            self.assertNotIn("X-Webin-Api-Key", headers)
            self.assertNotIn("X-RapidAPI-Key", headers)
            self.assertIn("webinstudio-sci-citation-verifier", headers["User-Agent"])

    def test_02_webin_api_key_routes_to_paid_origin(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = cv.SciCitationClient()
            self.assertEqual(client.auth_mode, "webin_api_key")
            url, headers = client.build_request("paper-search", {"query": "attention is all you need"})
            self.assertEqual(
                url,
                f"{cv.DIRECT_BASE_URL}/v1/sci/paper-search?query=attention+is+all+you+need",
            )
            self.assertEqual(headers["X-Webin-Api-Key"], "WEBIN_API_PRO_TEST_KEY")

    def test_03_trial_key_routes_to_paid_origin_as_free_trial(self) -> None:
        trial_token = "WEBIN_TRIAL_1797330000_deadbeef_0123456789abcdef"
        with patch.dict(os.environ, {"WEBIN_API_KEY": trial_token}, clear=True):
            client = cv.SciCitationClient()
            self.assertEqual(client.auth_mode, "free_trial")
            url, headers = client.build_request("author-profile", {"query": "Yoshua Bengio"})
            self.assertIn("/v1/sci/author-profile?", url)
            self.assertEqual(headers["X-Webin-Api-Key"], trial_token)

    def test_04_force_preview_overrides_api_key(self) -> None:
        with patch.dict(os.environ, {"WEBIN_API_KEY": "WEBIN_API_PRO_TEST_KEY"}, clear=True):
            client = cv.SciCitationClient(force_preview=True)
            self.assertEqual(client.auth_mode, "preview")
            url, headers = client.build_request("pubmed-clinical", {"query": "semaglutide"})
            self.assertIn("/v1/preview/sci/pubmed-clinical?", url)
            self.assertNotIn("X-Webin-Api-Key", headers)

    def test_05_rapidapi_key_routes_to_rapidapi_host(self) -> None:
        with patch.dict(os.environ, {"RAPIDAPI_KEY": "rapid_sci_key_999"}, clear=True):
            client = cv.SciCitationClient()
            self.assertEqual(client.auth_mode, "rapidapi")
            url, headers = client.build_request("arxiv-radar", {"category": "cs.AI"})
            self.assertEqual(
                url,
                f"https://{cv.DEFAULT_RAPIDAPI_HOST}/v1/sci/arxiv-radar?category=cs.AI",
            )
            self.assertEqual(headers["X-RapidAPI-Key"], "rapid_sci_key_999")
            self.assertEqual(headers["X-RapidAPI-Host"], cv.DEFAULT_RAPIDAPI_HOST)

    def test_06_resolve_verify_params_variants(self) -> None:
        self.assertEqual(cv.resolve_verify_params(), {"doi": "10.1038/nature14539"})
        self.assertEqual(
            cv.resolve_verify_params(["10.1016/S0140-6736(97)11096-0"]),
            {"doi": "10.1016/S0140-6736(97)11096-0"},
        )
        self.assertEqual(
            cv.resolve_verify_params(["https://doi.org/10.1038/nature14539"]),
            {"doi": "https://doi.org/10.1038/nature14539"},
        )
        self.assertEqual(
            cv.resolve_verify_params(["Deep", "learning"], author_flag="Yann LeCun", year_flag=2015),
            {"title": "Deep learning", "author": "Yann LeCun", "year": 2015},
        )
        self.assertEqual(
            cv.resolve_verify_params(doi_flag="10.1038/nature14539", title_flag="Deep learning"),
            {"doi": "10.1038/nature14539", "title": "Deep learning"},
        )

    def test_07_resolve_arxiv_params_variants(self) -> None:
        self.assertEqual(cv.resolve_arxiv_params(), {"category": "cs.AI"})
        self.assertEqual(cv.resolve_arxiv_params(["cs.LG"]), {"category": "cs.LG"})
        self.assertEqual(cv.resolve_arxiv_params(["q-bio.BM"]), {"category": "q-bio.BM"})
        self.assertEqual(
            cv.resolve_arxiv_params(["agentic", "AI"], limit=5),
            {"query": "agentic AI", "limit": 5},
        )
        self.assertEqual(
            cv.resolve_arxiv_params(category_flag="cs.CL", query_flag="hallucination", limit=3),
            {"category": "cs.CL", "query": "hallucination", "limit": 3},
        )

    def test_08_helper_formatters_handle_nulls_and_percentages(self) -> None:
        self.assertEqual(cv.fmt_int(113971), "113,971")
        self.assertEqual(cv.fmt_int(None), "-")
        self.assertEqual(cv.fmt_pct(0.9532), "95.3%")
        self.assertEqual(cv.fmt_pct(1), "100.0%")
        self.assertEqual(cv.fmt_pct(None), "-")
        self.assertEqual(cv.fmt_float(33.78, 2), "33.78")
        self.assertEqual(cv.fmt_bool(True), "YES")
        self.assertEqual(cv.fmt_bool(False), "NO")
        self.assertEqual(cv.fmt_bool(None), "-")
        self.assertEqual(cv.fmt_list(["Yann LeCun", "Yoshua Bengio"]), "Yann LeCun, Yoshua Bengio")


class TestSixFormatters(unittest.TestCase):
    def test_09_format_verify_exact_and_retracted(self) -> None:
        exact = cv.format_verify(
            {
                "query": {"doi": "10.1038/nature14539"},
                "citationVerdict": "VERIFIED_EXACT",
                "matchConfidence": 100,
                "titleSimilarity": 1.0,
                "tokenJaccard": 1.0,
                "isRetracted": False,
                "canonicalDoi": "10.1038/nature14539",
                "canonicalTitle": "Deep learning",
                "authors": ["Yann LeCun", "Yoshua Bengio", "Geoffrey E. Hinton"],
                "publicationYear": 2015,
                "venue": "Nature",
                "citedByCount": 113971,
                "openAccessPdfUrl": "https://hal.science/hal-04206682v1/file/Lecun2015.pdf",
                "checks": {"doiResolved": True, "titleMatched": None, "authorMatched": None, "yearMatched": None},
                "verificationReasons": ["DOI 10.1038/nature14539 resolved directly."],
                "candidatesChecked": 2,
            }
        )
        self.assertIn("VERIFIED_EXACT", exact)
        self.assertIn("100/100", exact)
        self.assertIn("Deep learning", exact)
        self.assertIn("113,971", exact)
        self.assertNotIn("None", exact)

        retracted = cv.format_verify(
            {
                "query": {"doi": "10.1016/S0140-6736(97)11096-0"},
                "citationVerdict": "RETRACTED_PAPER_WARNING",
                "matchConfidence": 100,
                "titleSimilarity": 1.0,
                "tokenJaccard": 1.0,
                "isRetracted": True,
                "retractionDetails": {
                    "noticeDoi": "10.1016/s0140-6736(10)60175-4",
                    "noticeDate": "2010-02-06",
                    "sources": ["openalex:is_retracted", "crossref:updated-by:retraction-watch"],
                },
                "canonicalDoi": "10.1016/s0140-6736(97)11096-0",
                "canonicalTitle": "RETRACTED: Ileal-lymphoid-nodular hyperplasia",
                "authors": ["Andrew J. Wakefield"],
                "publicationYear": 1998,
                "venue": "The Lancet",
                "citedByCount": 1450,
                "checks": {"doiResolved": True},
                "verificationReasons": ["RETRACTION WARNING: Paper is flagged as retracted."],
            }
        )
        self.assertIn("RETRACTED_PAPER_WARNING", retracted)
        self.assertIn("YES (WARNING!)", retracted)
        self.assertIn("2010-02-06", retracted)

    def test_10_format_verify_hallucinated_shows_closest_candidate(self) -> None:
        out = cv.format_verify(
            {
                "query": {"title": "Quantum Hyperdimensional Blockchain Neurology 2099"},
                "citationVerdict": "LIKELY_HALLUCINATED_FAKE",
                "matchConfidence": 15,
                "titleSimilarity": 0.2744,
                "tokenJaccard": 0.2222,
                "isRetracted": False,
                "canonicalDoi": None,
                "canonicalTitle": None,
                "authors": [],
                "checks": {"doiResolved": False, "titleMatched": False},
                "closestCandidate": {
                    "doi": "10.1007/978-981-96-9148-7_1",
                    "title": "Securing Blockchain with Quantum Tech",
                    "year": 2025,
                },
                "verificationReasons": ["Title similarity 27.4%."],
            }
        )
        self.assertIn("LIKELY_HALLUCINATED_FAKE", out)
        self.assertIn("15/100", out)
        self.assertIn("Closest Real", out)
        self.assertIn("10.1007/978-981-96-9148-7_1", out)

    def test_11_format_search(self) -> None:
        out = cv.format_search(
            {
                "source": "OpenAlex 250M+ Scholarly Works API",
                "query": "attention is all you need",
                "sort": "cited_by_count",
                "filters": {"fromYear": 2017, "openAccessOnly": False},
                "totalCount": 4323172,
                "returnedCount": 2,
                "papers": [
                    {
                        "year": 2015,
                        "citedByCount": 113971,
                        "title": "Deep learning",
                        "authors": ["Yann LeCun", "Yoshua Bengio"],
                        "venue": "Nature",
                        "doi": "10.1038/nature14539",
                        "isRetracted": False,
                    },
                    {
                        "year": 1998,
                        "citedByCount": 1450,
                        "title": "Retracted Study",
                        "authors": ["A. Author"],
                        "venue": "The Lancet",
                        "doi": "10.1016/fake",
                        "isRetracted": True,
                    },
                ],
            }
        )
        self.assertIn("4,323,172 total", out)
        self.assertIn("113,971", out)
        self.assertIn("10.1038/nature14539", out)
        self.assertIn("RETRACTED", out)

    def test_12_format_author(self) -> None:
        out = cv.format_author(
            {
                "source": "OpenAlex Authors API",
                "query": "Yoshua Bengio",
                "totalCount": 3,
                "returnedCount": 1,
                "topAuthor": {
                    "displayName": "Yoshua Bengio",
                    "orcid": "https://orcid.org/0000-0002-9322-3515",
                    "worksCount": 1382,
                    "citedByCount": 774060,
                    "hIndex": 241,
                    "i10Index": 869,
                    "twoYearMeanCitedness": 33.78,
                    "lastKnownInstitutions": [{"name": "Mila - Quebec Artificial Intelligence Institute"}],
                },
                "authors": [
                    {
                        "displayName": "Yoshua Bengio",
                        "worksCount": 1382,
                        "citedByCount": 774060,
                        "hIndex": 241,
                        "i10Index": 869,
                        "lastKnownInstitutions": [{"name": "Mila - Quebec Artificial Intelligence Institute"}],
                    }
                ],
            }
        )
        self.assertIn("Yoshua Bengio", out)
        self.assertIn("h-index: 241", out)
        self.assertIn("774,060", out)
        self.assertIn("0000-0002-9322-3515", out)

    def test_13_format_pubmed(self) -> None:
        out = cv.format_pubmed(
            {
                "query": "semaglutide",
                "sort": "date",
                "totalMatchingCount": 6333,
                "returnedCount": 1,
                "articles": [
                    {
                        "pmid": "43181990",
                        "pubDate": "2026 Dec 13",
                        "journalAbbrev": "Diabetes Technol Ther",
                        "title": "Semaglutide and Tirzepatide in Adults with Type 1 Diabetes.",
                        "doi": "10.1177/15209156261510520",
                    }
                ],
            }
        )
        self.assertIn("6,333 PubMed records", out)
        self.assertIn("43181990", out)
        self.assertIn("Diabetes Technol Ther", out)

    def test_14_format_arxiv(self) -> None:
        out = cv.format_arxiv(
            {
                "category": "cs.AI",
                "query": None,
                "totalResults": 219071,
                "returnedCount": 1,
                "preprints": [
                    {
                        "arxivId": "2612.19037v1",
                        "published": "2026-12-11T18:59:57Z",
                        "primaryCategory": "cs.CV",
                        "title": "SCHetch: Benchmarking VLMs for Verifiable PCB Reconstruction",
                        "authors": ["Qinpei Luo", "Ruichun Ma"],
                    }
                ],
            }
        )
        self.assertIn("219,071 preprints", out)
        self.assertIn("2612.19037v1", out)
        self.assertIn("cs.CV", out)

    def test_15_format_frontier(self) -> None:
        out = cv.format_frontier(
            {
                "topic": "GLP-1 receptor agonist",
                "totalAcademicSignals": 710455,
                "frontierMaturity": "ESTABLISHED_FRONTIER",
                "domainProfile": "BIOMEDICAL_CLINICAL",
                "signalBreakdown": {
                    "openAlexWorksTotal": 689095,
                    "arxivPreprintsTotal": 10,
                    "pubmedClinicalTotal": 21350,
                    "sourcesSucceeded": ["openalex", "arxiv", "pubmed"],
                },
                "highlights": ["Detected 710,455 total academic signals across 3/3 repositories."],
                "topCitedFoundationalPapers": [{"year": 2025, "title": "GLP-1 Dual Agonist Study", "citedByCount": 120}],
                "newestArxivPreprints": [{"published": "2026-10-12T00:00:00Z", "title": "Treatment Effects", "arxivId": "2610.35180v1"}],
                "latestPubMedClinicalPapers": [{"pubDate": "2026 Dec 13", "title": "Semaglutide Trial", "pmid": "43181990"}],
            }
        )
        self.assertIn("710,455 total", out)
        self.assertIn("ESTABLISHED_FRONTIER", out)
        self.assertIn("BIOMEDICAL_CLINICAL", out)
        self.assertIn("2610.35180v1", out)
        self.assertIn("PMID 43181990", out)


class TestAlertsWebhooksTrialAndCli(unittest.TestCase):
    def test_16_extract_alert_triggers_all_integrity_conditions(self) -> None:
        self.assertEqual(
            cv.extract_alert_triggers("verify", {"citationVerdict": "LIKELY_HALLUCINATED_FAKE"}),
            ["LIKELY_HALLUCINATED_FAKE"],
        )
        self.assertEqual(
            cv.extract_alert_triggers("verify", {"citationVerdict": "RETRACTED_PAPER_WARNING", "isRetracted": True}),
            ["RETRACTED_PAPER_WARNING"],
        )
        self.assertEqual(
            cv.extract_alert_triggers("verify", {"citationVerdict": "PARTIAL_MISMATCH"}),
            ["PARTIAL_MISMATCH"],
        )
        self.assertEqual(
            cv.extract_alert_triggers("search", {"papers": [{"title": "Bad", "isRetracted": True}]}),
            ["RETRACTED_PAPER_WARNING"],
        )
        self.assertEqual(
            cv.extract_alert_triggers("verify", {"citationVerdict": "VERIFIED_EXACT", "isRetracted": False}),
            [],
        )

    def test_17_webhook_payload_adapts_discord_vs_slack(self) -> None:
        discord = cv.build_webhook_payload(
            "https://discord.com/api/webhooks/111/aaa",
            "verify",
            ["LIKELY_HALLUCINATED_FAKE"],
            "Fake paper detected",
            {"query": {"title": "Fake Paper 2099"}},
        )
        self.assertIn("content", discord)
        self.assertNotIn("text", discord)
        self.assertIn("LIKELY_HALLUCINATED_FAKE", discord["content"])
        self.assertIn("Fake Paper 2099", discord["content"])

        slack = cv.build_webhook_payload(
            "https://hooks.slack.com/services/T/B/X",
            "verify",
            ["RETRACTED_PAPER_WARNING"],
            "Retracted Lancet paper",
            {"query": {"doi": "10.1016/S0140-6736(97)11096-0"}},
        )
        self.assertIn("text", slack)
        self.assertIn("[Webin AI Citation Verifier Alert: RETRACTED_PAPER_WARNING]", slack["text"])

    def test_18_webhook_fires_on_hallucinated_and_skips_verified(self) -> None:
        fake_res = {
            "preview": True,
            "data": {
                "ok": True,
                "query": {"title": "Hallucinated Paper 2099"},
                "citationVerdict": "LIKELY_HALLUCINATED_FAKE",
                "matchConfidence": 0,
                "isRetracted": False,
            },
        }
        verified_res = {
            "preview": True,
            "data": {
                "ok": True,
                "query": {"doi": "10.1038/nature14539"},
                "citationVerdict": "VERIFIED_EXACT",
                "matchConfidence": 100,
                "isRetracted": False,
            },
        }
        with patch.object(cv.SciCitationClient, "get", return_value=(fake_res["data"], fake_res)):
            with patch.object(cv, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = cv.main(["verify", "Hallucinated Paper 2099", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_called_once()
                self.assertIn("LIKELY_HALLUCINATED_FAKE", err_buf.getvalue())

        with patch.object(cv.SciCitationClient, "get", return_value=(verified_res["data"], verified_res)):
            with patch.object(cv, "send_webhook_alert", return_value=(True, "HTTP 200")) as mock_send:
                with redirect_stdout(io.StringIO()):
                    rc = cv.main(["verify", "10.1038/nature14539", "--webhook", "https://hooks.slack.com/services/T/B/X"])
                self.assertEqual(rc, 0)
                mock_send.assert_not_called()

    def test_19_standalone_trial_key_prints_100_apis_and_supports_json(self) -> None:
        minted = {
            "ok": True,
            "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789",
            "callsIncluded": 25,
            "ttlHours": 24,
            "expiresAt": "2026-12-15T13:30:00.000Z",
            "usageHeader": "X-Webin-Api-Key",
            "worksAcrossAllGateways": 10,
            "paidEndpointsUnlocked": 100,
        }
        with patch.object(cv.SciCitationClient, "mint_trial_key", return_value=minted):
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = cv.main(["--trial-key"])
            self.assertEqual(rc, 0)
            self.assertIn(minted["apiKey"], out_buf.getvalue())
            self.assertIn("100 paid APIs across all 10", out_buf.getvalue())

            json_buf = io.StringIO()
            with redirect_stdout(json_buf):
                rc2 = cv.main(["--trial-key", "--json"])
            self.assertEqual(rc2, 0)
            parsed = json.loads(json_buf.getvalue())
            self.assertEqual(parsed["worksAcrossAllGateways"], 10)
            self.assertEqual(parsed["paidEndpointsUnlocked"], 100)

    def test_20_trial_key_with_subcommand_auto_upgrades_to_paid_route(self) -> None:
        minted = {"ok": True, "apiKey": "WEBIN_TRIAL_1797330000_12345678_abcdef0123456789"}
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["auth_mode"] = self_client.auth_mode
            captured["api_key"] = self_client.api_key
            captured["endpoint"] = endpoint
            captured["params"] = params
            self_client.last_response_headers = {"x-webin-trial-remaining": "24"}
            return {"ok": True, "citationVerdict": "VERIFIED_EXACT", "matchConfidence": 100}, {"ok": True}

        with patch.object(cv.SciCitationClient, "mint_trial_key", return_value=minted):
            with patch.object(cv.SciCitationClient, "get", fake_get):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cv.main(["verify", "10.1038/nature14539", "--trial-key"])
                self.assertEqual(rc, 0)
                self.assertEqual(captured["auth_mode"], "free_trial")
                self.assertEqual(captured["api_key"], minted["apiKey"])
                self.assertEqual(captured["endpoint"], "verify-citation")
                self.assertIn("24 trial calls remaining", buf.getvalue())

    def test_21_cli_dispatch_all_six_subcommands_and_json_flag(self) -> None:
        captured = {}

        def fake_get(self_client, endpoint, params):
            captured["endpoint"] = endpoint
            captured["params"] = params
            return {"ok": True}, {"preview": True, "ok": True}

        with patch.object(cv.SciCitationClient, "get", fake_get):
            for argv, expected_ep, expected_params in [
                (["verify", "10.1038/nature14539", "--json"], "verify-citation", {"doi": "10.1038/nature14539"}),
                (["search", "attention is all you need", "--from-year", "2017", "--open-access"], "paper-search", {"query": "attention is all you need", "sort": "cited_by_count", "fromYear": 2017, "openAccessOnly": True}),
                (["author", "Yoshua Bengio", "--limit", "3"], "author-profile", {"query": "Yoshua Bengio", "limit": 3}),
                (["pubmed", "semaglutide", "--sort", "relevance"], "pubmed-clinical", {"query": "semaglutide", "sort": "relevance"}),
                (["arxiv", "cs.AI", "--limit", "5"], "arxiv-radar", {"category": "cs.AI", "limit": 5}),
                (["frontier", "GLP-1 receptor agonist"], "topic-frontier", {"topic": "GLP-1 receptor agonist"}),
            ]:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cv.main(argv)
                self.assertEqual(rc, 0)
                self.assertEqual(captured["endpoint"], expected_ep)
                self.assertEqual(captured["params"], expected_params)
                if "--json" in argv:
                    self.assertTrue(json.loads(buf.getvalue())["ok"])

    def test_22_cli_returns_nonzero_on_runtime_error_and_missing_command(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc_missing = cv.main([])
        self.assertEqual(rc_missing, 2)

        with patch.object(cv.SciCitationClient, "get", side_effect=RuntimeError("HTTP 502 upstream")):
            err_buf2 = io.StringIO()
            with redirect_stderr(err_buf2):
                rc_err = cv.main(["verify", "10.1038/nature14539"])
        self.assertEqual(rc_err, 1)
        self.assertIn("HTTP 502 upstream", err_buf2.getvalue())


if __name__ == "__main__":
    unittest.main()
