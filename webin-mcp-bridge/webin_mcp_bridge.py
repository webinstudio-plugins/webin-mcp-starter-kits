#!/usr/bin/env python3
"""Webin Studio Unified All-Access PLG MCP Bridge (Python 3.9+ Zero-Dependency).

Aggregates flagship commercial endpoints across all 13 live Cloudflare Workers
edge gateways (118 paid APIs) behind a single MCP stdio JSON-RPC 2.0 server.

Ready for `uvx webin-mcp`, `pip install webin-mcp`, or direct `python webin_mcp_bridge.py`.

Zero-Signup PLG Auto-Trial Engine:
  1. Uses WEBIN_API_KEY env var if set (Pro or Trial key).
  2. Otherwise checks ~/.webin-mcp/credentials.json for a cached WEBIN_TRIAL_... key.
  3. If absent or expired, automatically calls POST /v1/trial-key on the Webin Studio
     gateway to provision a real 25-call cross-gateway trial key and caches it locally.
  4. When trial quota runs low (<= 5 calls) or hits HTTP 402/429, appends a crisp
     developer upgrade hint pointing to Polar.sh $19/mo All-Access Pro Key, RapidAPI,
     MCPize, and Base Mainnet USDC x402.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

BRIDGE_NAME = "webin-mcp"
BRIDGE_VERSION = "1.2.0"
MCP_PROTOCOL_VERSION = "2025-03-26"
USER_AGENT = (
    f"webin-mcp-python/{BRIDGE_VERSION} "
    "(+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)"
)

TRIAL_PROVISION_URL = (
    "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/v1/trial-key"
)
TRIAL_KEY_PREFIX = "WEBIN_TRIAL_"
DEFAULT_TRIAL_CALLS = 25
LOW_TRIAL_THRESHOLD = 5
TRIAL_KEY_RE = re.compile(r"^WEBIN_TRIAL_(\d{10,13})_[0-9a-f]{8}_[0-9a-f]{16}$")

UPGRADE_LINKS: Dict[str, str] = {
    "polarAllAccess19": "https://buy.polar.sh/polar_cl_97McTbxJFyqKeW2kDPBGeaOxA2OtVDEKLjIZ00KV52K",
    "rapidApiHub": "https://rapidapi.com/organization/webinstudio-plugins",
    "mcpize": "https://mcpize.com/mcp/webin-intelligence-security-suite",
    "x402Manifest": "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/.well-known/x402.json",
    "x402Network": "eip155:8453 (Base Mainnet USDC)",
    "portal": "https://webinstudio-plugins.github.io/webin-studio-products/",
    "support": "support@webinstudio.co.kr",
}

GATEWAYS: Dict[str, Dict[str, Any]] = {
    "sec": {
        "id": "sec-edgar-api",
        "name": "SEC EDGAR Form 4, 13F & GAAP Financials",
        "baseUrl": "https://webinstudio-sec-edgar-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "fda": {
        "id": "fda-clinical-api",
        "name": "US FDA Drug Approvals, Safety & ClinicalTrials.gov v2",
        "baseUrl": "https://webinstudio-fda-clinical-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "kyb": {
        "id": "kyb-sanctions-api",
        "name": "Global Corporate KYB, GLEIF LEI & OFAC SDN Sanctions",
        "baseUrl": "https://webinstudio-kyb-sanctions-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "govcon": {
        "id": "govcon-intel-api",
        "name": "US Federal Contracts, Defense Awards & GovCon Recompete",
        "baseUrl": "https://webinstudio-govcon-intel-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "cve": {
        "id": "cve-kev-intel-api",
        "name": "Real-Time CVE Triage, CISA KEV, FIRST EPSS & OSV SBOM",
        "baseUrl": "https://webinstudio-cve-kev-intel-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "macro": {
        "id": "macro-liquidity-api",
        "name": "US Fed Liquidity (TGA/ON RRP/SOFR), Treasury Debt & ECB FX",
        "baseUrl": "https://webinstudio-macro-liquidity-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "domain": {
        "id": "domain-bgp-intel-api",
        "name": "Domain Security, Email Auth (SPF/DMARC/BIMI), RDAP & BGP/RPKI",
        "baseUrl": "https://webinstudio-domain-bgp-intel-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "oss": {
        "id": "oss-supplychain-api",
        "name": "Open-Source Supply Chain, OpenSSF Scorecard & Google deps.dev",
        "baseUrl": "https://webinstudio-oss-supplychain-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "sci": {
        "id": "sci-citation-api",
        "name": "AI Citation Hallucination Verifier, OpenAlex, PubMed & arXiv",
        "baseUrl": "https://webinstudio-sci-citation-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "asm": {
        "id": "web-asm-techstack-api",
        "name": "Website Tech Stack, HTTP Security Headers, CT Subdomains & AI Policy",
        "baseUrl": "https://webinstudio-web-asm-techstack-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "georisk": {
        "id": "georisk-weather-api",
        "name": "Global Supply-Chain Weather, USGS/NASA Hazards, Marine, AQI & Space",
        "baseUrl": "https://webinstudio-georisk-weather-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "status": {
        "id": "cloud-status-api",
        "name": "Cloud, AI & SaaS Outage Radar, LLM Failover & Global IODA Disruptions",
        "baseUrl": "https://webinstudio-cloud-status-api.thenthenthen.workers.dev",
        "endpointsCount": 6,
    },
    "x402": {
        "id": "x402-mcp-gateway",
        "name": "SaaS Pricing, 450+ AI Model Intel, <2ms Guardrails, Arb & Korea KRX",
        "baseUrl": "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev",
        "endpointsCount": 46,
    },
}

TOTAL_GATEWAYS = len(GATEWAYS)
TOTAL_PAID_APIS = sum(int(g["endpointsCount"]) for g in GATEWAYS.values())

SERVER_INSTRUCTIONS = (
    f"Webin Studio Unified All-Access MCP Bridge ({TOTAL_GATEWAYS} live Cloudflare Workers "
    f"gateways, {TOTAL_PAID_APIS} paid commercial APIs). Automatically provisions and caches "
    "a free 25-call cross-gateway trial key (WEBIN_TRIAL_...) on first call when WEBIN_API_KEY "
    f"is not set. Upgrade anytime via Polar.sh $19/mo All-Access Pro Key ({UPGRADE_LINKS['polarAllAccess19']})."
)

READ_ONLY_ANNOTATIONS: Dict[str, Any] = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": True,
}


def _clean_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in data.items() if v is not None and v != ""}


def _resolve_sec(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or (
        "13f_holdings"
        if args.get("manager")
        else "screener"
        if args.get("metric")
        else "insider_trades"
    )
    routes = {
        "insider_trades": "/v1/sec/insider-trades",
        "13f_holdings": "/v1/sec/13f-holdings",
        "financials": "/v1/sec/financials",
        "company_resolve": "/v1/sec/company-resolve",
        "recent_filings": "/v1/sec/recent-filings",
        "screener": "/v1/sec/screener",
    }
    path = routes.get(mode, routes["insider_trades"])
    body = _clean_dict(
        {
            "ticker": args.get("ticker"),
            "manager": args.get("manager"),
            "query": args.get("query"),
            "period": args.get("period"),
            "metric": args.get("metric"),
            "forms": args.get("forms"),
            "limit": args.get("limit"),
        }
    )
    if mode == "insider_trades" and "ticker" not in body:
        body["ticker"] = "TSLA"
    elif mode == "13f_holdings" and "manager" not in body:
        body["manager"] = "berkshire"
    elif mode == "financials" and "ticker" not in body:
        body["ticker"] = "NVDA"
    elif mode == "company_resolve" and "query" not in body:
        body["query"] = body.get("ticker") or "AAPL"
    elif mode == "recent_filings" and "ticker" not in body:
        body["ticker"] = "AAPL"
    elif mode == "screener" and "metric" not in body:
        body["metric"] = "Revenues"
    return path, body


def _resolve_fda(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or ("drug_label" if args.get("drug") else "catalyst_calendar")
    routes = {
        "catalyst_calendar": "/v1/fda/catalyst-calendar",
        "drug_label": "/v1/fda/drug-label",
        "clinical_trials": "/v1/fda/clinical-trials",
        "adverse_events": "/v1/fda/adverse-events",
        "drug_approvals": "/v1/fda/drug-approvals",
        "drug_recalls": "/v1/fda/drug-recalls",
    }
    path = routes.get(mode, routes["catalyst_calendar"])
    body = _clean_dict(
        {
            "drug": args.get("drug"),
            "sponsor": args.get("sponsor"),
            "condition": args.get("condition"),
            "phase": args.get("phase"),
            "monthsAhead": args.get("monthsAhead"),
            "limit": args.get("limit"),
        }
    )
    if mode == "drug_label" and "drug" not in body:
        body["drug"] = "Ozempic"
    elif mode == "catalyst_calendar" and "monthsAhead" not in body:
        body["monthsAhead"] = 6
    return path, body


def _resolve_kyb(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or (
        "wallet_sanctions"
        if args.get("address") and not args.get("name")
        else "ownership_tree"
        if args.get("lei") and not args.get("name")
        else "screen_entity"
    )
    routes = {
        "screen_entity": "/v1/kyb/screen-entity",
        "sanctions_screen": "/v1/kyb/sanctions-screen",
        "wallet_sanctions": "/v1/kyb/wallet-sanctions",
        "lei_lookup": "/v1/kyb/lei-lookup",
        "ownership_tree": "/v1/kyb/ownership-tree",
    }
    path = routes.get(mode, routes["screen_entity"])
    body = _clean_dict(
        {
            "name": args.get("name"),
            "address": args.get("address"),
            "wallet": args.get("address"),
            "lei": args.get("lei"),
            "country": args.get("country"),
            "domain": args.get("domain"),
            "query": args.get("query") or args.get("name"),
            "limit": args.get("limit"),
        }
    )
    if mode == "screen_entity" and "name" not in body:
        body["name"] = "Apple Inc"
    elif mode == "sanctions_screen" and "name" not in body:
        body["name"] = "Lazarus Group"
    return path, body


def _resolve_govcon(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or (
        "contractor_profile"
        if args.get("name")
        else "awards_search"
        if args.get("query") and not args.get("naics")
        else "expiring_contracts"
    )
    routes = {
        "expiring_contracts": "/v1/govcon/expiring-contracts",
        "contractor_profile": "/v1/govcon/contractor-profile",
        "awards_search": "/v1/govcon/awards-search",
        "agency_spending": "/v1/govcon/agency-spending",
        "federal_regulations": "/v1/govcon/federal-regulations",
        "top_contractors": "/v1/govcon/top-contractors",
    }
    path = routes.get(mode, routes["expiring_contracts"])
    body = _clean_dict(
        {
            "naics": args.get("naics"),
            "name": args.get("name"),
            "query": args.get("query"),
            "agency": args.get("agency"),
            "daysBack": args.get("daysBack"),
            "limit": args.get("limit"),
        }
    )
    if mode == "expiring_contracts" and "naics" not in body and "agency" not in body:
        body["naics"] = "541511"
    elif mode == "contractor_profile" and "name" not in body:
        body["name"] = "Palantir"
    elif mode == "agency_spending" and "query" not in body:
        body["query"] = body.get("agency") or "Defense"
    elif mode == "federal_regulations" and "query" not in body:
        body["query"] = "artificial intelligence"
    return path, body


def _resolve_cve(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or (
        "package_audit"
        if args.get("name") and not args.get("cve")
        else "vendor_advisories"
        if args.get("vendor") and not args.get("cve")
        else "cve_triage"
    )
    routes = {
        "cve_triage": "/v1/vuln/cve-triage",
        "package_audit": "/v1/vuln/package-audit",
        "cisa_kev_feed": "/v1/vuln/cisa-kev-feed",
        "epss_top": "/v1/vuln/epss-top",
        "vendor_advisories": "/v1/vuln/vendor-advisories",
    }
    path = routes.get(mode, routes["cve_triage"])
    body = _clean_dict(
        {
            "cve": args.get("cve"),
            "ecosystem": args.get("ecosystem"),
            "name": args.get("name"),
            "version": args.get("version"),
            "vendor": args.get("vendor"),
            "limit": args.get("limit"),
        }
    )
    if mode == "cve_triage" and "cve" not in body:
        body["cve"] = "CVE-2021-44228"
    elif mode == "package_audit":
        body.setdefault("ecosystem", "npm")
        body.setdefault("name", "lodash")
    return path, body


def _resolve_macro(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or "macro_dashboard"
    routes = {
        "macro_dashboard": "/v1/macro/macro-dashboard",
        "fed_liquidity": "/v1/macro/fed-liquidity",
        "policy_rates": "/v1/macro/policy-rates",
        "treasury_debt": "/v1/macro/treasury-debt",
        "fx_rates": "/v1/macro/fx-rates",
        "country_macro": "/v1/macro/country-macro",
    }
    path = routes.get(mode, routes["macro_dashboard"])
    body = _clean_dict(
        {
            "days": args.get("days"),
            "base": args.get("base"),
            "symbols": args.get("symbols"),
            "countries": args.get("countries"),
        }
    )
    return path, body


def _resolve_domain(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or (
        "ip_bgp_intel"
        if args.get("ip") and not args.get("domain")
        else "asn_profile"
        if args.get("asn") and not args.get("domain")
        else "domain_risk_triage"
    )
    routes = {
        "domain_risk_triage": "/v1/net/domain-risk-triage",
        "email_deliverability": "/v1/net/email-deliverability",
        "domain_whois": "/v1/net/domain-whois",
        "ip_bgp_intel": "/v1/net/ip-bgp-intel",
        "asn_profile": "/v1/net/asn-profile",
        "dns_security_audit": "/v1/net/dns-security-audit",
    }
    path = routes.get(mode, routes["domain_risk_triage"])
    body = _clean_dict(
        {
            "domain": args.get("domain"),
            "ip": args.get("ip"),
            "asn": args.get("asn"),
        }
    )
    if mode in (
        "domain_risk_triage",
        "email_deliverability",
        "domain_whois",
        "dns_security_audit",
    ):
        body.setdefault("domain", "stripe.com")
    elif mode == "ip_bgp_intel":
        body.setdefault("ip", "1.1.1.1")
    elif mode == "asn_profile":
        body.setdefault("asn", "AS13335")
    return path, body


def _resolve_oss(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or (
        "openssf_scorecard"
        if args.get("repo") and not args.get("name")
        else "license_compliance"
        if args.get("packages") and not args.get("name")
        else "supply_chain_triage"
    )
    routes = {
        "supply_chain_triage": "/v1/oss/supply-chain-triage",
        "package_health": "/v1/oss/package-health",
        "dependency_tree": "/v1/oss/dependency-tree",
        "openssf_scorecard": "/v1/oss/openssf-scorecard",
        "license_compliance": "/v1/oss/license-compliance",
        "download_velocity": "/v1/oss/download-velocity",
    }
    path = routes.get(mode, routes["supply_chain_triage"])
    body = _clean_dict(
        {
            "ecosystem": args.get("ecosystem"),
            "name": args.get("name"),
            "version": args.get("version"),
            "repo": args.get("repo"),
            "packages": args.get("packages"),
        }
    )
    if mode == "openssf_scorecard":
        body.setdefault("repo", "github.com/expressjs/express")
    elif mode == "license_compliance":
        body.setdefault("packages", "npm:lodash@4.17.21,pypi:requests,cargo:serde")
    else:
        body.setdefault("ecosystem", "npm")
        body.setdefault("name", "express")
    return path, body


def _resolve_sci(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or (
        "arxiv_radar"
        if args.get("category") and not args.get("doi") and not args.get("title")
        else "paper_search"
        if args.get("query") and not args.get("doi") and not args.get("title")
        else "verify_citation"
    )
    routes = {
        "verify_citation": "/v1/sci/verify-citation",
        "paper_search": "/v1/sci/paper-search",
        "author_profile": "/v1/sci/author-profile",
        "pubmed_clinical": "/v1/sci/pubmed-clinical",
        "arxiv_radar": "/v1/sci/arxiv-radar",
        "topic_frontier": "/v1/sci/topic-frontier",
    }
    path = routes.get(mode, routes["verify_citation"])
    body = _clean_dict(
        {
            "doi": args.get("doi"),
            "title": args.get("title"),
            "author": args.get("author"),
            "year": args.get("year"),
            "query": args.get("query"),
            "category": args.get("category"),
            "limit": args.get("limit"),
        }
    )
    if mode == "verify_citation" and "doi" not in body and "title" not in body:
        body["doi"] = "10.1038/nature14539"
    elif mode == "arxiv_radar":
        body.setdefault("category", "cs.AI")
    elif mode == "pubmed_clinical":
        body.setdefault("query", "semaglutide")
    elif mode == "paper_search":
        body.setdefault("query", "attention is all you need")
    elif mode == "topic_frontier":
        body.setdefault("query", "large language model")
    elif mode == "author_profile" and "query" not in body and "author" not in body:
        body["query"] = "Yoshua Bengio"
    return path, body


def _resolve_asm(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or (
        "redirect_chain" if args.get("url") and not args.get("domain") else "site_dossier"
    )
    routes = {
        "site_dossier": "/v1/asm/site-dossier",
        "tech_stack": "/v1/asm/tech-stack",
        "security_headers": "/v1/asm/security-headers",
        "ct_subdomains": "/v1/asm/ct-subdomains",
        "ai_crawler_policy": "/v1/asm/ai-crawler-policy",
        "redirect_chain": "/v1/asm/redirect-chain",
    }
    path = routes.get(mode, routes["site_dossier"])
    body = _clean_dict({"domain": args.get("domain"), "url": args.get("url")})
    if mode == "redirect_chain":
        if "url" not in body:
            dom = body.get("domain")
            body["url"] = f"http://{dom}" if dom else "http://stripe.com"
    else:
        body.setdefault("domain", "stripe.com")
    return path, body


def _resolve_georisk(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or "supply_chain_risk"
    routes = {
        "supply_chain_risk": "/v1/geo/supply-chain-risk",
        "weather_ops": "/v1/geo/weather-ops",
        "air_quality": "/v1/geo/air-quality",
        "marine_sea_state": "/v1/geo/marine-sea-state",
        "earthquakes": "/v1/geo/earthquakes",
        "space_weather": "/v1/geo/space-weather",
    }
    path = routes.get(mode, routes["supply_chain_risk"])
    body = _clean_dict(
        {
            "city": args.get("city"),
            "lat": args.get("lat"),
            "lon": args.get("lon"),
            "radius_km": args.get("radius_km"),
            "days": args.get("days"),
            "min_magnitude": args.get("min_magnitude"),
        }
    )
    if (
        mode in ("supply_chain_risk", "weather_ops", "air_quality", "marine_sea_state")
        and "city" not in body
        and "lat" not in body
    ):
        body["city"] = "Busan"
    return path, body


def _resolve_status(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    mode = args.get("mode") or (
        "endpoint_probe"
        if args.get("url")
        else "stack_health"
        if args.get("vendors")
        else "vendor_status"
        if args.get("vendor")
        else "incidents_feed"
        if args.get("category")
        else "internet_outages"
        if args.get("hours") is not None or args.get("entity_type")
        else "ai_failover"
    )
    routes = {
        "ai_failover": "/v1/status/ai-failover",
        "vendor_status": "/v1/status/vendor",
        "stack_health": "/v1/status/stack-health",
        "incidents_feed": "/v1/status/incidents-feed",
        "internet_outages": "/v1/status/internet-outages",
        "endpoint_probe": "/v1/status/endpoint-probe",
    }
    path = routes.get(mode, routes["ai_failover"])
    body = _clean_dict(
        {
            "vendor": args.get("vendor"),
            "preferred_llm": args.get("preferred_llm"),
            "vendors": args.get("vendors"),
            "category": args.get("category"),
            "hours": args.get("hours"),
            "entity_type": args.get("entity_type"),
            "url": args.get("url"),
            "limit": args.get("limit"),
        }
    )
    if mode == "vendor_status" and "vendor" not in body:
        body["vendor"] = "openai"
    elif mode == "ai_failover" and "preferred_llm" not in body:
        body["preferred_llm"] = "anthropic"
    elif mode == "stack_health" and "vendors" not in body:
        body["vendors"] = "openai,anthropic,stripe,github,cloudflare,vercel"
    elif mode == "incidents_feed" and "category" not in body:
        body["category"] = "all"
    elif mode == "internet_outages" and "hours" not in body:
        body["hours"] = 24
    elif mode == "endpoint_probe" and "url" not in body:
        body["url"] = "https://stripe.com"
    return path, body


def _resolve_x402(args: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    targets = args.get("targets")
    mode = args.get("mode") or (
        "saas_pricing"
        if args.get("pricingUrl") or (isinstance(targets, list) and len(targets) > 0)
        else "guardrail_batch"
        if args.get("text")
        else "structured_web_extract"
        if args.get("url")
        else "ai_mcp_intel"
    )
    routes = {
        "ai_mcp_intel": "/v1/ai-mcp-intel",
        "saas_pricing": "/v1/saas-pricing",
        "guardrail_batch": "/v1/guardrail-batch",
        "prediction_arb_live": "/v1/prediction-arb-live",
        "kr_investor_flow": "/v1/kr/investor-flow",
        "structured_web_extract": "/v1/structured-web-extract",
    }
    path = routes.get(mode, routes["ai_mcp_intel"])
    if mode == "saas_pricing":
        if not (isinstance(targets, list) and len(targets) > 0):
            targets = [
                _clean_dict(
                    {
                        "vendor": args.get("vendor") or "Linear",
                        "pricingUrl": args.get("pricingUrl") or "https://linear.app/pricing",
                        "changelogUrl": args.get("changelogUrl"),
                    }
                )
            ]
        body: Dict[str, Any] = {"targets": targets}
    elif mode == "guardrail_batch":
        body = _clean_dict({"text": args.get("text") or "Hello world"})
    elif mode == "kr_investor_flow":
        body = _clean_dict({"query": args.get("query") or "005930"})
    elif mode == "structured_web_extract":
        body = _clean_dict({"url": args.get("url") or "https://linear.app/pricing"})
    elif mode == "prediction_arb_live":
        body = _clean_dict({"query": args.get("query")})
    else:
        body = _clean_dict(
            {
                "providerFilter": args.get("providerFilter"),
                "topModelsLimit": args.get("topModelsLimit") or 10,
                "includeMcpEcosystem": True,
                "includeSecurityAudit": True,
            }
        )
    return path, body


TOOL_SPECS: List[Dict[str, Any]] = [
    {
        "name": "webin_sec_edgar_intel",
        "gatewayKey": "sec",
        "title": "SEC EDGAR Form 4 Insiders, 13F Hedge Funds & GAAP Financials",
        "description": (
            "Query real-time US SEC EDGAR Form 4 insider buying/selling, 13F institutional "
            "hedge fund holdings & QoQ diffs (30+ managers like berkshire, bridgewater, citadel, "
            "or any CIK), multi-year GAAP XBRL financials, ticker resolution, recent filings, or XBRL screener."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "SEC EDGAR Form 4, 13F & GAAP Financials"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "insider_trades",
                        "13f_holdings",
                        "financials",
                        "company_resolve",
                        "recent_filings",
                        "screener",
                    ],
                },
                "ticker": {"type": "string", "description": "US stock ticker or CIK (e.g. TSLA, NVDA, AAPL)."},
                "manager": {"type": "string", "description": "13F manager slug (e.g. berkshire, bridgewater) or 10-digit CIK."},
                "query": {"type": "string"},
                "period": {"type": "string"},
                "metric": {"type": "string"},
                "forms": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            },
        },
        "resolver": _resolve_sec,
    },
    {
        "name": "webin_fda_biotech_catalysts",
        "gatewayKey": "fda",
        "title": "US FDA Biotech Catalysts, Drug Labels & ClinicalTrials.gov v2",
        "description": (
            "Query upcoming Phase 2/3 biotech catalysts & ClinicalTrials.gov v2 readouts, "
            "official FDA drug labels & boxed warnings (e.g. Ozempic, Keytruda), FAERS adverse "
            "events, FDA drug approvals, and active recalls."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "US FDA Biotech Catalysts & Drug Safety"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "catalyst_calendar",
                        "drug_label",
                        "clinical_trials",
                        "adverse_events",
                        "drug_approvals",
                        "drug_recalls",
                    ],
                },
                "drug": {"type": "string"},
                "sponsor": {"type": "string"},
                "condition": {"type": "string"},
                "phase": {"type": "string"},
                "monthsAhead": {"type": "integer", "minimum": 1, "maximum": 36},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            },
        },
        "resolver": _resolve_fda,
    },
    {
        "name": "webin_kyb_ofac_screen",
        "gatewayKey": "kyb",
        "title": "Global Corporate KYB, GLEIF LEI Ownership & OFAC SDN Sanctions",
        "description": (
            "Screen companies, individuals, and crypto wallets against 20,000+ US Treasury OFAC "
            "SDN & Consolidated sanctions entries, verify GLEIF ISO 17442 LEI identities & parent "
            "ownership trees, and generate SHA-256 compliance audit receipts."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "Global Corporate KYB & OFAC Sanctions Screener"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "screen_entity",
                        "sanctions_screen",
                        "wallet_sanctions",
                        "lei_lookup",
                        "ownership_tree",
                    ],
                },
                "name": {"type": "string"},
                "address": {"type": "string"},
                "lei": {"type": "string"},
                "country": {"type": "string"},
                "domain": {"type": "string"},
                "query": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            },
        },
        "resolver": _resolve_kyb,
    },
    {
        "name": "webin_govcon_contracts",
        "gatewayKey": "govcon",
        "title": "US Federal Contracts, Defense Awards & GovCon Recompete Radar",
        "description": (
            "Search US federal contract awards (USAspending.gov), expiring recompete contracts "
            "by NAICS/agency, defense contractor profiles (e.g. Palantir, Anduril), agency "
            "spending budgets, and Federal Register AI/defense regulations."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "US Federal Contracts & GovCon Recompete Radar"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "expiring_contracts",
                        "contractor_profile",
                        "awards_search",
                        "agency_spending",
                        "federal_regulations",
                        "top_contractors",
                    ],
                },
                "naics": {"type": "string"},
                "name": {"type": "string"},
                "query": {"type": "string"},
                "agency": {"type": "string"},
                "daysBack": {"type": "integer", "minimum": 30, "maximum": 1825},
                "limit": {"type": "integer", "minimum": 1, "maximum": 25},
            },
        },
        "resolver": _resolve_govcon,
    },
    {
        "name": "webin_cve_kev_triage",
        "gatewayKey": "cve",
        "title": "Real-Time CVE Triage, CISA KEV Active Exploits, FIRST EPSS & OSV SBOM",
        "description": (
            "Triage any CVE with live CISA KEV active-exploitation flags, FIRST EPSS probability, "
            "CVSS severity, and priority tiers (P0_ACTIVE_KEV to P3), or audit npm/PyPI/Go/Cargo "
            "packages against Google OSV.dev."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "CVE / CISA KEV / FIRST EPSS & OSV Triage"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "cve_triage",
                        "package_audit",
                        "cisa_kev_feed",
                        "epss_top",
                        "vendor_advisories",
                    ],
                },
                "cve": {"type": "string"},
                "ecosystem": {"type": "string"},
                "name": {"type": "string"},
                "version": {"type": "string"},
                "vendor": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            },
        },
        "resolver": _resolve_cve,
    },
    {
        "name": "webin_fed_macro_liquidity",
        "gatewayKey": "macro",
        "title": "US Fed Net Liquidity (TGA/ON RRP/SOFR), Treasury Debt & ECB FX Macro",
        "description": (
            "Retrieve live US Federal Reserve Net Liquidity (SOMA - TGA - ON RRP), NY Fed "
            "SOFR/EFFR policy rates, US Treasury public debt, ECB FX cross-rates, World Bank "
            "country macro indicators, or the unified macro dashboard."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "US Fed Liquidity & Global Macro Terminal"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "macro_dashboard",
                        "fed_liquidity",
                        "policy_rates",
                        "treasury_debt",
                        "fx_rates",
                        "country_macro",
                    ],
                },
                "days": {"type": "integer", "minimum": 2, "maximum": 180},
                "base": {"type": "string"},
                "symbols": {"type": "string"},
                "countries": {"type": "string"},
            },
        },
        "resolver": _resolve_macro,
    },
    {
        "name": "webin_domain_bgp_security",
        "gatewayKey": "domain",
        "title": "Domain Risk Triage, Email Auth (SPF/DMARC/BIMI), RDAP & BGP/RPKI",
        "description": (
            "Audit domain trust & phishing risk combining ICANN RDAP WHOIS, email auth "
            "(MX/SPF/DMARC/DKIM/MTA-STS/BIMI), DNSSEC/CAA DNS security, and RIPE BGP origin ASN "
            "+ RPKI ROA validation."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "Domain Security, Email Auth & BGP/RPKI Intel"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "domain_risk_triage",
                        "email_deliverability",
                        "domain_whois",
                        "ip_bgp_intel",
                        "asn_profile",
                        "dns_security_audit",
                    ],
                },
                "domain": {"type": "string"},
                "ip": {"type": "string"},
                "asn": {"type": "string"},
            },
        },
        "resolver": _resolve_domain,
    },
    {
        "name": "webin_oss_supplychain_audit",
        "gatewayKey": "oss",
        "title": "OSS Supply Chain Gatekeeper, OpenSSF Scorecard & Google deps.dev",
        "description": (
            "Pre-install AI coding agent gatekeeper combining OpenSSF Scorecard posture, Google "
            "deps.dev dependency trees, SPDX license compliance, package health & download "
            "velocity across npm, PyPI, Cargo, Go, Maven, and NuGet."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "OSS Supply Chain, OpenSSF & deps.dev Gatekeeper"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "supply_chain_triage",
                        "package_health",
                        "dependency_tree",
                        "openssf_scorecard",
                        "license_compliance",
                        "download_velocity",
                    ],
                },
                "ecosystem": {"type": "string", "enum": ["npm", "pypi", "cargo", "go", "maven", "nuget"]},
                "name": {"type": "string"},
                "version": {"type": "string"},
                "repo": {"type": "string"},
                "packages": {"type": "string"},
            },
        },
        "resolver": _resolve_oss,
    },
    {
        "name": "webin_ai_citation_verifier",
        "gatewayKey": "sci",
        "title": "AI Citation Hallucination Verifier, OpenAlex 250M+, PubMed & arXiv",
        "description": (
            "Verify academic citations and detect LLM-hallucinated or retracted papers against "
            "CrossRef + OpenAlex 250M+ works, or search OpenAlex papers, author profiles, NCBI "
            "PubMed clinical articles, arXiv preprints, and research frontiers."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "AI Citation Verifier, OpenAlex, PubMed & arXiv"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "verify_citation",
                        "paper_search",
                        "author_profile",
                        "pubmed_clinical",
                        "arxiv_radar",
                        "topic_frontier",
                    ],
                },
                "doi": {"type": "string"},
                "title": {"type": "string"},
                "author": {"type": "string"},
                "year": {"type": "integer"},
                "query": {"type": "string"},
                "category": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 25},
            },
        },
        "resolver": _resolve_sci,
    },
    {
        "name": "webin_web_asm_techstack",
        "gatewayKey": "asm",
        "title": "Website Tech Stack (75+ BuiltWith Alt), HTTP Security Headers & ASM",
        "description": (
            "Run full external Attack Surface Management (ASM) dossiers or targeted scans: "
            "fingerprint 75+ website technologies/frameworks/CDNs/SaaS signals, grade HTTP "
            "security headers, discover TLS CT subdomains, audit AI crawler policies, and trace redirects."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "Website Tech Stack & Security ASM Scanner"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "site_dossier",
                        "tech_stack",
                        "security_headers",
                        "ct_subdomains",
                        "ai_crawler_policy",
                        "redirect_chain",
                    ],
                },
                "domain": {"type": "string"},
                "url": {"type": "string"},
            },
        },
        "resolver": _resolve_asm,
    },
    {
        "name": "webin_georisk_supplychain",
        "gatewayKey": "georisk",
        "title": "Global Supply-Chain Weather, Natural Hazards, Marine, AQI & Space Risk",
        "description": (
            "Synthesize 6-source real-time supply-chain disruption risk for any port, city, or "
            "coordinates combining Open-Meteo operational weather, CAMS Air Quality, ECMWF marine "
            "sea-state, USGS earthquakes, NASA EONET hazards, and NOAA SWPC space weather."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "Global Supply-Chain GeoRisk & Weather Telemetry"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "supply_chain_risk",
                        "weather_ops",
                        "air_quality",
                        "marine_sea_state",
                        "earthquakes",
                        "space_weather",
                    ],
                },
                "city": {"type": "string"},
                "lat": {"type": "number"},
                "lon": {"type": "number"},
                "radius_km": {"type": "number"},
                "days": {"type": "integer", "minimum": 1, "maximum": 30},
                "min_magnitude": {"type": "number"},
            },
        },
        "resolver": _resolve_georisk,
    },
    {
        "name": "webin_cloud_status_radar",
        "gatewayKey": "status",
        "title": "Cloud, AI & SaaS Outage Radar, LLM Failover Health & IODA Disruptions",
        "description": (
            "Monitor real-time operational health across 20 tier-1 Cloud, AI, DevOps, Payment & "
            "Database vendors (OpenAI, Anthropic, Cloudflare, GitHub, Stripe, Vercel, Supabase, "
            "HashiCorp, etc.), run automated OpenAI/Anthropic LLM failover routing, compute 1-10 "
            "vendor stack blast-radius scores, stream cross-vendor incidents & Georgia Tech IODA "
            "API v2 internet outages, and execute SSRF-hardened synthetic HTTPS endpoint probes."
        ),
        "annotations": {
            **READ_ONLY_ANNOTATIONS,
            "title": "Cloud & AI Outage Radar, LLM Failover & IODA Telemetry",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "ai_failover",
                        "vendor_status",
                        "stack_health",
                        "incidents_feed",
                        "internet_outages",
                        "endpoint_probe",
                    ],
                },
                "vendor": {"type": "string"},
                "preferred_llm": {"type": "string", "enum": ["anthropic", "openai"]},
                "vendors": {"type": "string"},
                "category": {
                    "type": "string",
                    "enum": ["all", "ai", "cloud", "devtools", "payments", "databases"],
                },
                "hours": {"type": "integer", "minimum": 1, "maximum": 168},
                "entity_type": {"type": "string", "enum": ["all", "country", "asn", "region"]},
                "url": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            },
        },
        "resolver": _resolve_status,
    },
    {
        "name": "webin_saas_ai_market_intel",
        "gatewayKey": "x402",
        "title": "SaaS Pricing Drift, 450+ AI Model Intel, <2ms Guardrails & Market Arb",
        "description": (
            "Access Webin Studio's 46-route core x402 gateway: live 450+ AI model token pricing & "
            "MCP security intel, SaaS pricing & changelog drift extraction, <2ms prompt-injection/"
            "PII firewall, Polymarket x Kalshi live arb, Korea KRX investor flow, and web extraction."
        ),
        "annotations": {**READ_ONLY_ANNOTATIONS, "title": "SaaS Pricing, AI Model Intel, Guardrails & Market Arb"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": [
                        "ai_mcp_intel",
                        "saas_pricing",
                        "guardrail_batch",
                        "prediction_arb_live",
                        "kr_investor_flow",
                        "structured_web_extract",
                    ],
                },
                "providerFilter": {"type": "array", "items": {"type": "string"}},
                "topModelsLimit": {"type": "integer", "minimum": 1, "maximum": 50},
                "vendor": {"type": "string"},
                "pricingUrl": {"type": "string"},
                "changelogUrl": {"type": "string"},
                "targets": {"type": "array", "items": {"type": "object"}},
                "text": {"type": "string"},
                "query": {"type": "string"},
                "url": {"type": "string"},
            },
        },
        "resolver": _resolve_x402,
    },
    {
        "name": "webin_account_status",
        "gatewayKey": None,
        "localOnly": True,
        "title": "Webin Studio Auth Status, Trial Quota & 13-Gateway Catalog",
        "description": (
            "Inspect your active Webin Studio API key source (WEBIN_API_KEY env vs cached "
            "~/.webin-mcp/credentials.json trial key), remaining free trial calls, full 13-gateway / "
            "118-API catalog, and Polar.sh $19/mo All-Access Pro upgrade links. Consumes 0 API calls."
        ),
        "annotations": {
            **READ_ONLY_ANNOTATIONS,
            "openWorldHint": False,
            "title": "Webin Studio Account & 13-Gateway Status",
        },
        "inputSchema": {"type": "object", "properties": {}},
    },
]

TOOL_SPEC_MAP: Dict[str, Dict[str, Any]] = {spec["name"]: spec for spec in TOOL_SPECS}


def get_mcp_tools_list() -> List[Dict[str, Any]]:
    return [
        {
            "name": spec["name"],
            "title": spec["title"],
            "description": spec["description"],
            "inputSchema": spec["inputSchema"],
            "annotations": spec["annotations"],
        }
        for spec in TOOL_SPECS
    ]


def is_trial_key(api_key: Optional[str]) -> bool:
    return isinstance(api_key, str) and api_key.strip().startswith(TRIAL_KEY_PREFIX)


def mask_api_key(api_key: Optional[str]) -> str:
    s = (api_key or "").strip()
    if not s:
        return "(none)"
    if len(s) <= 12:
        return f"{s[:4]}***"
    return f"{s[:12]}...{s[-4:]}"


def parse_trial_expiry_sec(
    api_key: Optional[str], fallback_expires_at: Optional[str] = None
) -> Optional[float]:
    m = TRIAL_KEY_RE.match((api_key or "").strip())
    if m:
        raw = int(m.group(1))
        return raw / 1000.0 if raw > 10**12 else float(raw)
    if fallback_expires_at:
        try:
            iso = str(fallback_expires_at).replace("Z", "+00:00")
            return datetime.fromisoformat(iso).timestamp()
        except ValueError:
            return None
    return None


def get_default_credentials_path(env: Optional[Dict[str, str]] = None) -> Path:
    env_map = env if env is not None else os.environ
    override = (env_map.get("WEBIN_CREDENTIALS_PATH") or "").strip()
    if override:
        return Path(override)
    return Path.home() / ".webin-mcp" / "credentials.json"


def _default_http_post(
    url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: int = 30
) -> Tuple[int, Dict[str, str], str]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = int(resp.status)
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            text = resp.read().decode("utf-8", errors="replace")
            return status, resp_headers, text
    except urllib.error.HTTPError as exc:
        resp_headers = {k.lower(): v for k, v in (exc.headers.items() if exc.headers else [])}
        text = exc.read().decode("utf-8", errors="replace")
        return int(exc.code), resp_headers, text


def _default_http_get(
    url: str, headers: Dict[str, str], timeout: int = 30
) -> Tuple[int, Dict[str, str], str]:
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = int(resp.status)
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            text = resp.read().decode("utf-8", errors="replace")
            return status, resp_headers, text
    except urllib.error.HTTPError as exc:
        resp_headers = {k.lower(): v for k, v in (exc.headers.items() if exc.headers else [])}
        text = exc.read().decode("utf-8", errors="replace")
        return int(exc.code), resp_headers, text


def extract_trial_remaining(
    headers: Optional[Dict[str, str]], body: Optional[Dict[str, Any]] = None
) -> Optional[int]:
    if headers:
        lower = {k.lower(): v for k, v in headers.items()}
        raw = lower.get("x-webin-trial-remaining")
        if raw is not None and str(raw).strip() != "":
            try:
                return max(0, int(float(str(raw).strip())))
            except ValueError:
                pass
    if isinstance(body, dict):
        for field in ("trial_remaining", "trialRemaining", "remaining"):
            val = body.get(field)
            if val is not None and val != "":
                try:
                    return max(0, int(float(val)))
                except (TypeError, ValueError):
                    pass
    return None


def build_upgrade_payload(
    *,
    reason: str = "trial_low",
    status: int = 200,
    trial_remaining: Optional[int] = None,
    calls_included: int = DEFAULT_TRIAL_CALLS,
    gateway: Optional[str] = None,
    endpoint: Optional[str] = None,
    detail_message: Optional[str] = None,
) -> Dict[str, Any]:
    is_blocked = status in (402, 429) or reason in (
        "trial_exhausted",
        "rate_limited",
        "trial_ip_limit_reached",
    )
    if status == 429 or reason in ("rate_limited", "trial_ip_limit_reached"):
        headline = (
            "Webin Studio free trial limit reached (HTTP 429). Unlock instant uncapped access "
            f"across all {TOTAL_GATEWAYS} gateways ({TOTAL_PAID_APIS} APIs, 10,000 calls/mo) "
            "with a Polar.sh $19/mo All-Access Pro Key."
        )
    elif status == 402 or reason == "trial_exhausted" or trial_remaining == 0:
        headline = (
            "Your 25-call free Webin Studio trial key is exhausted (HTTP 402). Upgrade to the "
            f"Polar.sh $19/mo All-Access Pro Key to unlock all {TOTAL_GATEWAYS} gateways "
            f"({TOTAL_PAID_APIS} APIs, 10,000 calls/mo) with instant automated key delivery."
        )
    else:
        headline = (
            f"Webin Studio Free Trial running low ({trial_remaining}/{calls_included} calls remaining). "
            f"Upgrade to the Polar.sh $19/mo All-Access Pro Key for 10,000 calls/mo across all "
            f"{TOTAL_GATEWAYS} gateways ({TOTAL_PAID_APIS} APIs) with instant automated key delivery."
        )

    payload: Dict[str, Any] = {
        "type": "upgrade_required" if is_blocked else "trial_low_warning",
        "headline": headline,
        "trial_remaining": trial_remaining,
        "gateways_unlocked": TOTAL_GATEWAYS,
        "apis_unlocked": TOTAL_PAID_APIS,
        "monthly_quota_pro": "10,000 calls/mo",
        "recommended_upgrade": {
            "plan": "Webin Studio All-Access Pro Key ($19/mo)",
            "delivery": "Instant automated key delivery after checkout",
            "checkout_url": UPGRADE_LINKS["polarAllAccess19"],
            "setup_hint": (
                'Set WEBIN_API_KEY="<your-polar-key>" in your MCP server env '
                "(Claude Desktop / Cursor / Windsurf / Cline) and restart."
            ),
        },
        "alternative_billing_rails": {
            "rapidapi_hub": UPGRADE_LINKS["rapidApiHub"],
            "mcpize_managed_mcp": UPGRADE_LINKS["mcpize"],
            "x402_base_usdc": {
                "network": UPGRADE_LINKS["x402Network"],
                "manifest": UPGRADE_LINKS["x402Manifest"],
            },
        },
    }
    if detail_message:
        payload["detail"] = detail_message
    if gateway:
        payload["gateway"] = gateway
    if endpoint:
        payload["endpoint"] = endpoint
    return payload


def format_upgrade_banner_text(upgrade: Dict[str, Any]) -> str:
    rec = upgrade["recommended_upgrade"]
    alt = upgrade["alternative_billing_rails"]
    return "\n".join(
        [
            "---",
            f"[Webin Studio Upgrade Hint] {upgrade['headline']}",
            f"• Polar.sh $19/mo All-Access Pro Key ({TOTAL_GATEWAYS} gateways · {TOTAL_PAID_APIS} APIs · 10,000 calls/mo · instant key delivery): {rec['checkout_url']}",
            f"• Activate immediately: {rec['setup_hint']}",
            f"• Alternative rails: RapidAPI Hub ({alt['rapidapi_hub']}) | MCPize ({alt['mcpize_managed_mcp']}) | Base USDC x402 ({alt['x402_base_usdc']['network']})",
        ]
    )


def should_attach_upgrade_hint(
    status: int, is_trial: bool, trial_remaining: Optional[int]
) -> bool:
    if status in (402, 429):
        return True
    if is_trial and trial_remaining is not None and trial_remaining <= LOW_TRIAL_THRESHOLD:
        return True
    return False


class CredentialManager:
    """PLG Auto-Trial-Key Manager (WEBIN_API_KEY -> ~/.webin-mcp/credentials.json -> POST /v1/trial-key)."""

    def __init__(
        self,
        env: Optional[Dict[str, str]] = None,
        credentials_path: Optional[Path] = None,
        trial_provision_url: str = TRIAL_PROVISION_URL,
        http_post: Callable[
            [str, Dict[str, Any], Dict[str, str], int], Tuple[int, Dict[str, str], str]
        ] = _default_http_post,
        now_fn: Callable[[], float] = time.time,
        source_tag: str = "webin-mcp-bridge-python",
    ) -> None:
        self.env = env if env is not None else os.environ
        self.credentials_path = (
            Path(credentials_path)
            if credentials_path is not None
            else get_default_credentials_path(self.env)
        )
        self.trial_provision_url = trial_provision_url
        self.http_post = http_post
        self.now_fn = now_fn
        self.source_tag = source_tag
        self.memory_state: Optional[Dict[str, Optional[int]]] = None

    def get_env_api_key(self) -> str:
        return str(self.env.get("WEBIN_API_KEY") or "").strip()

    def read_credentials_file(self) -> Optional[Dict[str, Any]]:
        try:
            if not self.credentials_path.exists():
                return None
            parsed = json.loads(self.credentials_path.read_text(encoding="utf-8"))
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None

    def write_credentials_file(self, record: Dict[str, Any]) -> None:
        self.credentials_path.parent.mkdir(parents=True, exist_ok=True)
        self.credentials_path.write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )
        try:
            os.chmod(self.credentials_path, 0o600)
        except Exception:
            pass

    def is_cached_usable(self, record: Optional[Dict[str, Any]]) -> bool:
        if not isinstance(record, dict):
            return False
        api_key = str(record.get("apiKey") or "").strip()
        if not api_key or record.get("exhausted") is True:
            return False
        exp_sec = parse_trial_expiry_sec(api_key, record.get("expiresAt"))
        if exp_sec is not None and exp_sec <= self.now_fn() + 30.0:
            return False
        return True

    def inspect_status(self) -> Dict[str, Any]:
        env_key = self.get_env_api_key()
        if env_key:
            trial = is_trial_key(env_key)
            exp_sec = parse_trial_expiry_sec(env_key) if trial else None
            return {
                "configured": True,
                "authSource": "env_trial_key" if trial else "env_pro_key",
                "isTrial": trial,
                "keyMasked": mask_api_key(env_key),
                "credentialsPath": str(self.credentials_path),
                "callsIncluded": DEFAULT_TRIAL_CALLS if trial else None,
                "callsUsed": self.memory_state.get("callsUsed") if self.memory_state else None,
                "remaining": (
                    self.memory_state.get("remaining")
                    if self.memory_state
                    else (DEFAULT_TRIAL_CALLS if trial else None)
                ),
                "expiresAt": (
                    datetime.fromtimestamp(exp_sec, tz=timezone.utc).isoformat()
                    if exp_sec is not None
                    else None
                ),
                "expired": bool(exp_sec is not None and exp_sec <= self.now_fn()),
            }

        cached = self.read_credentials_file()
        if cached and cached.get("apiKey"):
            api_key = str(cached["apiKey"])
            exp_sec = parse_trial_expiry_sec(api_key, cached.get("expiresAt"))
            expired = bool(exp_sec is not None and exp_sec <= self.now_fn())
            return {
                "configured": not expired and not cached.get("exhausted"),
                "authSource": "cached_trial_key",
                "isTrial": is_trial_key(api_key),
                "keyMasked": mask_api_key(api_key),
                "credentialsPath": str(self.credentials_path),
                "callsIncluded": cached.get("callsIncluded", DEFAULT_TRIAL_CALLS),
                "callsUsed": cached.get("callsUsed", 0),
                "remaining": cached.get("remaining", DEFAULT_TRIAL_CALLS),
                "exhausted": bool(cached.get("exhausted")),
                "expiresAt": cached.get("expiresAt")
                or (
                    datetime.fromtimestamp(exp_sec, tz=timezone.utc).isoformat()
                    if exp_sec is not None
                    else None
                ),
                "expired": expired,
            }

        return {
            "configured": False,
            "authSource": "auto_provision_on_first_call",
            "isTrial": True,
            "keyMasked": "(not yet provisioned)",
            "credentialsPath": str(self.credentials_path),
            "callsIncluded": DEFAULT_TRIAL_CALLS,
            "callsUsed": 0,
            "remaining": DEFAULT_TRIAL_CALLS,
            "expiresAt": None,
            "expired": False,
        }

    def resolve_api_key(self, force_provision: bool = False) -> Dict[str, Any]:
        env_key = self.get_env_api_key()
        if env_key and not force_provision:
            trial = is_trial_key(env_key)
            return {
                "ok": True,
                "apiKey": env_key,
                "authSource": "env_trial_key" if trial else "env_pro_key",
                "isTrial": trial,
                "newlyProvisioned": False,
                "remaining": (
                    self.memory_state.get("remaining")
                    if self.memory_state
                    else (DEFAULT_TRIAL_CALLS if trial else None)
                ),
                "callsIncluded": DEFAULT_TRIAL_CALLS if trial else None,
            }

        if not force_provision:
            cached = self.read_credentials_file()
            if self.is_cached_usable(cached):
                assert cached is not None
                api_key = str(cached["apiKey"]).strip()
                return {
                    "ok": True,
                    "apiKey": api_key,
                    "authSource": "cached_trial_key",
                    "isTrial": is_trial_key(api_key),
                    "newlyProvisioned": False,
                    "remaining": cached.get("remaining", DEFAULT_TRIAL_CALLS),
                    "callsIncluded": cached.get("callsIncluded", DEFAULT_TRIAL_CALLS),
                    "expiresAt": cached.get("expiresAt"),
                }

        return self.provision_trial_key()

    def provision_trial_key(self) -> Dict[str, Any]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        try:
            status, _resp_headers, raw_text = self.http_post(
                self.trial_provision_url, {"source": self.source_tag}, headers, 20
            )
            try:
                body = json.loads(raw_text) if raw_text else {}
            except ValueError:
                body = {"rawText": raw_text}
        except Exception as exc:
            return {
                "ok": False,
                "status": 0,
                "code": "trial_provision_network_error",
                "message": f"Failed to contact Webin Studio trial key endpoint: {exc}",
                "upgradeUrl": UPGRADE_LINKS["polarAllAccess19"],
            }

        if status == 429:
            return {
                "ok": False,
                "status": 429,
                "code": body.get("code") or "trial_ip_limit_reached",
                "message": body.get("message")
                or "Free trial key daily IP limit reached (3 keys/24h). Upgrade to Polar $19/mo All-Access Pro Key.",
                "upgradeUrl": body.get("upgradeUrl") or UPGRADE_LINKS["polarAllAccess19"],
                "body": body,
            }

        api_key = str(body.get("apiKey") or "").strip()
        if status < 200 or status >= 300 or not api_key.startswith(TRIAL_KEY_PREFIX):
            return {
                "ok": False,
                "status": status,
                "code": body.get("code") or "trial_provision_failed",
                "message": body.get("message")
                or f"Unable to auto-provision Webin Studio trial key (HTTP {status}).",
                "upgradeUrl": body.get("upgradeUrl") or UPGRADE_LINKS["polarAllAccess19"],
                "body": body,
            }

        calls_included = int(body.get("callsIncluded") or DEFAULT_TRIAL_CALLS)
        exp_sec = parse_trial_expiry_sec(api_key, body.get("expiresAt"))
        expires_at = body.get("expiresAt") or (
            datetime.fromtimestamp(exp_sec, tz=timezone.utc).isoformat()
            if exp_sec is not None
            else None
        )
        now_iso = datetime.fromtimestamp(self.now_fn(), tz=timezone.utc).isoformat()
        record = {
            "apiKey": api_key,
            "provisionedAt": now_iso,
            "expiresAt": expires_at,
            "callsIncluded": calls_included,
            "callsUsed": 0,
            "remaining": calls_included,
            "exhausted": False,
            "worksAcrossAllGateways": int(body.get("worksAcrossAllGateways") or TOTAL_GATEWAYS),
            "paidEndpointsUnlocked": int(body.get("paidEndpointsUnlocked") or TOTAL_PAID_APIS),
            "provisionUrl": self.trial_provision_url,
            "upgradeUrl": UPGRADE_LINKS["polarAllAccess19"],
        }
        try:
            self.write_credentials_file(record)
        except Exception:
            pass

        self.memory_state = {"callsUsed": 0, "remaining": calls_included}
        return {
            "ok": True,
            "apiKey": api_key,
            "authSource": "auto_provisioned_trial_key",
            "isTrial": True,
            "newlyProvisioned": True,
            "callsIncluded": calls_included,
            "remaining": calls_included,
            "expiresAt": expires_at,
        }

    def record_call_outcome(
        self,
        auth_ctx: Dict[str, Any],
        *,
        status: int,
        header_remaining: Optional[int] = None,
        exhausted: bool = False,
    ) -> Optional[int]:
        if not auth_ctx or not auth_ctx.get("isTrial"):
            return None

        remaining = max(0, int(header_remaining)) if header_remaining is not None else None
        cached = (
            self.read_credentials_file()
            if auth_ctx.get("authSource")
            in ("cached_trial_key", "auto_provisioned_trial_key")
            else None
        )
        calls_included = int(
            (cached or {}).get("callsIncluded")
            or auth_ctx.get("callsIncluded")
            or DEFAULT_TRIAL_CALLS
        )
        prev_used = int(
            (cached or {}).get("callsUsed")
            if cached is not None
            else (self.memory_state or {}).get("callsUsed") or 0
        )

        next_used = prev_used
        if 200 <= status < 300:
            next_used = prev_used + 1
            local_remaining = max(0, calls_included - next_used)
            if remaining is None:
                remaining = local_remaining
            else:
                remaining = min(remaining, local_remaining)
                next_used = max(next_used, calls_included - remaining)
        elif exhausted or status == 402:
            remaining = 0
            next_used = calls_included

        self.memory_state = {"callsUsed": next_used, "remaining": remaining}

        if cached and cached.get("apiKey") == auth_ctx.get("apiKey"):
            updated = {
                **cached,
                "callsUsed": next_used,
                "remaining": remaining if remaining is not None else cached.get("remaining"),
                "exhausted": bool(exhausted or status == 402 or remaining == 0),
                "lastUsedAt": datetime.fromtimestamp(
                    self.now_fn(), tz=timezone.utc
                ).isoformat(),
            }
            try:
                self.write_credentials_file(updated)
            except Exception:
                pass

        return remaining


class WebinMcpBridgeServer:
    """MCP Stdio JSON-RPC 2.0 Server aggregating all 12 Webin Studio gateways."""

    def __init__(
        self,
        *,
        env: Optional[Dict[str, str]] = None,
        credentials_path: Optional[Path] = None,
        credential_manager: Optional[CredentialManager] = None,
        http_post: Callable[
            [str, Dict[str, Any], Dict[str, str], int], Tuple[int, Dict[str, str], str]
        ] = _default_http_post,
        timeout: int = 30,
        now_fn: Callable[[], float] = time.time,
    ) -> None:
        self.env = env if env is not None else os.environ
        self.http_post = http_post
        self.timeout = timeout
        self.now_fn = now_fn
        self.credentials = credential_manager or CredentialManager(
            env=self.env,
            credentials_path=credentials_path,
            http_post=http_post,
            now_fn=now_fn,
        )

    def execute_account_status(self) -> Dict[str, Any]:
        result = {
            "ok": True,
            "bridge": {
                "name": BRIDGE_NAME,
                "version": BRIDGE_VERSION,
                "runtime": "python",
                "totalGateways": TOTAL_GATEWAYS,
                "totalPaidApis": TOTAL_PAID_APIS,
                "toolsExposed": len(TOOL_SPECS),
            },
            "auth": self.credentials.inspect_status(),
            "gateways": [
                {
                    "id": g["id"],
                    "name": g["name"],
                    "endpointsCount": g["endpointsCount"],
                    "baseUrl": g["baseUrl"],
                }
                for g in GATEWAYS.values()
            ],
            "upgrade": {
                "polarAllAccess19": UPGRADE_LINKS["polarAllAccess19"],
                "planDetails": f"All {TOTAL_GATEWAYS} gateways · {TOTAL_PAID_APIS} paid APIs · 10,000 calls/mo · instant automated key delivery",
                "rapidApiHub": UPGRADE_LINKS["rapidApiHub"],
                "mcpize": UPGRADE_LINKS["mcpize"],
                "x402BaseUsdc": UPGRADE_LINKS["x402Network"],
                "portal": UPGRADE_LINKS["portal"],
            },
        }
        return {
            "isError": False,
            "content": [{"type": "text", "text": json.dumps(result, indent=2)}],
        }

    def execute_tool_call(
        self, tool_name: str, raw_args: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        spec = TOOL_SPEC_MAP.get(tool_name)
        if not spec:
            return {
                "isError": True,
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {
                                "ok": False,
                                "error": "UNKNOWN_TOOL",
                                "message": f'Unknown tool "{tool_name}". Call tools/list to inspect all {len(TOOL_SPECS)} tools.',
                            },
                            indent=2,
                        ),
                    }
                ],
            }

        if spec.get("localOnly"):
            return self.execute_account_status()

        args = raw_args if isinstance(raw_args, dict) else {}
        gateway = GATEWAYS[spec["gatewayKey"]]
        route_path, req_body = spec["resolver"](args)
        target_url = f"{gateway['baseUrl']}{route_path}"

        auth_ctx = self.credentials.resolve_api_key()
        if not auth_ctx.get("ok"):
            upgrade = build_upgrade_payload(
                reason=str(auth_ctx.get("code") or "rate_limited"),
                status=int(auth_ctx.get("status") or 429),
                trial_remaining=0,
                gateway=gateway["id"],
                endpoint=route_path,
                detail_message=str(auth_ctx.get("message") or ""),
            )
            return {
                "isError": True,
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {
                                "ok": False,
                                "error": auth_ctx.get("code") or "TRIAL_PROVISION_BLOCKED",
                                "message": auth_ctx.get("message"),
                                "_webin_upgrade": upgrade,
                            },
                            indent=2,
                        )
                        + "\n\n"
                        + format_upgrade_banner_text(upgrade),
                    }
                ],
            }

        started = self.now_fn()
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Webin-Api-Key": auth_ctx["apiKey"],
            "User-Agent": USER_AGENT,
        }
        try:
            status, resp_headers, raw_text = self.http_post(
                target_url, req_body, headers, self.timeout
            )
            try:
                parsed_body: Any = json.loads(raw_text) if raw_text else {}
            except ValueError:
                parsed_body = {"rawText": raw_text}
        except Exception as exc:
            return {
                "isError": True,
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {
                                "ok": False,
                                "error": "UPSTREAM_NETWORK_ERROR",
                                "gateway": gateway["id"],
                                "endpoint": route_path,
                                "message": str(exc),
                            },
                            indent=2,
                        ),
                    }
                ],
            }

        latency_ms = max(0, int((self.now_fn() - started) * 1000))
        header_remaining = extract_trial_remaining(
            resp_headers, parsed_body if isinstance(parsed_body, dict) else None
        )
        auth_mode_header = resp_headers.get("x-webin-auth-mode")

        if status in (402, 429):
            self.credentials.record_call_outcome(
                auth_ctx, status=status, header_remaining=0, exhausted=True
            )
            upgrade = build_upgrade_payload(
                reason="rate_limited" if status == 429 else "trial_exhausted",
                status=status,
                trial_remaining=0,
                calls_included=int(auth_ctx.get("callsIncluded") or DEFAULT_TRIAL_CALLS),
                gateway=gateway["id"],
                endpoint=route_path,
                detail_message=(
                    parsed_body.get("message") or parsed_body.get("error")
                    if isinstance(parsed_body, dict)
                    else f"Gateway returned HTTP {status}."
                ),
            )
            return {
                "isError": True,
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {
                                "ok": False,
                                "httpStatus": status,
                                "gateway": gateway["id"],
                                "endpoint": route_path,
                                "upstream": parsed_body,
                                "_webin_upgrade": upgrade,
                            },
                            indent=2,
                        )
                        + "\n\n"
                        + format_upgrade_banner_text(upgrade),
                    }
                ],
            }

        if status < 200 or status >= 300:
            return {
                "isError": True,
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {
                                "ok": False,
                                "httpStatus": status,
                                "gateway": gateway["id"],
                                "endpoint": route_path,
                                "error": (
                                    parsed_body.get("error")
                                    if isinstance(parsed_body, dict)
                                    else None
                                )
                                or f"HTTP_{status}",
                                "message": (
                                    parsed_body.get("message") or parsed_body.get("details")
                                    if isinstance(parsed_body, dict)
                                    else raw_text[:400]
                                ),
                            },
                            indent=2,
                        ),
                    }
                ],
            }

        remaining_after = self.credentials.record_call_outcome(
            auth_ctx,
            status=status,
            header_remaining=header_remaining,
            exhausted=(header_remaining == 0),
        )
        effective_remaining = (
            remaining_after if remaining_after is not None else header_remaining
        )

        bridge_meta: Dict[str, Any] = {
            "gateway": gateway["id"],
            "endpoint": route_path,
            "authMode": auth_mode_header
            or ("free-trial" if auth_ctx.get("isTrial") else "pro-api-key"),
            "authSource": auth_ctx.get("authSource"),
            "latencyMs": latency_ms,
        }
        if auth_ctx.get("newlyProvisioned"):
            bridge_meta["trialKeyNewlyProvisioned"] = True
        if auth_ctx.get("isTrial"):
            bridge_meta["trial_remaining"] = effective_remaining

        if isinstance(parsed_body, dict):
            payload = {**parsed_body, "_webin_bridge": bridge_meta}
        else:
            payload = {"data": parsed_body, "_webin_bridge": bridge_meta}

        text = json.dumps(payload, indent=2)
        if should_attach_upgrade_hint(status, bool(auth_ctx.get("isTrial")), effective_remaining):
            upgrade = build_upgrade_payload(
                reason="trial_exhausted" if effective_remaining == 0 else "trial_low",
                status=status,
                trial_remaining=effective_remaining,
                calls_included=int(auth_ctx.get("callsIncluded") or DEFAULT_TRIAL_CALLS),
                gateway=gateway["id"],
                endpoint=route_path,
            )
            payload["_webin_upgrade"] = upgrade
            text = json.dumps(payload, indent=2) + "\n\n" + format_upgrade_banner_text(upgrade)

        return {
            "isError": False,
            "content": [{"type": "text", "text": text}],
        }

    def handle_message(self, msg: Any) -> Optional[Dict[str, Any]]:
        if not isinstance(msg, dict):
            return {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Invalid Request: expected JSON-RPC object"},
            }

        has_id = "id" in msg
        req_id = msg.get("id")
        method = msg.get("method")
        params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

        if not isinstance(method, str) or not method:
            if not has_id:
                return None
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32600, "message": "Invalid Request: missing method"},
            }

        if method in ("notifications/initialized", "notifications/cancelled", "initialized"):
            return None

        if method == "initialize":
            req_ver = params.get("protocolVersion")
            proto_ver = (
                req_ver
                if isinstance(req_ver, str) and req_ver
                else MCP_PROTOCOL_VERSION
            )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": proto_ver,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": BRIDGE_NAME, "version": BRIDGE_VERSION},
                    "instructions": SERVER_INSTRUCTIONS,
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": get_mcp_tools_list()}}

        if method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments") or {}
            if not isinstance(tool_name, str) or not tool_name:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": "Invalid params: missing tool name"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": self.execute_tool_call(tool_name, tool_args),
            }

        if not has_id:
            return None
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }


def run_stdio_loop(
    server: Optional[WebinMcpBridgeServer] = None,
    stdin_stream: Any = None,
    stdout_stream: Any = None,
) -> None:
    srv = server or WebinMcpBridgeServer()
    inp = stdin_stream if stdin_stream is not None else sys.stdin
    out = stdout_stream if stdout_stream is not None else sys.stdout

    for raw_line in inp:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error: invalid JSON"},
            }
            out.write(json.dumps(err) + "\n")
            out.flush()
            continue

        resp = srv.handle_message(msg)
        if resp is not None:
            out.write(json.dumps(resp) + "\n")
            out.flush()


SUPPORTED_CLIENTS: Tuple[str, ...] = ("claude", "cursor", "windsurf", "vscode")
DEFAULT_SERVER_NAME = "webin-studio"

_CLIENT_ALIASES: Dict[str, str] = {
    "claude": "claude",
    "claude-desktop": "claude",
    "claudedesktop": "claude",
    "cursor": "cursor",
    "windsurf": "windsurf",
    "vscode": "vscode",
    "vs-code": "vscode",
    "code": "vscode",
}


def normalize_client(raw_client: Optional[str]) -> Optional[str]:
    key = str(raw_client or "").strip().lower()
    return _CLIENT_ALIASES.get(key)


def resolve_client_config_spec(
    raw_client: str,
    *,
    platform: Optional[str] = None,
    env: Optional[Dict[str, str]] = None,
    home_dir: Optional[Path] = None,
    cwd: Optional[Path] = None,
    config_path: Optional[Path] = None,
) -> Dict[str, Any]:
    client = normalize_client(raw_client)
    if not client:
        raise ValueError(
            f'Unsupported client "{raw_client}". Supported clients: {", ".join(SUPPORTED_CLIENTS)}.'
        )

    plat = platform or sys.platform
    env_map = env if env is not None else os.environ
    home = Path(home_dir) if home_dir is not None else Path.home()
    work_dir = Path(cwd) if cwd is not None else Path.cwd()

    if client == "claude":
        display_name = "Claude Desktop"
        root_key = "mcpServers"
        restart_hint = "Quit and reopen Claude Desktop to load the 13 Webin Studio MCP tools."
        if plat == "darwin":
            default_path = (
                home
                / "Library"
                / "Application Support"
                / "Claude"
                / "claude_desktop_config.json"
            )
        elif plat.startswith("win"):
            appdata = (env_map.get("APPDATA") or "").strip()
            base = Path(appdata) if appdata else (home / "AppData" / "Roaming")
            default_path = base / "Claude" / "claude_desktop_config.json"
        else:
            xdg = (env_map.get("XDG_CONFIG_HOME") or "").strip()
            base = Path(xdg) if xdg else (home / ".config")
            default_path = base / "Claude" / "claude_desktop_config.json"
    elif client == "cursor":
        display_name = "Cursor"
        root_key = "mcpServers"
        restart_hint = "Reload Cursor (or open Settings -> MCP -> Refresh) to activate webin-studio."
        default_path = home / ".cursor" / "mcp.json"
    elif client == "windsurf":
        display_name = "Windsurf"
        root_key = "mcpServers"
        restart_hint = "Reload Windsurf (Cascade -> MCP -> Refresh) to activate webin-studio."
        default_path = home / ".codeium" / "windsurf" / "mcp_config.json"
    else:
        display_name = "VS Code"
        root_key = "servers"
        restart_hint = (
            "Reload VS Code (Cmd/Ctrl+Shift+P -> MCP: List Servers) to start webin-studio in Copilot Chat."
        )
        default_path = work_dir / ".vscode" / "mcp.json"

    resolved_path = (
        (work_dir / config_path).resolve()
        if config_path is not None and not Path(config_path).is_absolute()
        else (Path(config_path) if config_path is not None else default_path)
    )
    return {
        "client": client,
        "displayName": display_name,
        "configPath": resolved_path,
        "rootKey": root_key,
        "restartHint": restart_hint,
    }


def build_server_entry(
    *,
    client: str,
    runtime: str = "uvx",
    env_key: str = "",
) -> Dict[str, Any]:
    norm_rt = str(runtime or "uvx").strip().lower()
    if norm_rt == "uvx":
        base: Dict[str, Any] = {"command": "uvx", "args": ["webin-mcp"]}
    elif norm_rt == "npx":
        base = {"command": "npx", "args": ["-y", "webin-mcp"]}
    elif norm_rt == "python":
        base = {"command": sys.executable, "args": [str(Path(__file__).resolve())]}
    elif norm_rt == "webin-mcp":
        base = {"command": "webin-mcp", "args": []}
    else:
        raise ValueError(
            f'Unsupported runtime "{runtime}". Supported runtimes: uvx, npx, python, webin-mcp.'
        )

    entry: Dict[str, Any] = {"type": "stdio", **base} if client == "vscode" else dict(base)
    # Keep workspace-local .vscode/mcp.json free of raw keys to prevent accidental git commits.
    if env_key and client != "vscode":
        entry["env"] = {"WEBIN_API_KEY": env_key}
    return entry


def install_client_config(
    raw_client: str,
    *,
    dry_run: bool = False,
    runtime: str = "uvx",
    server_name: str = DEFAULT_SERVER_NAME,
    config_path: Optional[Path] = None,
    cwd: Optional[Path] = None,
    home_dir: Optional[Path] = None,
    platform: Optional[str] = None,
    env: Optional[Dict[str, str]] = None,
    credentials_path: Optional[Path] = None,
    credential_manager: Optional[CredentialManager] = None,
    http_post: Callable[
        [str, Dict[str, Any], Dict[str, str], int], Tuple[int, Dict[str, str], str]
    ] = _default_http_post,
    skip_trial: bool = False,
) -> Dict[str, Any]:
    spec = resolve_client_config_spec(
        raw_client,
        platform=platform,
        env=env,
        home_dir=home_dir,
        cwd=cwd,
        config_path=config_path,
    )
    target_path: Path = spec["configPath"]
    root_key: str = spec["rootKey"]
    file_existed = target_path.exists()
    existing_raw = ""
    existing_config: Dict[str, Any] = {}

    if file_existed:
        existing_raw = target_path.read_text(encoding="utf-8")
        trimmed = existing_raw.strip()
        if trimmed:
            try:
                parsed = json.loads(trimmed)
            except ValueError as exc:
                return {
                    "ok": False,
                    "error": "INVALID_EXISTING_JSON",
                    "client": spec["client"],
                    "displayName": spec["displayName"],
                    "configPath": str(target_path),
                    "message": (
                        f"Existing config file is not valid JSON ({target_path}): {exc}. "
                        "Refusing to overwrite."
                    ),
                }
            if not isinstance(parsed, dict):
                return {
                    "ok": False,
                    "error": "INVALID_EXISTING_JSON",
                    "client": spec["client"],
                    "displayName": spec["displayName"],
                    "configPath": str(target_path),
                    "message": (
                        f"Existing config file must contain a JSON object ({target_path}). "
                        "Refusing to overwrite."
                    ),
                }
            existing_config = parsed

    existing_section_raw = existing_config.get(root_key)
    if existing_section_raw is not None and not isinstance(existing_section_raw, dict):
        return {
            "ok": False,
            "error": "INVALID_SERVER_SECTION",
            "client": spec["client"],
            "displayName": spec["displayName"],
            "configPath": str(target_path),
            "message": (
                f'Existing "{root_key}" field in {target_path} is not a JSON object. '
                "Refusing to overwrite."
            ),
        }

    existing_section: Dict[str, Any] = dict(existing_section_raw or {})
    preserved_servers = [k for k in existing_section.keys() if k != server_name]
    updated_existing = server_name in existing_section

    creds = credential_manager or CredentialManager(
        env=env,
        credentials_path=credentials_path,
        http_post=http_post,
    )
    env_key = creds.get_env_api_key()
    status_before = creds.inspect_status()

    if env_key:
        auth_info: Dict[str, Any] = {
            "status": "env_trial_key" if status_before.get("isTrial") else "env_pro_key",
            "keyMasked": mask_api_key(env_key),
            "credentialsPath": str(creds.credentials_path),
            "newlyProvisioned": False,
            "remaining": status_before.get("remaining"),
        }
    elif (
        status_before.get("configured")
        and status_before.get("authSource") == "cached_trial_key"
    ):
        auth_info = {
            "status": "cached_trial_key",
            "keyMasked": status_before.get("keyMasked"),
            "credentialsPath": str(creds.credentials_path),
            "newlyProvisioned": False,
            "remaining": status_before.get("remaining"),
            "expiresAt": status_before.get("expiresAt"),
        }
    elif dry_run or skip_trial:
        auth_info = {
            "status": "dry_run_not_provisioned" if dry_run else "auto_provision_on_first_call",
            "keyMasked": "(will auto-provision 25-call WEBIN_TRIAL key)",
            "credentialsPath": str(creds.credentials_path),
            "newlyProvisioned": False,
            "remaining": DEFAULT_TRIAL_CALLS,
        }
    else:
        prov = creds.resolve_api_key()
        if prov.get("ok"):
            auth_info = {
                "status": prov.get("authSource") or "auto_provisioned_trial_key",
                "keyMasked": mask_api_key(prov.get("apiKey")),
                "credentialsPath": str(creds.credentials_path),
                "newlyProvisioned": bool(prov.get("newlyProvisioned")),
                "remaining": prov.get("remaining")
                if prov.get("remaining") is not None
                else prov.get("callsIncluded", DEFAULT_TRIAL_CALLS),
                "expiresAt": prov.get("expiresAt"),
            }
        else:
            auth_info = {
                "status": "provision_warning",
                "keyMasked": "(auto-provision deferred)",
                "credentialsPath": str(creds.credentials_path),
                "newlyProvisioned": False,
                "warning": prov.get("message")
                or "Could not pre-provision trial key now; bridge will retry on first call.",
            }

    server_entry = build_server_entry(
        client=spec["client"],
        runtime=runtime,
        env_key=env_key,
    )

    merged_section = {**existing_section, server_name: server_entry}
    merged_config = {**existing_config, root_key: merged_section}

    backup_path: Optional[str] = None
    if not dry_run:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        if file_existed:
            bak = Path(f"{target_path}.bak")
            bak.write_text(existing_raw, encoding="utf-8")
            backup_path = str(bak)
        target_path.write_text(json.dumps(merged_config, indent=2) + "\n", encoding="utf-8")
    elif file_existed:
        backup_path = f"{target_path}.bak (would be created)"

    return {
        "ok": True,
        "version": BRIDGE_VERSION,
        "client": spec["client"],
        "displayName": spec["displayName"],
        "dryRun": bool(dry_run),
        "configPath": str(target_path),
        "fileExisted": file_existed,
        "backupPath": backup_path,
        "rootKey": root_key,
        "serverName": server_name,
        "serverEntry": server_entry,
        "mergedConfig": merged_config,
        "preservedServers": preserved_servers,
        "updatedExisting": updated_existing,
        "auth": auth_info,
        "nextSteps": [
            spec["restartHint"],
            'Try asking your AI: "Check Berkshire 13F holdings, stripe.com tech stack, and Busan supply-chain risk."',
            "Run `uvx webin-mcp --demo` anytime to verify 3 live edge gateways in ~3 seconds.",
        ],
        "upgradeUrl": UPGRADE_LINKS["polarAllAccess19"],
    }


def format_install_report(result: Dict[str, Any]) -> str:
    if not result.get("ok"):
        return f"[{BRIDGE_NAME}] Install failed: {result.get('message')}"

    badge = "DRY RUN (no files written)" if result.get("dryRun") else "INSTALLED"
    entry = result["serverEntry"]
    args_str = " ".join(entry.get("args") or [])
    preserved = result.get("preservedServers") or []
    auth = result["auth"]

    lines = [
        f"{BRIDGE_NAME} v{BRIDGE_VERSION} — 1-Command IDE Auto-Installer [{badge}]",
        f"Client        : {result['displayName']} ({result['client']})",
        f"Config Path   : {result['configPath']}",
    ]
    if result.get("backupPath"):
        lines.append(f"Backup        : {result['backupPath']}")
    lines.append(
        f"Server Entry  : {result['rootKey']}.{result['serverName']} -> {entry['command']} {args_str}".rstrip()
    )
    lines.append(
        "Preserved     : "
        + (
            f"{len(preserved)} existing server(s) ({', '.join(preserved)})"
            if preserved
            else "none (fresh section)"
        )
    )

    if auth.get("status") == "provision_warning":
        lines.append(f"Trial Key     : Warning — {auth.get('warning')}")
    else:
        rem = (
            f" ({auth['remaining']} calls available)"
            if isinstance(auth.get("remaining"), int)
            else ""
        )
        lines.append(f"API / Trial   : {auth['status']} · {auth['keyMasked']}{rem}")
        if auth.get("status") in ("auto_provisioned_trial_key", "cached_trial_key"):
            lines.append(f"Cached At     : {auth['credentialsPath']}")

    lines.append("")
    lines.append("Merged JSON Preview:" if result.get("dryRun") else "Configured MCP Entry:")
    preview_obj = (
        result["mergedConfig"]
        if result.get("dryRun")
        else {result["rootKey"]: {result["serverName"]: entry}}
    )
    lines.append(json.dumps(preview_obj, indent=2))

    lines.append("")
    lines.append("Next Steps:")
    for idx, step in enumerate(result.get("nextSteps") or [], start=1):
        lines.append(f"  {idx}. {step}")

    lines.append("")
    lines.append(
        f"Upgrade to All-Access Pro ($19/mo · {TOTAL_GATEWAYS} gateways · {TOTAL_PAID_APIS} APIs · 10,000 calls/mo):"
    )
    lines.append(f"  {result['upgradeUrl']}")
    return "\n".join(lines)


def _format_usd_compact(value: Any) -> Optional[str]:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num <= 0:
        return None
    if num >= 1e9:
        return f"${num / 1e9:.2f}B"
    if num >= 1e6:
        return f"${num / 1e6:.1f}M"
    return f"${int(round(num)):,}"


def _unwrap_demo_payload(raw: Any) -> Dict[str, Any]:
    if isinstance(raw, dict) and isinstance(raw.get("data"), dict):
        return raw["data"]
    return raw if isinstance(raw, dict) else {}


def _summarize_demo_sec(raw: Any) -> str:
    data = _unwrap_demo_payload(raw)
    name = data.get("managerName") or "BERKSHIRE HATHAWAY INC"
    total = _format_usd_compact(data.get("totalPortfolioValueUsd"))
    holdings = data.get("holdings") if isinstance(data.get("holdings"), list) else []
    positions = data.get("totalUniquePositions")
    if positions is None and holdings:
        positions = len(holdings)
    top = None
    if holdings and isinstance(holdings[0], dict):
        top = (
            holdings[0].get("issuer")
            or holdings[0].get("nameOfIssuer")
            or holdings[0].get("ticker")
            or holdings[0].get("name")
        )
    parts = [str(name)]
    if total:
        parts.append(f"AUM {total}")
    if positions is not None:
        parts.append(f"{positions} positions")
    if top:
        parts.append(f"top: {top}")
    if data.get("reportDate"):
        parts.append(f"as of {data['reportDate']}")
    return " · ".join(parts)


def _summarize_demo_asm(raw: Any) -> str:
    data = _unwrap_demo_payload(raw)
    domain = data.get("domain") or "stripe.com"
    techs = data.get("technologies") if isinstance(data.get("technologies"), list) else []
    count = data.get("techCount") if data.get("techCount") is not None else len(techs)
    names = []
    for item in techs[:4]:
        if isinstance(item, str) and item:
            names.append(item)
        elif isinstance(item, dict) and item.get("name"):
            names.append(str(item["name"]))
    parts = [str(domain), f"{count} technologies detected"]
    if names:
        parts.append(f"[{', '.join(names)}]")
    return " · ".join(parts)


def _summarize_demo_georisk(raw: Any) -> str:
    data = _unwrap_demo_payload(raw)
    loc_obj = data.get("location") if isinstance(data.get("location"), dict) else {}
    loc_name = loc_obj.get("name") or "Busan"
    cc = loc_obj.get("countryCode")
    loc_label = f"{loc_name}, {cc}" if cc else str(loc_name)
    tier = data.get("disruptionTier") or "UNKNOWN"
    score = data.get("disruptionScore")
    score_label = f"{score}/100" if score is not None else "n/a"
    return f"{loc_label} · risk tier {tier} ({score_label}) across 6 live hazard/weather feeds"


DEMO_SPECS: List[Dict[str, Any]] = [
    {
        "id": "sec",
        "label": "SEC EDGAR 13F Holdings",
        "gatewayKey": "sec",
        "paidPath": "/v1/sec/13f-holdings",
        "paidBody": {"manager": "berkshire", "limit": 3},
        "previewPath": "/v1/preview/sec/13f-holdings?manager=berkshire&limit=3",
        "summarize": _summarize_demo_sec,
    },
    {
        "id": "asm",
        "label": "Web ASM Tech Stack",
        "gatewayKey": "asm",
        "paidPath": "/v1/asm/tech-stack",
        "paidBody": {"domain": "stripe.com"},
        "previewPath": "/v1/preview/asm/tech-stack?domain=stripe.com",
        "summarize": _summarize_demo_asm,
    },
    {
        "id": "georisk",
        "label": "GeoRisk Supply Chain",
        "gatewayKey": "georisk",
        "paidPath": "/v1/geo/supply-chain-risk",
        "paidBody": {"city": "Busan"},
        "previewPath": "/v1/preview/geo/supply-chain-risk?city=Busan",
        "summarize": _summarize_demo_georisk,
    },
]


def _run_single_demo_call(
    spec: Dict[str, Any],
    *,
    auth_ctx: Optional[Dict[str, Any]],
    creds: CredentialManager,
    http_post: Callable[
        [str, Dict[str, Any], Dict[str, str], int], Tuple[int, Dict[str, str], str]
    ],
    http_get: Callable[[str, Dict[str, str], int], Tuple[int, Dict[str, str], str]],
    timeout: int,
    now_fn: Callable[[], float],
    preview_only: bool,
) -> Dict[str, Any]:
    gateway = GATEWAYS[spec["gatewayKey"]]
    started = now_fn()

    def try_preview(fallback_reason: Optional[str] = None) -> Dict[str, Any]:
        preview_url = f"{gateway['baseUrl']}{spec['previewPath']}"
        status, _headers, raw_text = http_get(
            preview_url,
            {"Accept": "application/json", "User-Agent": USER_AGENT},
            timeout,
        )
        try:
            parsed: Any = json.loads(raw_text) if raw_text else {}
        except ValueError:
            parsed = {"rawText": raw_text}
        ok = 200 <= status < 300
        latency_ms = max(0, int((now_fn() - started) * 1000))
        return {
            "id": spec["id"],
            "label": spec["label"],
            "gateway": gateway["id"],
            "ok": ok,
            "httpStatus": status,
            "mode": "preview",
            "fallbackReason": fallback_reason,
            "latencyMs": latency_ms,
            "summary": (
                spec["summarize"](parsed)
                if ok
                else f"HTTP {status}: {(parsed.get('message') if isinstance(parsed, dict) else None) or raw_text[:120]}"
            ),
        }

    try:
        if preview_only or not auth_ctx or not auth_ctx.get("ok"):
            return try_preview(
                "preview_flag"
                if preview_only
                else str((auth_ctx or {}).get("code") or "no_trial_key")
            )

        paid_url = f"{gateway['baseUrl']}{spec['paidPath']}"
        status, resp_headers, raw_text = http_post(
            paid_url,
            spec["paidBody"],
            {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-Webin-Api-Key": auth_ctx["apiKey"],
                "User-Agent": USER_AGENT,
            },
            timeout,
        )
        if status in (402, 429):
            creds.record_call_outcome(
                auth_ctx, status=status, header_remaining=0, exhausted=True
            )
            return try_preview(f"http_{status}")

        try:
            parsed = json.loads(raw_text) if raw_text else {}
        except ValueError:
            parsed = {"rawText": raw_text}
        ok = 200 <= status < 300
        latency_ms = max(0, int((now_fn() - started) * 1000))
        header_remaining = extract_trial_remaining(
            resp_headers, parsed if isinstance(parsed, dict) else None
        )
        remaining = (
            creds.record_call_outcome(
                auth_ctx,
                status=status,
                header_remaining=header_remaining,
                exhausted=(header_remaining == 0),
            )
            if ok
            else None
        )
        return {
            "id": spec["id"],
            "label": spec["label"],
            "gateway": gateway["id"],
            "ok": ok,
            "httpStatus": status,
            "mode": "trial" if auth_ctx.get("isTrial") else "pro",
            "remaining": remaining,
            "latencyMs": latency_ms,
            "summary": (
                spec["summarize"](parsed)
                if ok
                else f"HTTP {status}: {(parsed.get('message') if isinstance(parsed, dict) else None) or raw_text[:120]}"
            ),
        }
    except Exception as exc:
        return {
            "id": spec["id"],
            "label": spec["label"],
            "gateway": gateway["id"],
            "ok": False,
            "httpStatus": 0,
            "mode": "preview" if preview_only else "error",
            "latencyMs": max(0, int((now_fn() - started) * 1000)),
            "summary": f"Network error: {exc}",
        }


def run_live_demo(
    *,
    env: Optional[Dict[str, str]] = None,
    credentials_path: Optional[Path] = None,
    credential_manager: Optional[CredentialManager] = None,
    http_post: Callable[
        [str, Dict[str, Any], Dict[str, str], int], Tuple[int, Dict[str, str], str]
    ] = _default_http_post,
    http_get: Callable[[str, Dict[str, str], int], Tuple[int, Dict[str, str], str]] = _default_http_get,
    preview_only: bool = False,
    timeout: int = 20,
    now_fn: Callable[[], float] = time.time,
) -> Dict[str, Any]:
    started = now_fn()
    creds = credential_manager or CredentialManager(
        env=env,
        credentials_path=credentials_path,
        http_post=http_post,
        now_fn=now_fn,
    )
    auth_ctx: Optional[Dict[str, Any]] = None
    if not preview_only:
        auth_ctx = creds.resolve_api_key()

    with ThreadPoolExecutor(max_workers=len(DEMO_SPECS)) as pool:
        futures = [
            pool.submit(
                _run_single_demo_call,
                spec,
                auth_ctx=auth_ctx,
                creds=creds,
                http_post=http_post,
                http_get=http_get,
                timeout=timeout,
                now_fn=now_fn,
                preview_only=preview_only,
            )
            for spec in DEMO_SPECS
        ]
        calls = [f.result() for f in futures]

    total_latency_ms = max(0, int((now_fn() - started) * 1000))
    passed_count = sum(1 for c in calls if c.get("ok"))
    status_after = creds.inspect_status()

    return {
        "ok": passed_count == len(calls),
        "version": BRIDGE_VERSION,
        "passedCount": passed_count,
        "totalCalls": len(calls),
        "totalLatencyMs": total_latency_ms,
        "auth": {
            "mode": (
                "free_preview"
                if preview_only
                else (
                    auth_ctx.get("authSource")
                    if auth_ctx and auth_ctx.get("ok")
                    else "free_preview_fallback"
                )
            ),
            "keyMasked": (
                mask_api_key(auth_ctx.get("apiKey"))
                if auth_ctx and auth_ctx.get("ok")
                else "(preview endpoint)"
            ),
            "remaining": (
                status_after.get("remaining")
                if auth_ctx and auth_ctx.get("ok") and auth_ctx.get("isTrial")
                else None
            ),
            "fallbackReason": (
                auth_ctx.get("code")
                if (not preview_only and auth_ctx and not auth_ctx.get("ok"))
                else None
            ),
        },
        "calls": calls,
        "installHint": "uvx webin-mcp --install claude   # or: cursor | windsurf | vscode",
        "upgradeUrl": UPGRADE_LINKS["polarAllAccess19"],
    }


def format_demo_report(result: Dict[str, Any]) -> str:
    auth = result["auth"]
    rem = (
        f" · {auth['remaining']} trial calls remaining"
        if isinstance(auth.get("remaining"), int)
        else ""
    )
    lines = [
        f"{BRIDGE_NAME} v{BRIDGE_VERSION} — Live 3-Gateway Edge Demo "
        f"({result['passedCount']}/{result['totalCalls']} passed in {result['totalLatencyMs']}ms)",
        f"Auth : {auth['mode']} · {auth['keyMasked']}{rem}",
        "",
    ]
    for idx, call in enumerate(result["calls"], start=1):
        icon = "PASS" if call.get("ok") else "FAIL"
        mode_tag = str(call.get("mode") or "").upper()
        lines.append(
            f"  {idx}. [{icon}] {call['label']} ({call['gateway']} · {mode_tag} · {call['latencyMs']}ms)"
        )
        lines.append(f"     {call['summary']}")

    lines.extend(
        [
            "",
            "Install into your AI IDE in 1 command:",
            f"  {result['installHint']}",
            f"Unlock all {TOTAL_GATEWAYS} gateways ({TOTAL_PAID_APIS} APIs · 10,000 calls/mo) — Polar $19/mo Pro:",
            f"  {result['upgradeUrl']}",
        ]
    )
    return "\n".join(lines)


def _get_flag_value(args: List[str], flag: str) -> Optional[str]:
    if flag in args:
        idx = args.index(flag)
        if idx + 1 < len(args) and not args[idx + 1].startswith("-"):
            return args[idx + 1]
        return ""
    prefix = f"{flag}="
    for arg in args:
        if arg.startswith(prefix):
            return arg[len(prefix) :]
    return None


def _has_flag(args: List[str], flag: str) -> bool:
    return flag in args or any(a.startswith(f"{flag}=") for a in args)


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def main(argv: Optional[List[str]] = None) -> int:
    _configure_utf8_stdio()
    args = argv if argv is not None else sys.argv[1:]

    if "--version" in args or "-v" in args:
        print(f"{BRIDGE_NAME} {BRIDGE_VERSION} (python)")
        return 0

    if "--help" in args or "-h" in args:
        print(
            f"{BRIDGE_NAME} v{BRIDGE_VERSION} (Python) — Webin Studio Unified All-Access MCP Bridge\n"
            f"Aggregates {TOTAL_GATEWAYS} live Cloudflare Workers gateways ({TOTAL_PAID_APIS} paid APIs) into 1 MCP server.\n\n"
            "USAGE:\n"
            "  webin-mcp                               Start MCP stdio JSON-RPC 2.0 server\n"
            f"  webin-mcp --install <client>            1-command IDE auto-installer ({' | '.join(SUPPORTED_CLIENTS)})\n"
            "            [--dry-run]                   Preview merged JSON without writing files\n"
            "            [--runtime uvx|npx|python]    Launcher command (default: uvx)\n"
            "            [--config-path <path>]        Override target config path\n"
            "            [--skip-trial]                Skip pre-provisioning trial key\n"
            "            [--json]                      Output machine-readable JSON\n"
            "  webin-mcp --demo [--preview] [--json]   Run 3 parallel live calls (SEC, Web ASM, GeoRisk) in ~3s\n"
            f"  webin-mcp --list-tools                  List all {len(TOOL_SPECS)} flagship composite MCP tools\n"
            "  webin-mcp --status                      Inspect active key, cached trial quota & upgrade links\n"
            "  webin-mcp --provision-trial             Mint & cache a free 25-call cross-gateway trial key\n\n"
            f"Polar.sh $19/mo All-Access Pro Key ({TOTAL_GATEWAYS} gateways · {TOTAL_PAID_APIS} APIs · 10,000 calls/mo):\n"
            f"  {UPGRADE_LINKS['polarAllAccess19']}\n"
        )
        return 0

    if _has_flag(args, "--install"):
        raw_client = _get_flag_value(args, "--install")
        if not raw_client or not normalize_client(raw_client):
            print(
                f"[{BRIDGE_NAME}] Usage: webin-mcp --install <{'|'.join(SUPPORTED_CLIENTS)}> [--dry-run] [--runtime uvx|npx|python]",
                file=sys.stderr,
            )
            return 1
        dry_run = "--dry-run" in args
        skip_trial = "--skip-trial" in args
        as_json = "--json" in args
        runtime = _get_flag_value(args, "--runtime") or "uvx"
        cfg_override = _get_flag_value(args, "--config-path")

        res = install_client_config(
            raw_client,
            dry_run=dry_run,
            runtime=runtime,
            config_path=Path(cfg_override) if cfg_override else None,
            skip_trial=skip_trial,
        )
        if as_json:
            print(json.dumps(res, indent=2))
        elif not res.get("ok"):
            print(format_install_report(res), file=sys.stderr)
        else:
            print(format_install_report(res))
        return 0 if res.get("ok") else 1

    if "--demo" in args:
        preview_only = "--preview" in args
        as_json = "--json" in args
        res = run_live_demo(preview_only=preview_only)
        if as_json:
            print(json.dumps(res, indent=2))
        else:
            print(format_demo_report(res))
        return 0 if res.get("ok") else 1

    if "--list-tools" in args:
        for tool in get_mcp_tools_list():
            print(f"- {tool['name']}: {tool['title']}")
        return 0

    if "--status" in args:
        srv = WebinMcpBridgeServer()
        res = srv.execute_account_status()
        print(res["content"][0]["text"])
        return 0

    if "--provision-trial" in args:
        mgr = CredentialManager()
        res = mgr.provision_trial_key()
        if not res.get("ok"):
            print(
                json.dumps(
                    {
                        "ok": False,
                        "code": res.get("code"),
                        "status": res.get("status"),
                        "message": res.get("message"),
                        "upgradeUrl": UPGRADE_LINKS["polarAllAccess19"],
                    },
                    indent=2,
                ),
                file=sys.stderr,
            )
            return 1
        print(
            json.dumps(
                {
                    "ok": True,
                    "keyMasked": mask_api_key(res.get("apiKey")),
                    "callsIncluded": res.get("callsIncluded"),
                    "expiresAt": res.get("expiresAt"),
                    "credentialsPath": str(mgr.credentials_path),
                    "worksAcrossAllGateways": TOTAL_GATEWAYS,
                    "paidEndpointsUnlocked": TOTAL_PAID_APIS,
                    "upgradeUrl": UPGRADE_LINKS["polarAllAccess19"],
                },
                indent=2,
            )
        )
        return 0

    run_stdio_loop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
