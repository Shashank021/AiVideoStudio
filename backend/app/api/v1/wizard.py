from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.analysis_research import fetch_accessible_url_metadata
from app.agents.strategy_script import _build_code_ideas, _build_code_script
from app.api.deps import get_or_create_default_user
from app.db.models import ProductionJob, Project, Scene, Script, SystemEvent
from app.db.session import get_db
from app.providers.media_fetcher import fetch_free_topic_images
from app.providers.search_client import search_public_sources
from app.services.trainer_bot import trainer_bot
from app.workflows.state_machine import WorkflowState, transition_job

router = APIRouter(prefix="/wizard", tags=["wizard"])


def _get_or_create_default_project(db: Session) -> Project:
    user = get_or_create_default_user(db)
    project = (
        db.query(Project)
        .filter(Project.owner_id == user.id, Project.is_archived.is_(False))
        .order_by(Project.created_at.desc())
        .first()
    )
    if not project:
        project = Project(
            owner_id=user.id,
            name="AI Video Studio Workspace",
            description="Default zero-login workspace",
        )
        db.add(project)
        db.commit()
        db.refresh(project)
    return project


class AnalyzeInputRequest(BaseModel):
    mode: str = Field(pattern="^(link|script)$")
    video_url: str = ""
    title: str = ""
    script_text: str = ""


class PrepareVideoRequest(BaseModel):
    job_id: str
    chosen_angle: str = ""
    user_instruction: str = ""
    visual_style: str = "motion_infographic"
    orientation: str = Field(default="landscape", pattern="^(landscape|portrait)$")


class ReviseVideoRequest(BaseModel):
    job_id: str
    feedback: str = Field(min_length=2)
    visual_style: Optional[str] = None
    orientation: Optional[str] = Field(default=None, pattern="^(landscape|portrait)$")


