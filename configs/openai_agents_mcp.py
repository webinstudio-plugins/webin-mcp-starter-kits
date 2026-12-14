"""
Webin Studio — Streamable HTTP MCP Client Configs for Python AI Agent Frameworks
================================================================================
Works with:
  1. OpenAI Agents SDK (`openai-agents`)
  2. LangGraph / LangChain (`langchain-mcp-adapters`)
  3. CrewAI (`crewai-tools`)
  4. Zero-dependency Python 3.10+ stdlib smoke check (`python configs/openai_agents_mcp.py`)

Payment Rails (Webin Studio — https://mcpize.com/mcp/webin-intelligence-security-suite):
  - Free Discovery & Previews ($0): 2 free MCP tools + 39 free `/v1/preview/*` datasets
  - MCPize Storefront ($0 Free 50 calls/mo | $9/mo Stripe Pro 1,000 calls/mo | x402 USDC)
  - Direct Cloudflare Workers x402 Gateway ($0.001-$0.04/call Base Mainnet USDC, zero API key)
"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

MCPIZE_MCP_URL = "https://webin-intelligence-security-suite.mcpize.run/mcp"
X402_MCP_URL = "https://webinstudio-x402-mcp-gateway.thenthenthen.workers.dev/mcp"


def build_mcp_headers(api_key: str | None = None) -> dict[str, str]:
    """Build standard MCP Streamable HTTP headers (adds Bearer token if MCPIZE_API_KEY is set)."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "webin-mcp-starter-kits/1.0 (+https://github.com/webinstudio-plugins/webin-mcp-starter-kits)",
    }
    token = api_key or os.environ.get("MCPIZE_API_KEY", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


# ---------------------------------------------------------------------------
# 1. OpenAI Agents SDK (pip install openai-agents)
# ---------------------------------------------------------------------------
async def run_openai_agents_example() -> None:
    """Connect OpenAI Agents SDK to Webin Intelligence & Security MCP Suite."""
    from agents import Agent, Runner  # type: ignore[import-not-found]
    from agents.mcp import MCPServerStreamableHttp  # type: ignore[import-not-found]

    async with MCPServerStreamableHttp(
        name="Webin Intelligence & Security Suite",
        params={
            "url": MCPIZE_MCP_URL,
            "headers": build_mcp_headers(),
            "timeout": 15,
        },
        cache_tools_list=True,
    ) as webin_mcp:
        agent = Agent(
            name="Webin Security & Market Analyst",
            instructions=(
                "Use Webin MCP tools to scan untrusted prompts for hidden Unicode "
                "injections, verify Base/EVM token safety, or pull live prediction "
                "market odds and Korea KRX corporate disclosures."
            ),
            mcp_servers=[webin_mcp],
        )
        result = await Runner.run(
            agent,
            "Call webin_free_sample with dataset='prompt-injection-scan' and summarize the findings.",
        )
        print(result.final_output)


# ---------------------------------------------------------------------------
# 2. LangGraph / LangChain (pip install langgraph langchain-mcp-adapters)
# ---------------------------------------------------------------------------
def get_langgraph_mcp_config() -> dict[str, dict[str, Any]]:
    """Return a MultiServerMCPClient config dict ready for LangGraph tool nodes."""
    return {
        "webin_mcpize": {
            "transport": "streamable_http",
            "url": MCPIZE_MCP_URL,
            "headers": build_mcp_headers(),
        },
        "webin_x402_direct": {
            "transport": "streamable_http",
            "url": X402_MCP_URL,
        },
    }


# ---------------------------------------------------------------------------
# 3. CrewAI (pip install crewai crewai-tools mcp)
# ---------------------------------------------------------------------------
def get_crewai_mcp_params(use_mcpize: bool = True) -> dict[str, Any]:
    """Return server_params for `with MCPServerAdapter(server_params) as tools:`."""
    if use_mcpize:
        return {
            "url": MCPIZE_MCP_URL,
            "transport": "streamable-http",
            "headers": build_mcp_headers(),
        }
    return {
        "url": X402_MCP_URL,
        "transport": "streamable-http",
    }


# ---------------------------------------------------------------------------
# 4. Zero-Dependency Live Smoke Test (stdlib only — runs immediately!)
# ---------------------------------------------------------------------------
def mcp_rpc(url: str, method: str, params: dict[str, Any], req_id: int = 1) -> dict[str, Any]:
    """Send a single Streamable HTTP JSON-RPC 2.0 request with zero external dependencies."""
    payload = json.dumps(
        {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers=build_mcp_headers(),
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    target = X402_MCP_URL if not os.environ.get("MCPIZE_API_KEY") else MCPIZE_MCP_URL
    print(f"[Webin MCP Python Quickstart] Connecting to {target}")

    init = mcp_rpc(
        target,
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "webin-python-starter", "version": "1.0.0"},
        },
        req_id=1,
    )
    server_info = init.get("result", {}).get("serverInfo", {})
    print(f"Connected: {server_info.get('name')} v{server_info.get('version')}")

    tools_resp = mcp_rpc(target, "tools/list", {}, req_id=2)
    tools = tools_resp.get("result", {}).get("tools", [])
    print(f"Discovered {len(tools)} MCP tools: {[t['name'] for t in tools[:5]]} ...")

    sample_resp = mcp_rpc(
        target,
        "tools/call",
        {"name": "webin_free_sample", "arguments": {"dataset": "prompt-injection-scan"}},
        req_id=3,
    )
    text_block = sample_resp["result"]["content"][0]["text"]
    parsed = json.loads(text_block)
    sample = parsed.get("sample", {})
    print(
        f"Live prompt-injection-scan preview -> risk_score={sample.get('risk_score')}, "
        f"grade={sample.get('grade')}, findings={sample.get('finding_count')}"
    )


if __name__ == "__main__":
    main()
