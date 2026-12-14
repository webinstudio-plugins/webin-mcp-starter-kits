#!/usr/bin/env node
/**
 * Example 01 — Live Prediction Market Odds Consensus Tracker
 * ==========================================================
 * Zero external dependencies (pure Node 20+ built-in fetch).
 *
 * Calls Webin Studio's live free preview endpoint aggregating Polymarket,
 * Kalshi v2, and Manifold Markets into a single volume-weighted consensus,
 * then prints the exact 1-line x402 ($0.005 Base Mainnet USDC) and
 * MCPize ($9/mo Stripe Pro, 50 free calls/mo) unlock paths.
 *
 * Run:
 *   node examples/01_prediction_market_odds_tracker.mjs
 */

const PREVIEW_URL =
  "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/v1/preview/prediction-market-odds";
const PAID_REST_URL =
  "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/v1/prediction-market-odds";
const MCPIZE_URL =
  "https://mcpize.com/mcp/webin-intelligence-security-suite";

function formatUsd(n) {
  if (typeof n !== "number" || Number.isNaN(n)) return "n/a";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(n);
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
  if (!sample || !sample.ok || !Array.isArray(sample.markets) || sample.markets.length === 0) {
    throw new Error("Unexpected empty prediction-market-odds payload");
  }

  const consensus = sample.consensus ?? {};
  const pricing = payload.upgrade?.pricing ?? {};
  const elapsedMs = Date.now() - startedAt;

  console.log("======================================================================");
  console.log(" Webin Studio — Prediction Market Odds Consensus (Live Preview)");
  console.log("======================================================================");
  console.log(`Dataset       : ${payload.dataset} (${payload.provider})`);
  console.log(`Query Topic   : "${sample.query}"`);
  console.log(`Generated At  : ${payload.generatedAt} (HTTP round-trip ${elapsedMs}ms)`);
  console.log(`Venues Matched: ${(consensus.venuesWithMatches ?? []).join(", ")}`);
  console.log(
    `Consensus     : weighted=${consensus.weightedMeanPct ?? "n/a"}% | ` +
      `simple=${consensus.simpleMeanPct ?? "n/a"}% | ` +
      `spread=${consensus.spreadPct ?? "n/a"} pts`
  );
  console.log("");
  console.log("Top Live Markets Across Venues:");
  for (const m of sample.markets) {
    const pct =
      typeof m.yesProbabilityPct === "number"
        ? `${m.yesProbabilityPct.toFixed(1)}%`
        : "n/a";
    console.log(
      `  • [${String(m.venue).toUpperCase().padEnd(10)}] YES ${pct.padStart(6)} | ` +
        `Vol ${formatUsd(m.volumeUsd).padStart(10)} | ${m.title}`
    );
    if (m.url) {
      console.log(`      ${m.url}`);
    }
  }

  console.log("");
  console.log("----------------------------------------------------------------------");
  console.log(" Unlock Arbitrary Queries (e.g. 'fed rate cut', 'ethereum', 'election')");
  console.log("----------------------------------------------------------------------");
  console.log(
    `1) Autonomous Agents (x402 Base Mainnet USDC — ${pricing.priceDisplay ?? "$0.005 USDC"}):`
  );
  console.log(
    `   curl -i -X POST ${PAID_REST_URL} -H "Content-Type: application/json" -d '{"q":"fed rate cut","limit":10}'`
  );
  console.log(
    `   -> Respond to HTTP 402 with a signed x402 PAYMENT-SIGNATURE header (zero API key, zero signup).`
  );
  console.log("");
  console.log("2) Claude Desktop / Cursor / VS Code / Windsurf (MCPize Stripe Rail):");
  console.log(`   50 Free Calls/mo -> $9/mo Pro (1,000 calls/mo): ${MCPIZE_URL}`);
  console.log(`   MCP Tool: webin_defi_prediction_intel({ mode: "prediction_odds", q: "fed rate cut" })`);

  // Structured summary line for downstream pipelines & CI assertions
  console.log("");
  console.log(
    JSON.stringify({
      ok: true,
      example: "01_prediction_market_odds_tracker",
      query: sample.query,
      marketCount: sample.markets.length,
      venues: consensus.venuesWithMatches ?? [],
      weightedMeanPct: consensus.weightedMeanPct ?? null,
      paidPriceUsd: pricing.priceUsd ?? 0.005,
    })
  );
}

main().catch((err) => {
  console.error("[ERROR]", err.message);
  process.exit(1);
});
