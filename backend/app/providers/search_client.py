from datetime import datetime, timezone
from typing import Any
import httpx


async def search_public_sources(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Query free, public, no-key-required authoritative & community sources.

    Returns real URLs, titles, snippets, and access timestamps. Never fabricates citations.
    """
    results: list[dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    async with httpx.AsyncClient(timeout=15.0, headers={"User-Agent": "AIVideoStudio/0.1"}) as client:
        # 1. Wikipedia Opensearch / Query API
        try:
            wiki_resp = await client.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "srlimit": limit,
                    "format": "json",
                },
            )
            if wiki_resp.status_code == 200:
                items = wiki_resp.json().get("query", {}).get("search", [])
                for item in items:
                    title = item.get("title", "")
                    slug = title.replace(" ", "_")
                    results.append(
                        {
                            "title": title,
                            "url": f"https://en.wikipedia.org/wiki/{slug}",
                            "publisher": "Wikipedia",
                            "snippet": item.get("snippet", "").replace('<span class="searchmatch">', "").replace("</span>", ""),
                            "accessed_at": now_iso,
                        }
                    )
        except Exception:
            pass

        # 2. Hacker News Algolia Search API (tech/industry discussions & articles)
        try:
            hn_resp = await client.get(
                "https://hn.algolia.com/api/v1/search",
                params={"query": query, "tags": "story", "hitsPerPage": limit},
            )
            if hn_resp.status_code == 200:
                for hit in hn_resp.json().get("hits", []):
                    url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
                    results.append(
                        {
                            "title": hit.get("title") or "Discussion",
                            "url": url,
                            "publisher": "Hacker News / Linked Article",
                            "snippet": f"Points: {hit.get('points', 0)}, Comments: {hit.get('num_comments', 0)}",
                            "accessed_at": now_iso,
                        }
                    )
        except Exception:
            pass

    return results[: limit * 2]
