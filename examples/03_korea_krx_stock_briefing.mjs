#!/usr/bin/env node
/**
 * Example 03 — Bilingual (EN/KO) South Korea KRX / KOSCOM Corporate Briefing
 * ==========================================================================
 * Zero external dependencies (pure Node 20+ built-in fetch).
 *
 * Calls Webin Studio's live `/v1/preview/kr-corporate-signals` endpoint to pull
 * real-time KOSPI index state, Samsung Electronics (005930 / 삼성전자) valuation
 * metrics (PER, PBR, dividend yield, foreign ownership %), and recent KRX/KOSCOM
 * public disclosures — with ZERO OpenDART or Korean brokerage API keys.
 *
 * Run:
 *   node examples/03_korea_krx_stock_briefing.mjs
 */

const PREVIEW_URL =
  "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/v1/preview/kr-corporate-signals";
const PAID_REST_URL =
  "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/v1/kr-corporate-signals";
const MCPIZE_URL =
  "https://mcpize.com/mcp/webin-intelligence-security-suite";

function formatKrw(n) {
  if (typeof n !== "number" || Number.isNaN(n)) return "n/a";
  return `₩${new Intl.NumberFormat("ko-KR").format(n)}`;
}

async function main() {
  const startedAt = Date.now();
  const res = await fetch(PREVIEW_URL, {
    headers: { Accept: "application/json" },
  });

  if (!res.ok) {
    throw new Error(`Gateway returned HTTP ${res.status} for ${PREVIEW_URL}`);
  }

  const payload = await res.json();
  const sample = payload.sample;
  const kospi = sample?.marketOverview?.KOSPI;
  const company = sample?.companySnapshot;
  const val = company?.valuation;

  if (!company?.ticker || !val) {
    throw new Error("Unexpected kr-corporate-signals payload: missing companySnapshot.valuation");
  }

  const disclosures = Array.isArray(company.recentDisclosures)
    ? company.recentDisclosures
    : [];
  const pricing = payload.upgrade?.pricing ?? {};
  const elapsedMs = Date.now() - startedAt;

  console.log("======================================================================");
  console.log(" Webin Studio — Korea KRX / KOSCOM Live Briefing (EN / 한국어)");
  console.log("======================================================================");
  console.log(`Generated At : ${payload.generatedAt} (HTTP round-trip ${elapsedMs}ms)`);

  if (kospi) {
    const sign = (kospi.change ?? 0) >= 0 ? "+" : "";
    console.log(
      `KOSPI (코스피): ${kospi.closePriceDisplay} (${sign}${kospi.change}, ${sign}${kospi.changePct}% | ` +
        `${kospi.direction} | Status: ${kospi.marketStatus})`
    );
  }

  console.log("");
  console.log(
    `Featured Ticker / 종목 : ${company.companyNameKo} (Samsung Electronics · KRX:${company.ticker})`
  );
  console.log(
    `  Price / 현재가       : ${formatKrw(val.closePriceKrw)} ` +
      `(${val.changeKrw >= 0 ? "+" : ""}${formatKrw(val.changeKrw)}, ` +
      `${val.changePct >= 0 ? "+" : ""}${val.changePct}%)`
  );
  console.log(`  Market Cap / 시총    : ${val.marketCapDisplay}`);
  console.log(
    `  Valuation / 밸류에이션: PER ${val.per} | PBR ${val.pbr} | ` +
      `Div Yield(배당률) ${val.dividendYieldPct} | Foreign(외국인) ${val.foreignOwnershipPct}`
  );
  console.log(`  Traded At (KST)      : ${val.localTradedAt}`);

  console.log("");
  console.log(`Recent KRX / KOSCOM Disclosures / 최근 공시 (${disclosures.length}):`);
  for (const d of disclosures) {
    console.log(`  • [${d.publishedAtKst}] ${d.titleKo} (ID: ${d.disclosureId})`);
  }

  console.log("");
  console.log("----------------------------------------------------------------------");
  console.log(" Why Webin Studio's Korea Intelligence Moat (2,700+ KRX Listed Firms)");
  console.log("----------------------------------------------------------------------");
  console.log("• Query any KOSPI/KOSDAQ ticker (SK Hynix 000660, NAVER 035420, Hyundai 005380)");
  console.log("  for 4-year financials, valuation ratios & KOSCOM/OpenDART disclosures —");
  console.log("  zero Korean brokerage credentials or OpenDART key required.");
  console.log(
    `• x402 Base Mainnet USDC (${pricing.priceDisplay ?? "$0.04 USDC"}):`
  );
  console.log(
    `    curl -i -X POST ${PAID_REST_URL} -H "Content-Type: application/json" -d '{"ticker":"000660","includeFinancials":true}'`
  );
  console.log(`• MCPize Stripe Rail (50 free calls/mo -> $9/mo Pro): ${MCPIZE_URL}`);
  console.log(`    MCP Tool: kr_corporate_public_signals({ ticker: "000660" })`);

  console.log("");
  console.log(
    JSON.stringify({
      ok: true,
      example: "03_korea_krx_stock_briefing",
      kospiClose: kospi?.closePrice ?? null,
      ticker: company.ticker,
      companyNameKo: company.companyNameKo,
      closePriceKrw: val.closePriceKrw,
      disclosuresReturned: disclosures.length,
      paidPriceUsd: pricing.priceUsd ?? 0.04,
    })
  );
}

main().catch((err) => {
  console.error("[ERROR]", err.message);
  process.exit(1);
});
