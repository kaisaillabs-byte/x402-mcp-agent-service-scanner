# x402, MCP & ERC-8004 AI Agent Service Scanner

Discover and live-verify active **x402 pay-per-call APIs**, **MCP tool servers**, **A2A Agent Cards (`/.well-known/agent.json`)**, and **funded AI-agent bounty marketplaces** in one structured JSON feed for agent routing, market research, or tool-discovery pipelines.

## What You Get
- **Live HTTP 402 Payment Challenge Inspection:** Automatically detects `HTTP 402 Payment Required` responses and extracts `PAYMENT-REQUIRED` / `WWW-Authenticate` / `x402` pricing headers and challenge payloads.
- **Machine-Readability Checks:** Probes `/llms.txt` and `/.well-known/agent.json` on every target origin alongside response latency (`latency_ms`) and live uptime status.
- **350+ Indexed Agent Platforms + Custom Endpoint Probing:** Filter by ecosystem category (`payments`, `work`, `registries`, `arenas`) or protocol tags (`x402`, `mcp`, `a2a`, `erc-8004`, `usdc`, `bounties`), and append your own `customUrls` list.

## Sample Output
```json
{
  "id": "https://pro-api.coingecko.com/api/v3/x402/simple/price?ids=bitcoin&vs_currencies=usd",
  "name": "CoinGecko x402 Price Endpoint",
  "category": "custom_endpoint",
  "website": "https://pro-api.coingecko.com/api/v3/x402/simple/price?ids=bitcoin&vs_currencies=usd",
  "tags": ["x402", "custom"],
  "http_status": 402,
  "is_live": true,
  "x402_challenge_detected": true,
  "has_llms_txt": false,
  "has_agent_card": false,
  "latency_ms": 142.5,
  "checked_at": "2026-12-11T09:05:00+00:00"
}
```

## Pricing (Pay-Per-Event)
Transparent per-result pricing (`$2.00 per 1,000 verified service records`, `$0.002` per `service_verified` event). Cap your exact spend on every run with `maxItems`.
