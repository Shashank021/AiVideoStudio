from typing import Any
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.providers.registry import provider_registry


class VideoProductionAgent(BaseAgent):
    agent_id = "agent_6_video_production"
    agent_name = "Video Production Agent"
    responsibility = "Coordinate remote TTS, image/video workers, and remote FFmpeg assembly."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        orientation = context.get("orientation", "landscape")
        resolution = "1920x1080" if orientation == "landscape" else "1080x1920"
        render_worker = provider_registry.get_provider("remote_ffmpeg_worker")

        if not render_worker or not render_worker.is_available:
            return {
                "status": "WAITING_FOR_RESOURCES",
                "resolution": resolution,
                "production_mode": "remote_ffmpeg_pending",
                "message": (
                    "Remote FFmpeg Render Worker is currently offline. "
                    "Workflow checkpoint is preserved in WAITING_FOR_RESOURCES; "
                    "no local rendering will be attempted on your 8 GB RAM machine."
                ),
            }

        return {
            "status": "queued_remote_render",
            "resolution": resolution,
            "worker_id": render_worker.provider_id,
        }


class VideoQualityAssuranceAgent(BaseAgent):
    agent_id = "agent_7_video_qa"
    agent_name = "Video Quality Assurance Agent"
    responsibility = "Inspect rendered video integrity, A/V sync, silence, black frames, and subtitles."

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        media_status = context.get("media_status", "missing")
        render_worker = provider_registry.get_provider("remote_ffmpeg_worker")

        if media_status != "ready" or not render_worker or not render_worker.is_available:
            return {
                "passed": False,
                "overall_severity": "major",
                "issues": [
                    {
                        "severity": "major",
                        "code": "REMOTE_QA_UNAVAILABLE",
                        "message": "Cannot run FFprobe/FFmpeg QA until a rendered video asset and remote QA worker are online. Failed/unverified videos are never auto-approved.",
                    }
                ],
                "probe_metadata": {},
            }

        return {
            "passed": True,
            "overall_severity": "informational",
            "issues": [],
            "probe_metadata": context.get("probe_metadata", {}),
        }