@router.post("/analyze")
async def wizard_analyze(
    payload: AnalyzeInputRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = _get_or_create_default_project(db)

    if payload.mode == "link":
        if not payload.video_url.strip():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a video link.")
        try:
            meta = await fetch_accessible_url_metadata(payload.video_url)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
        detected_title = payload.title.strip() or meta.get("title") or "Video Topic"
        source_summary = f"Video Link: {payload.video_url} ({meta.get('provider', 'URL')})"
    else:
        if not payload.script_text.strip():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please write or paste your script.")
        first_line = payload.script_text.strip().splitlines()[0][:80]
        detected_title = payload.title.strip() or first_line
        source_summary = payload.script_text.strip()

    # Fetch real live internet trends + HD images (zero API keys)
    trending_hits = await search_public_sources(detected_title, limit=4)
    hd_images = await fetch_free_topic_images(detected_title, limit=6)
    suggestions = _build_code_ideas(detected_title, "General", source_summary)

    job = ProductionJob(
        project_id=project.id,
        workflow_state=WorkflowState.AWAITING_IDEA_APPROVAL.value,
        current_step="wizard_analyzed",
        checkpoint_json={
            "mode": payload.mode,
            "title": detected_title,
            "script_text": payload.script_text,
            "video_url": payload.video_url,
            "hd_images": hd_images,
        },
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    return {
        "job_id": job.id,
        "project_id": project.id,
        "title": detected_title,
        "analysis": {
            "summary": source_summary[:300],
            "detected_topic": detected_title,
            "hook": suggestions[0]["hook"] if suggestions else detected_title,
        },
        "trending": [
            {"title": t["title"], "url": t["url"], "publisher": t["publisher"]}
            for t in trending_hits[:5]
        ],
        "suggestions": [
            {
                "title": s["title"],
                "angle": s["content_angle"],
                "format_type": s["format_type"],
                "duration_sec": s["suggested_duration_sec"],
            }
            for s in suggestions
        ],
        "images": hd_images,
    }


def _scenes_from_text_or_title(
    title: str,
    script_text: str,
    chosen_angle: str,
    user_instruction: str,
) -> list[dict[str, Any]]:
    if script_text.strip():
        blocks = [b.strip() for b in script_text.replace("\r\n", "\n").split("\n\n") if b.strip()]
        if len(blocks) == 1:
            blocks = [line.strip() for line in blocks[0].split("\n") if line.strip()]
        scenes = []
        for idx, b in enumerate(blocks, start=1):
            headline = b.split(".")[0][:80]
            scenes.append(
                {
                    "scene_number": idx,
                    "duration_sec": max(3, min(8, round(len(b.split()) / 2.5))),
                    "narration": b,
                    "on_screen_text": headline,
                    "visual_prompt": user_instruction or headline,
                }
            )
        return scenes

    generated = _build_code_script(title, f"{chosen_angle}. {user_instruction}".strip(), 40)
    return generated["scenes"]


@router.post("/prepare-video")
def wizard_prepare_video(
    payload: PrepareVideoRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    job = db.query(ProductionJob).filter(ProductionJob.id == payload.job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    cp = dict(job.checkpoint_json or {})
    title = cp.get("title", "My Video")
    script_text = cp.get("script_text", "")
    scenes = _scenes_from_text_or_title(
        title, script_text, payload.chosen_angle, payload.user_instruction
    )

    script = Script(
        project_id=job.project_id,
        job_id=job.id,
        title=title,
        orientation=payload.orientation,
        format_type="short",
        is_approved=True,
    )
    db.add(script)
    db.flush()

    for sc in scenes:
        db.add(
            Scene(
                script_id=script.id,
                scene_number=int(sc["scene_number"]),
                duration_sec=int(sc.get("duration_sec", 4)),
                narration=sc["narration"],
                on_screen_text=sc.get("on_screen_text", title),
                visual_prompt=sc.get("visual_prompt", ""),
                subtitle_text=sc["narration"],
            )
        )

    transition_job(
        db,
        job,
        WorkflowState.AWAITING_VIDEO_APPROVAL,
        "wizard_video_ready",
        {
            "script_id": script.id,
            "visual_style": payload.visual_style,
            "orientation": payload.orientation,
            "scenes": scenes,
        },
    )

    return {
        "job_id": job.id,
        "project_id": job.project_id,
        "script_id": script.id,
        "title": title,
        "visual_style": payload.visual_style,
        "orientation": payload.orientation,
        "scenes": scenes,
    }


@router.post("/revise")
def wizard_revise_video(
    payload: ReviseVideoRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    job = db.query(ProductionJob).filter(ProductionJob.id == payload.job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    cp = dict(job.checkpoint_json or {})
    fb = payload.feedback.lower()
    style = payload.visual_style or cp.get("visual_style", "motion_infographic")
    orientation = payload.orientation or cp.get("orientation", "landscape")

    # Apply smart code-based interpretation of user feedback
    if "sketch" in fb or "whiteboard" in fb:
        style = "whiteboard_sketch"
    elif "typo" in fb or "text" in fb:
        style = "kinetic_typography"
    elif "cinema" in fb or "story" in fb:
        style = "cinematic_story"
    elif "neon" in fb or "reel" in fb:
        style = "neon_cyber"

    if "vertical" in fb or "portrait" in fb or "9:16" in fb or "short" in fb:
        orientation = "portrait"
    elif "wide" in fb or "landscape" in fb or "16:9" in fb:
        orientation = "landscape"

    scenes = list(cp.get("scenes", []))
    if "fast" in fb or "quick" in fb:
        for sc in scenes:
            sc["duration_sec"] = max(2, int(sc.get("duration_sec", 4)) - 1)
    elif "slow" in fb:
        for sc in scenes:
            sc["duration_sec"] = min(8, int(sc.get("duration_sec", 4)) + 1)

    db.add(
        SystemEvent(
            event_type="wizard_revision_applied",
            severity="info",
            source="revision_agent",
            message=f"Applied revision '{payload.feedback}' -> style={style}, orientation={orientation}",
            details_json={"job_id": job.id},
        )
    )
    transition_job(
        db,
        job,
        WorkflowState.AWAITING_VIDEO_APPROVAL,
        "wizard_revised",
        {"visual_style": style, "orientation": orientation, "scenes": scenes},
    )

    return {
        "job_id": job.id,
        "project_id": job.project_id,
        "title": cp.get("title", "Revised Video"),
        "visual_style": style,
        "orientation": orientation,
        "scenes": scenes,
        "applied_note": f"Updated based on your feedback: '{payload.feedback}'",
    }


@router.post("/thumbnails")
def wizard_generate_thumbnails(
    job_id: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    job = db.query(ProductionJob).filter(ProductionJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    cp = dict(job.checkpoint_json or {})
    title = cp.get("title", "AI Video")
    images = cp.get("hd_images", [])

    concepts = [
        {
            "id": 1,
            "headline": title[:48],
            "badge": "FEATURED GUIDE",
            "accent": "#38bdf8",
            "bg_image": images[0]["url"] if len(images) > 0 else None,
        },
        {
            "id": 2,
            "headline": f"WHY {title[:38].upper()}",
            "badge": "MUST WATCH",
            "accent": "#f59e0b",
            "bg_image": images[1]["url"] if len(images) > 1 else (images[0]["url"] if images else None),
        },
        {
            "id": 3,
            "headline": title[:42],
            "badge": "EXPLAINED",
            "accent": "#10b981",
            "bg_image": images[2]["url"] if len(images) > 2 else (images[0]["url"] if images else None),
        },
    ]
    return {"job_id": job.id, "title": title, "thumbnails": concepts}


@router.get("/master-agent")
def master_agent_status(db: Session = Depends(get_db)) -> dict[str, Any]:
    return trainer_bot.status(db)


@router.post("/master-agent/train")
async def master_agent_train_now(db: Session = Depends(get_db)) -> dict[str, Any]:
    await trainer_bot.run_cycle_async(db)
    return trainer_bot.status(db)
