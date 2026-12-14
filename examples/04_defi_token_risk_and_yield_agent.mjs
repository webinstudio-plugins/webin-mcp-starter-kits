#!/usr/bin/env node
/**
 * Example 04 — Autonomous DeFi Token Risk, Yield & Identity Agent Pipeline
 * ========================================================================
 * Zero external dependencies (pure Node 20+ built-in fetch).
 *
 * Chains 3 live Webin Studio onchain intelligence previews in parallel:
 *   1) `/v1/preview/token-risk-verdict`    ($0.005 Base USDC full — DexScreener + GoPlus)
 *   2) `/v1/preview/defi-yield-tvl`        ($0.003 Base USDC full — DefiLlama yields & TVL)
 *   3) `/v1/preview/ens-basename-resolve`  ($0.001 Base USDC full — .eth & .base.eth L2)
 *
 * Full uncapped 3-step autonomous agent decision pipeline costs just $0.009 Base USDC
 * per execution via x402 (zero API keys) or is included in the $9/mo MCPize Pro plan.
 *
 * Run:
 *   node examples/04_defi_token_risk_and_yield_agent.mjs
 */

const BASE = "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev";
const MCPIZE_URL =
  "https://mcpize.com/mcp/webin-intelligence-security-suite";

async function fetchPreview(slug) {
  const url = `${BASE}/v1/preview/${slug}`;
  const res = await fetch(url, { headers: { Accept: "application/json" } });
  if (!res.ok) {
    throw new Error(`GET ${url} failed with HTTP ${res.status}`);
  }
  const data = await res.json();
  if (!data?.sample?.ok) {
    throw new Error(`Preview ${slug} did not return sample.ok === true`);
  }
  return data;
}

function formatUsd(n) {
  if (typeof n !== "number" || Number.isNaN(n)) return "n/a";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: n >= 1000 ? 0 : 2,
  }).format(n);
}

async function main() {
  const startedAt = Date.now();

  const [tokenData, yieldData, ensData] = await Promise.all([
    fetchPreview("token-risk-verdict"),
    fetchPreview("defi-yield-tvl"),
    fetchPreview("ens-basename-resolve"),
  ]);

  const token = tokenData.sample;
  const defi = yieldData.sample;
  const ens = ensData.sample;
  const elapsedMs = Date.now() - startedAt;

  const pToken = tokenData.upgrade?.pricing?.priceUsd ?? 0.005;
  const pYield = yieldData.upgrade?.pricing?.priceUsd ?? 0.003;
  const pEns = ensData.upgrade?.pricing?.priceUsd ?? 0.001;
  const totalPipelineUsd = Number((pToken + pYield + pEns).toFixed(4));

  console.log("======================================================================");
  console.log(" Webin Studio — Autonomous DeFi Risk, Yield & Identity Agent (Live)");
  console.log("======================================================================");
  console.log(`Parallel 3-API Wall Time : ${elapsedMs}ms (zero API keys)`);
  console.log("");

  console.log("1) Pre-Trade Token Risk Verdict (`token-risk-verdict` — $0.005 Base USDC):");
  console.log(
    `   Token    : ${token.name ?? "Base ERC-20"} (${token.symbol ?? token.tokenAddress}) ` +
      `on ${token.chain} (chainId ${token.chainId})`
  );
  console.log(`   Contract : ${token.tokenAddress}`);
  console.log(
    `   Market   : Price ${formatUsd(token.market?.priceUsd)} | ` +
      `Liquidity ${formatUsd(token.market?.liquidityUsd)} | ` +
      `24h Vol ${formatUsd(token.market?.volume24hUsd)}`
  );
  console.log(
    `   Verdict  : ${token.verdict} (riskScore=${token.riskScore}/100, ` +
      `honeypot=${token.security?.isHoneypot}, mintable=${token.security?.isMintable})`
  );
  console.log("");

  console.log("2) Risk-Filtered DeFi Yield & TVL (`defi-yield-tvl` — $0.003 Base USDC):");
  console.log(
    `   Chain TVL: ${defi.chainOverview?.name} ${formatUsd(defi.chainOverview?.tvlUsd)} | ` +
      `Scanned ${defi.summary?.totalPoolsScanned} pools -> ${defi.summary?.matchingPoolsCount} matching`
  );
  for (const pool of (defi.pools ?? []).slice(0, 3)) {
    console.log(
      `   • ${String(pool.project).padEnd(18)} | ${String(pool.symbol).padEnd(10)} | ` +
        `APY ${Number(pool.apy).toFixed(2)}% | TVL ${formatUsd(pool.tvlUsd)} | IL Risk: ${pool.ilRisk}`
    );
  }
  console.log("");

  console.log("3) Counterparty Identity Resolution (`ens-basename-resolve` — $0.001 Base USDC):");
  console.log(`   Name     : ${ens.primaryName} -> ${ens.address}`);
  console.log(
    `   Profiles : twitter=@${ens.records?.twitter ?? "n/a"} | ` +
      `github=${ens.records?.github ?? "n/a"} | ` +
      `bio="${ens.records?.description ?? ""}"`
  );

  const safeToRoute =
    token.verdict !== "HIGH_RISK" &&
    token.verdict !== "DANGER" &&
    token.security?.isHoneypot === false &&
    ens.resolved === true &&
    (defi.pools?.length ?? 0) > 0;

  console.log("");
  console.log("----------------------------------------------------------------------");
  console.log(" Autonomous Agent Decision & Unit Economics");
  console.log("----------------------------------------------------------------------");
  console.log(`Pre-Trade Gate  : ${safeToRoute ? "PASS — READY TO ROUTE" : "HOLD — REVIEW SIGNALS"}`);
  console.log(
    `Full x402 Cost  : $${totalPipelineUsd.toFixed(3)} Base Mainnet USDC per 3-API run ` +
      `($${pToken} + $${pYield} + $${pEns})`
  );
  console.log(`MCPize Pro Rail : 50 Free Calls/mo -> $9/mo Stripe Pro (1,000 calls/mo): ${MCPIZE_URL}`);
  console.log(`Direct x402 Docs: ${BASE}/llms.txt`);

  console.log("");
  console.log(
    JSON.stringify({
      ok: true,
      example: "04_defi_token_risk_and_yield_agent",
      tokenAddress: token.tokenAddress,
      tokenSymbol: token.symbol ?? null,
      tokenVerdict: token.verdict,
      defiPoolsReturned: (defi.pools ?? []).length,
      ensResolved: ens.resolved,
      ensPrimaryName: ens.primaryName,
      safeToRoute,
      totalPipelinePriceUsd: totalPipelineUsd,
    })
  );
}

main().catch((err) => {
  console.error("[ERROR]", err.message);
  process.exit(1);
});
