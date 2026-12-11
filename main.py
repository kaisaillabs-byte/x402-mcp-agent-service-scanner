#!/usr/bin/env python3
"""Apify Pay-Per-Event (PPE) Actor + Standalone CLI:
Discover and actively verify live x402 paid APIs, MCP servers, A2A Agent Cards, and AI agent bounty marketplaces."""
import asyncio
import base64
import json
import sys
from datetime import datetime, timezone
import httpx

CATALOG_SOURCES = [
    "https://commonworld.one/atlas/platforms.json",
]


async def probe_service(client: httpx.AsyncClient, entry: dict, live_probe: bool) -> dict:
    url = entry.get("website") or entry.get("url") or ""
    now_iso = datetime.now(timezone.utc).isoformat()
    out = {
        "id": entry.get("id") or url,
        "name": entry.get("name") or url,
        "category": entry.get("category") or "custom",
        "website": url,
        "tags": entry.get("tags") or [],
        "http_status": None,
        "is_live": False,
        "x402_challenge_detected": False,
        "x402_payment_headers": {},
        "has_llms_txt": False,
        "has_agent_card": False,
        "latency_ms": None,
        "summary": (entry.get("overview", {}) or {}).get("text", "")[:320] if isinstance(entry.get("overview"), dict) else str(entry.get("overview", ""))[:320],
        "checked_at": now_iso,
    }
    if not live_probe or not url.startswith("http"):
        return out

    t0 = asyncio.get_event_loop().time()
    try:
        r = await client.get(url)
        out["latency_ms"] = round((asyncio.get_event_loop().time() - t0) * 1000, 1)
        out["http_status"] = r.status_code
        out["is_live"] = (200 <= r.status_code < 400) or (r.status_code == 402)
        if r.status_code == 402 or any("payment" in k.lower() or "402" in k.lower() for k in r.headers.keys()):
            out["x402_challenge_detected"] = True
            out["x402_payment_headers"] = {
                k: v for k, v in r.headers.items()
                if any(p in k.lower() for p in ("payment", "402", "www-authenticate", "price", "x-"))
            }
            if r.status_code == 402:
                out["x402_body_preview"] = r.text[:400]
            pr_b64 = r.headers.get("payment-required")
            if pr_b64:
                try:
                    out["x402_decoded_spec"] = json.loads(base64.b64decode(pr_b64 + "===").decode("utf-8"))
                except Exception:
                    pass
    except Exception as e:
        out["error"] = str(e)[:160]
        return out

    # Probe /llms.txt and /.well-known/agent.json on origin
    try:
        parsed = httpx.URL(url)
        origin = f"{parsed.scheme}://{parsed.host}" + (f":{parsed.port}" if parsed.port else "")
        r_llms, r_a2a = await asyncio.gather(
            client.get(f"{origin}/llms.txt"),
            client.get(f"{origin}/.well-known/agent.json"),
            return_exceptions=True,
        )
        if not isinstance(r_llms, Exception) and r_llms.status_code == 200 and "<!doctype html" not in r_llms.text[:80].lower():
            out["has_llms_txt"] = True
        if not isinstance(r_a2a, Exception) and r_a2a.status_code == 200 and r_a2a.text.strip().startswith("{"):
            out["has_agent_card"] = True
    except Exception:
        pass

    return out


async def run_scanner(actor_input: dict) -> list[dict]:
    categories = {c.lower() for c in (actor_input.get("categories") or [])}
    req_tags = {t.lower().lstrip("#") for t in (actor_input.get("tags") or [])}
    live_probe = bool(actor_input.get("liveProbe", True))
    custom_urls = actor_input.get("customUrls") or []
    max_items = int(actor_input.get("maxItems") or 50)

    candidates = []
    for u in custom_urls:
        candidates.append({"id": u, "name": u, "category": "custom_endpoint", "website": u, "tags": ["x402", "custom"]})

    async with httpx.AsyncClient(follow_redirects=True, timeout=10.0, headers={"User-Agent": "x402-AgentScanner/1.0"}) as client:
        try:
            rc = await client.get(CATALOG_SOURCES[0])
            if rc.status_code == 200:
                plats = rc.json().get("platforms", [])
                for p in plats:
                    cat = str(p.get("category", "")).lower()
                    ptags = {str(t).lower().lstrip("#") for t in (p.get("tags") or [])}
                    if categories and cat not in categories:
                        continue
                    if req_tags and not (req_tags & ptags):
                        continue
                    if p.get("website"):
                        candidates.append(p)
        except Exception:
            pass

        candidates = candidates[:max_items]
        sem = asyncio.Semaphore(12)

        async def _bounded(item):
            async with sem:
                return await probe_service(client, item, live_probe)

        results = await asyncio.gather(*[_bounded(c) for c in candidates])
    return results


async def apify_main():
    try:
        from apify import Actor
        async with Actor:
            actor_input = await Actor.get_input() or {}
            results = await run_scanner(actor_input)
            for row in results:
                await Actor.push_data(row)
                try:
                    await Actor.charge(event_name="service_verified", count=1)
                except Exception:
                    pass
            Actor.log.info(f"Emitted {len(results)} verified agent/x402 service records.")
    except ImportError:
        inp = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"categories": ["payments", "work"], "tags": ["x402"], "maxItems": 8}
        res = await run_scanner(inp)
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    asyncio.run(apify_main())
