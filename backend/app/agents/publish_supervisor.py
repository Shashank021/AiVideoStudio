from datetime import datetime, timezone
from typing import Any
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.db.models import AgentExecution, ProductionJob, SystemEvent
from app.providers.llm_client import generate_text, parse_json_safe
from app.providers.registry import provider_registry


class ThumbnailMetadataAgent(BaseAgent):
    agent_id = "agent_8_thumbnail_metadata"
    agent_name = "Thumbnail & Metadata Agent"
    responsibility = "Generate 3 thumbnail concepts, YouTube metadata, and Instagram captions/hashtags."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        title = context.get("title", "Video")
        summary = context.get("summary", "")
        provider_id = context.get("provider_id", "code_template")

        if provider_id == "code_template":
            clean_tag = "".join(ch for ch in title.title() if ch.isalnum())[:24] or "VideoStudio"
            return {
                "thumbnail_concepts": [
                    f"Bold high-contrast dark card with headline: '{title[:40]}'",
                    f"Split before/after visual card highlighting key takeaway of {title[:30]}",
                    f"Minimal clean typography thumbnail with accent highlight on '{title[:30]}'",
                ],
                "youtube_title": f"{title} — Complete Breakdown",
                "youtube_description": (
                    f"{title}\n\n{summary[:500] or 'Data-backed visual breakdown produced with clean motion graphics.'}"
                ),
                "keywords": [title, "explainer", "visual guide", "motion graphics"],
                "instagram_caption": f"{title} — full breakdown in under 60 seconds.",
                "instagram_hashtags": [f"#{clean_tag}", "#Explainer", "#Tech", "#Learn"],
                "instagram_pinned_comment": "Which part did you find most useful? Let us know below.",
            }

        prompt = (
            f"Generate publishing metadata for video '{title}'. Summary: {summary[:2000]}\n"
            "Return JSON: {\"thumbnail_concepts\": [str, str, str], \"youtube_title\": str, "
            "\"youtube_description\": str, \"keywords\": [str], \"instagram_caption\": str, "
            "\"instagram_hashtags\": [str], \"instagram_pinned_comment\": str}"
        )
        res = await generate_text(
            prompt,
            system_prompt="You are a social media growth specialist. Return valid JSON only.",
            provider_id=provider_id,
            json_mode=True,
        )
        parsed = parse_json_safe(res["text"])
        return parsed


class PublishingAgent(BaseAgent):
    agent_id = "agent_9_publishing"
    agent_name = "Publishing Agent"
    responsibility = "Publish explicitly approved videos to YouTube Data API & Instagram Graph API."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        is_approved = bool(context.get("is_approved", False))
        platform = context.get("platform", "")
        account_connected = bool(context.get("account_connected", False))

        if not is_approved:
            raise PermissionError("Explicit user approval is mandatory before publishing.")
        if not account_connected:
            raise RuntimeError(
                f"No connected {platform} account with OAuth credentials found. "
                "Connect an official platform account in Settings/Publishing first. Never simulating uploads."
            )

        return {
            "platform": platform,
            "status": "ready_for_official_api_upload",
            "note": "Official OAuth upload endpoint ready when platform tokens are supplied.",
        }


class SupervisorAgent(BaseAgent):
    agent_id = "agent_10_supervisor"
    agent_name = "Supervisor Agent"
    responsibility = "Monitor real agent health, active workflows, errors, and execute safe recovery."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        total_jobs = db.query(ProductionJob).count()
        failed_jobs = db.query(ProductionJob).filter(ProductionJob.workflow_state == "FAILED").count()
        waiting_jobs = db.query(ProductionJob).filter(
            ProductionJob.workflow_state == "WAITING_FOR_RESOURCES"
        ).count()
        recent_failures = (
            db.query(AgentExecution)
            .filter(AgentExecution.status == "failed")
            .order_by(AgentExecution.started_at.desc())
            .limit(10)
            .all()
        )
        providers = provider_registry.list_providers()
        online_count = sum(1 for p in providers if p.is_available)

        recommendations: list[str] = []
        if online_count == 0:
            recommendations.append(
                "No remote LLM providers are configured. Add a free-tier API key in backend/.env."
            )
        if waiting_jobs > 0:
            recommendations.append(
                f"{waiting_jobs} job(s) are paused in WAITING_FOR_RESOURCES awaiting remote render/GPU worker."
            )
        if failed_jobs > 0:
            recommendations.append(f"{failed_jobs} failed job(s) require inspection.")

        db.add(
            SystemEvent(
                event_type="supervisor_health_scan",
                severity="info",
                source=self.agent_id,
                message=f"Supervisor scan complete: {total_jobs} jobs, {online_count} providers online.",
                details_json={"waiting_jobs": waiting_jobs, "failed_jobs": failed_jobs},
            )
        )
        db.commit()

        return {
            "scanned_at": datetime.now(timezone.utc).isoformat(),
            "total_jobs": total_jobs,
            "waiting_for_resources": waiting_jobs,
            "failed_jobs": failed_jobs,
            "online_providers": online_count,
            "recent_agent_failures": [
                {"execution_id": f.id, "agent_id": f.agent_id, "error": f.error_message}
                for f in recent_failures
            ],
            "recommendations": recommendations,
        }
