from typing import Any
import httpx


async def fetch_free_topic_images(topic: str, limit: int = 5) -> list[dict[str, Any]]:
    """Fetch real, free, CORS-enabled images from Wikimedia Commons (no API key required)."""
    results: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=12.0, headers={"User-Agent": "AIVideoStudio/0.1"}) as client:
        try:
            resp = await client.get(
                "https://commons.wikimedia.org/w/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": f"{topic} filetype:bitmap",
                    "gsrnamespace": 6,
                    "gsrlimit": limit,
                    "prop": "imageinfo",
                    "iiprop": "url|mime",
                    "iiurlwidth": 1280,
                    "format": "json",
                    "origin": "*",
                },
            )
            if resp.status_code == 200:
                pages = resp.json().get("query", {}).get("pages", {})
                for page in pages.values():
                    info = (page.get("imageinfo") or [{}])[0]
                    url = info.get("thumburl") or info.get("url")
                    mime = info.get("mime", "")
                    if url and mime in ("image/jpeg", "image/png", "image/webp"):
                        results.append({"title": page.get("title", ""), "url": url})
        except Exception:
            pass
    return results
