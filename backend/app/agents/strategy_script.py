from typing import Any
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.providers.llm_client import generate_text, parse_json_safe


def _build_code_ideas(topic: str, audience: str, research_summary: str) -> list[dict[str, Any]]:
    snippet = (research_summary[:180].strip() + "...") if research_summary else f"Key insights on {topic}"
    templates = [
        ("3 Things You Need to Know About {t}", "Fast-paced breakdown", "short", 45),
        ("How {t} Actually Works (Visual Guide)", "Step-by-step explainer", "short", 60),
        ("The Hidden Truth Behind {t}", "Myth vs. reality", "short", 60),
        ("{t}: Complete Beginner-to-Pro Roadmap", "Structured deep dive", "long", 240),
        ("Why {t} Matters Right Now", "Trend & impact analysis", "short", 50),
    ]
    return [
        {
            "title": title_tpl.format(t=topic),
            "topic": topic,
            "content_angle": angle,
            "target_audience": audience or "General audience",
            "hook": f"Most people miss this about {topic} — here is what actually matters.",
            "storytelling_approach": angle,
            "suggested_duration_sec": dur,
            "format_type": fmt,
            "visual_direction": "Kinetic typography, motion graphics cards, and clean subtitles",
            "audience_value": f"Clear, actionable breakdown of {topic}",
            "supporting_research": snippet,
        }
        for title_tpl, angle, fmt, dur in templates
    ]


def _build_code_script(
    title: str,
    angle: str,
    duration_sec: int,
) -> dict[str, Any]:
    hook = f"Let's break down {title} in under {duration_sec} seconds."
    cta = "Follow and subscribe for more data-backed breakdowns."
    per_scene = max(4, duration_sec // 4)
    scenes = [
        {
            "scene_number": 1,
            "duration_sec": per_scene,
            "narration": hook,
            "visual_prompt": f"Bold title card: {title}",
            "video_prompt": "Smooth zoom-in kinetic title",
            "camera_direction": "Slow push-in",
            "on_screen_text": title,
            "sound_effects": "subtle_whoosh",
            "transition": "fade",
            "subtitle_text": hook,
        },
        {
            "scene_number": 2,
            "duration_sec": per_scene,
            "narration": f"First, understand the core idea behind {title}. {angle or 'It starts with clarity.'}",
            "visual_prompt": "Clean dark motion-graphics card with key concept",
            "video_prompt": "Slide-up data card",
            "camera_direction": "Pan left",
            "on_screen_text": "1. The Core Concept",
            "sound_effects": "soft_pop",
            "transition": "slide",
            "subtitle_text": f"1. Understand the core idea behind {title}.",
        },
        {
            "scene_number": 3,
            "duration_sec": per_scene,
            "narration": "Second, focus on practical execution and measurable results over hype.",
            "visual_prompt": "Animated progress bar and highlight callout",
            "video_prompt": "Animated metric highlight",
            "camera_direction": "Static focus",
            "on_screen_text": "2. Practical Execution",
            "sound_effects": "soft_pop",
            "transition": "slide",
            "subtitle_text": "2. Focus on practical execution and real results.",
        },
        {
            "scene_number": 4,
            "duration_sec": max(4, duration_sec - per_scene * 3),
            "narration": cta,
            "visual_prompt": "Outro call-to-action card with brand colors",
            "video_prompt": "Clean fade-out CTA",
            "camera_direction": "Slow pull-out",
            "on_screen_text": "Follow for More",
            "sound_effects": "chime",
            "transition": "fade",
            "subtitle_text": cta,
        },
    ]
    return {"opening_hook": hook, "cta_text": cta, "scenes": scenes, "provider_id": "code_template"}


class ContentStrategyAgent(BaseAgent):
    agent_id = "agent_4_content_strategy"
    agent_name = "Content Strategy Agent"
    responsibility = "Synthesize analysis, research, and trends into 5+ distinct video concepts."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        topic = context.get("topic", "Technology")
        research_summary = context.get("research_summary", "")
        audience = context.get("target_audience", "Creators & builders")
        provider_id = context.get("provider_id", "code_template")

        if provider_id == "code_template":
            return {
                "ideas": _build_code_ideas(topic, audience, research_summary),
                "provider_id": "code_template",
            }

        prompt = (
            f"Create 5 distinct video content concepts for topic '{topic}' aimed at '{audience}'.\n"
            f"Research context: {research_summary[:3000]}\n"
            "Return JSON: {\"ideas\": [{\"title\": str, \"topic\": str, \"content_angle\": str, "
            "\"target_audience\": str, \"hook\": str, \"storytelling_approach\": str, "
            "\"suggested_duration_sec\": int, \"format_type\": \"short\"|\"long\", "
            "\"visual_direction\": str, \"audience_value\": str, \"supporting_research\": str}]}"
        )
        res = await generate_text(
            prompt,
            system_prompt="You are a senior video content strategist. Return valid JSON only.",
            provider_id=provider_id,
            json_mode=True,
        )
        parsed = parse_json_safe(res["text"])
        return {"ideas": parsed.get("ideas", []), "provider_id": res["provider_id"]}


class ScriptwritingAgent(BaseAgent):
    agent_id = "agent_5_scriptwriting"
    agent_name = "Scriptwriting Agent"
    responsibility = "Write production-ready scene-by-scene scripts with visual, audio, and subtitle cues."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        title = context.get("title", "Untitled Video")
        angle = context.get("content_angle", "")
        format_type = context.get("format_type", "short")
        orientation = context.get("orientation", "landscape")
        duration_sec = int(context.get("duration_sec", 60))
        language = context.get("language", "en")
        provider_id = context.get("provider_id", "code_template")

        if provider_id == "code_template":
            return _build_code_script(title, angle, duration_sec)

        prompt = (
            f"Write a {format_type}-form ({orientation}, ~{duration_sec}s, language={language}) video script.\n"
            f"Title: {title}\nAngle: {angle}\n"
            "Return JSON: {\"opening_hook\": str, \"cta_text\": str, \"scenes\": ["
            "{\"scene_number\": int, \"duration_sec\": int, \"narration\": str, "
            "\"visual_prompt\": str, \"video_prompt\": str, \"camera_direction\": str, "
            "\"on_screen_text\": str, \"sound_effects\": str, \"transition\": str, \"subtitle_text\": str}]}"
        )
        res = await generate_text(
            prompt,
            system_prompt="You are an expert video scriptwriter. Return valid JSON only.",
            provider_id=provider_id,
            json_mode=True,
        )
        parsed = parse_json_safe(res["text"])
        return {
            "opening_hook": parsed.get("opening_hook", ""),
            "cta_text": parsed.get("cta_text", ""),
            "scenes": parsed.get("scenes", []),
            "provider_id": res["provider_id"],
        }
