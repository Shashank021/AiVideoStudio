from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse
import httpx
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.providers.llm_client import ProviderUnavailableError, generate_text, parse_json_safe
from app.providers.search_client import search_public_sources


def validate_video_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Invalid video URL. Must start with http:// or https://")
    return url.strip()


async def fetch_accessible_url_metadata(url: str) -> dict[str, Any]:
    """Fetch public oEmbed metadata where supported (e.g., YouTube/Vimeo) without bypassing DRM."""
    validate_video_url(url)
    async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
        if "youtube.com" in url or "youtu.be" in url:
            resp = await client.get(
                "https://www.youtube.com/oembed",
                params={"url": url, "format": "json"},
            )
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "title": data.get("title", ""),
                    "author": data.get("author_name", ""),
                    "thumbnail_url": data.get("thumbnail_url", ""),
                    "provider": "YouTube oEmbed",
                }
    return {"title": "", "author": "", "provider": "direct_url"}


def _code_analyze_video(title: str, transcript: str, target_audience: str) -> dict[str, Any]:
    sentences = [s.strip() for s in transcript.replace("\n", " ").split(".") if s.strip()]
    hook = sentences[0] if sentences else (title or "Direct topic introduction")
    topic = title or (sentences[0][:100] if sentences else "Reference Video")
    return {
        "central_topic": topic,
        "opening_hook": hook,
        "storytelling_structure": "Hook -> Core Explanation -> Key Takeaways" if sentences else "Metadata-based structure",
        "target_audience": target_audience or "General audience",
        "editing_style": "Code-driven clean motion graphics (watermark-free)",
        "key_claims": sentences[:3],
        "research_questions": [topic],
        "analysis_mode": "code_template",
    }


class VideoAnalysisAgent(BaseAgent):
    agent_id = "agent_1_video_analysis"
    agent_name = "Video Analysis Agent"
    responsibility = "Validate reference video source, extract accessible metadata, and analyze structure."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        source_url = context.get("source_url", "")
        transcript = context.get("transcript", "")
        title = context.get("title", "")
        provider_id = context.get("provider_id", "code_template")

        meta: dict[str, Any] = {}
        if source_url:
            meta = await fetch_accessible_url_metadata(source_url)
            title = title or meta.get("title", "")

        if provider_id == "code_template":
            return {
                "metadata": meta,
                "title": title,
                "analysis": _code_analyze_video(title, transcript, context.get("target_audience", "")),
                "provider_warning": "",
            }

        analysis_prompt = (
            f"Analyze this reference video.\nTitle: {title}\nURL: {source_url}\n"
            f"Transcript/Notes: {transcript[:6000]}\n"
            "Return JSON with keys: central_topic, opening_hook, storytelling_structure, "
            "target_audience, editing_style, key_claims (list of strings), research_questions (list of strings)."
        )

        llm_note = ""
        try:
            res = await generate_text(
                analysis_prompt,
                system_prompt="You are a senior video analyst. Return valid JSON only.",
                provider_id=provider_id,
                json_mode=True,
            )
            parsed = parse_json_safe(res["text"])
        except ProviderUnavailableError as exc:
            llm_note = str(exc)
            parsed = _code_analyze_video(title, transcript, context.get("target_audience", ""))

        return {
            "metadata": meta,
            "title": title,
            "analysis": parsed,
            "provider_warning": llm_note,
        }


class ResearchAgent(BaseAgent):
    agent_id = "agent_2_research"
    agent_name = "Research Agent"
    responsibility = "Query public sources, collect verifiable URLs/citations, and synthesize facts."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        topic = context.get("topic", "").strip()
        if not topic:
            raise ValueError("Research topic is required.")
        provider_id = context.get("provider_id", "code_template")

        sources = await search_public_sources(topic, limit=5)
        bullets = [f"• {s['title']} ({s['publisher']}): {s['snippet']}" for s in sources[:5] if s.get("snippet")]
        summary = (
            f"Collected {len(sources)} verified public sources for '{topic}'.\n" + "\n".join(bullets)
            if sources
            else f"No public search hits returned for '{topic}'."
        )
        llm_warning = ""

        if sources and provider_id != "code_template":
            try:
                source_lines = "\n".join(
                    f"- {s['title']} ({s['url']}): {s['snippet']}" for s in sources[:8]
                )
                res = await generate_text(
                    f"Summarize key verified facts and statistics from ONLY these sources:\n{source_lines}",
                    system_prompt="You are a research analyst. Never invent citations.",
                    provider_id=provider_id,
                )
                summary = res["text"]
            except ProviderUnavailableError as exc:
                llm_warning = str(exc)

        return {
            "topic": topic,
            "summary": summary,
            "sources": sources,
            "provider_warning": llm_warning,
        }


class TrendIntelligenceAgent(BaseAgent):
    agent_id = "agent_3_trend_intelligence"
    agent_name = "Trend Intelligence Agent"
    responsibility = "Discover current trend signals and separate verified evidence from AI predictions."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        subject = context.get("subject", "").strip()
        if not subject:
            raise ValueError("Trend subject is required.")
        provider_id = context.get("provider_id", "code_template")

        signals = await search_public_sources(subject, limit=4)
        verified_signals = [
            {
                "title": s["title"],
                "url": s["url"],
                "publisher": s["publisher"],
                "observed_at": s["accessed_at"],
                "evidence": s["snippet"],
            }
            for s in signals
        ]

        ai_predictions: list[str] = []
        llm_warning = ""
        if provider_id == "code_template":
            ai_predictions = [
                f"Short-form 45s breakdown: 'What {subject} means right now'",
                f"Visual explainer: 'Step-by-step guide to {subject}'",
                f"Comparison format: '{subject} myths vs verified facts'",
            ]
        else:
            try:
                res = await generate_text(
                    f"Based on these current signals for '{subject}', list 3 short-form hook/angle predictions as JSON {{\"predictions\": [...]}}:\n"
                    + "\n".join(s["title"] for s in verified_signals[:5]),
                    system_prompt="Return valid JSON with key 'predictions' (array of strings).",
                    provider_id=provider_id,
                    json_mode=True,
                )
                ai_predictions = parse_json_safe(res["text"]).get("predictions", [])
            except ProviderUnavailableError as exc:
                llm_warning = str(exc)

        return {
            "subject": subject,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "verified_signals": verified_signals,
            "ai_predictions": ai_predictions,
            "provider_warning": llm_warning,
        }
