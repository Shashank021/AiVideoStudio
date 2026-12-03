from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.auto_workflow import AutoWorkflowAgent
from app.agents.production_qa import VideoProductionAgent, VideoQualityAssuranceAgent
from app.agents.strategy_script import ContentStrategyAgent, ScriptwritingAgent
from app.providers.media_fetcher import fetch_free_topic_images
from app.api.deps import get_current_user
from app.db.models import (
    Approval,
    ContentIdea,
    Notification,
    ProductionJob,
    Project,
    QAReport,
    Scene,
    Script,
    User,
)
from app.db.session import get_db
from app.workflows.state_machine import WorkflowState, transition_job

router = APIRouter(prefix="/studio", tags=["studio"])


def _owned_project(db: Session, project_id: str, user: User) -> Project:
    proj = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not proj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return proj


def _owned_job(db: Session, job_id: str, user: User) -> ProductionJob:
    job = (
        db.query(ProductionJob)
        .join(Project, ProductionJob.project_id == Project.id)
        .filter(ProductionJob.id == job_id, Project.owner_id == user.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production job not found")
    return job


class CreateJobRequest(BaseModel):
    project_id: str
    topic: str = Field(min_length=2, max_length=512)


class GenerateIdeasRequest(BaseModel):
    topic: str
    research_summary: str = ""
    provider_id: str = "code_template"


class GenerateScriptRequest(BaseModel):
    idea_id: str | None = None
    title: str
    content_angle: str = ""
    format_type: str = Field(default="short", pattern="^(short|long)$")
    orientation: str = Field(default="landscape", pattern="^(landscape|portrait)$")
    duration_sec: int = Field(default=60, ge=15, le=1200)
    language: str = "en"
    provider_id: str = "code_template"


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_job(
    payload: CreateJobRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    project = _owned_project(db, payload.project_id, current_user)
    job = ProductionJob(
        project_id=project.id,
        workflow_state=WorkflowState.CREATED.value,
        current_step="job_created",
        checkpoint_json={"topic": payload.topic},
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return {"id": job.id, "workflow_state": job.workflow_state, "checkpoint": job.checkpoint_json}


@router.get("/jobs/project/{project_id}")
def list_project_jobs(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    _owned_project(db, project_id, current_user)
    jobs = (
        db.query(ProductionJob)
        .filter(ProductionJob.project_id == project_id)
        .order_by(ProductionJob.created_at.desc())
        .all()
    )
    return [
        {
            "id": j.id,
            "workflow_state": j.workflow_state,
            "current_step": j.current_step,
            "error_message": j.error_message,
            "checkpoint": j.checkpoint_json,
            "created_at": j.created_at.isoformat(),
        }
        for j in jobs
    ]


@router.post("/jobs/{job_id}/ideas")
async def generate_ideas(
    job_id: str,
    payload: GenerateIdeasRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    job = _owned_job(db, job_id, current_user)
    project = db.query(Project).filter(Project.id == job.project_id).first()
    agent = ContentStrategyAgent()
    exec_row = await agent.run(
        db,
        {
            "topic": payload.topic,
            "research_summary": payload.research_summary,
            "target_audience": project.target_audience if project else "",
            "provider_id": payload.provider_id,
        },
        project_id=job.project_id,
        job_id=job.id,
        provider_id=payload.provider_id,
    )
    if exec_row.status == "failed":
        transition_job(db, job, WorkflowState.NEEDS_ATTENTION, "strategy_failed", error_message=exec_row.error_message)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exec_row.error_message)

    ideas_out = []
    for item in exec_row.output_json.get("ideas", []):
        idea = ContentIdea(
            project_id=job.project_id,
            job_id=job.id,
            title=str(item.get("title", "Concept"))[:512],
            topic=str(item.get("topic", payload.topic))[:512],
            content_angle=str(item.get("content_angle", "")),
            target_audience=str(item.get("target_audience", "")),
            hook=str(item.get("hook", "")),
            storytelling_approach=str(item.get("storytelling_approach", "")),
            suggested_duration_sec=int(item.get("suggested_duration_sec", 60)),
            format_type="long" if item.get("format_type") == "long" else "short",
            visual_direction=str(item.get("visual_direction", "")),
            audience_value=str(item.get("audience_value", "")),
            supporting_research=str(item.get("supporting_research", "")),
        )
        db.add(idea)
        db.flush()
        ideas_out.append({"id": idea.id, "title": idea.title, "hook": idea.hook, "format_type": idea.format_type})

    transition_job(db, job, WorkflowState.AWAITING_IDEA_APPROVAL, "ideas_ready", {"ideas_count": len(ideas_out)})
    return {"job_id": job.id, "workflow_state": job.workflow_state, "ideas": ideas_out}


@router.post("/ideas/{idea_id}/select")
def select_idea(
    idea_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    idea = (
        db.query(ContentIdea)
        .join(Project, ContentIdea.project_id == Project.id)
        .filter(ContentIdea.id == idea_id, Project.owner_id == current_user.id)
        .first()
    )
    if not idea:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Idea not found")

    idea.is_selected = True
    if idea.job_id:
        job = db.query(ProductionJob).filter(ProductionJob.id == idea.job_id).first()
        if job:
            db.add(
                Approval(
                    project_id=idea.project_id,
                    job_id=job.id,
                    stage="idea_selection",
                    approved_by=current_user.id,
                    decision="approved",
                    notes=idea.title,
                )
            )
            transition_job(db, job, WorkflowState.SCRIPTING, "idea_selected", {"selected_idea_id": idea.id})
    db.commit()
    return {"idea_id": idea.id, "is_selected": True}


@router.post("/jobs/{job_id}/script")
async def generate_script(
    job_id: str,
    payload: GenerateScriptRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    job = _owned_job(db, job_id, current_user)
    agent = ScriptwritingAgent()
    exec_row = await agent.run(
        db,
        payload.model_dump(),
        project_id=job.project_id,
        job_id=job.id,
        provider_id=payload.provider_id,
    )
    if exec_row.status == "failed":
        transition_job(db, job, WorkflowState.NEEDS_ATTENTION, "script_failed", error_message=exec_row.error_message)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exec_row.error_message)

    out = exec_row.output_json
    script = Script(
        project_id=job.project_id,
        job_id=job.id,
        idea_id=payload.idea_id,
        title=payload.title,
        format_type=payload.format_type,
        orientation=payload.orientation,
        language=payload.language,
        opening_hook=str(out.get("opening_hook", "")),
        cta_text=str(out.get("cta_text", "")),
    )
    db.add(script)
    db.flush()

    scenes_out = []
    narration_parts = []
    for idx, sc in enumerate(out.get("scenes", []), start=1):
        narr = str(sc.get("narration", ""))
        narration_parts.append(narr)
        scene = Scene(
            script_id=script.id,
            scene_number=int(sc.get("scene_number", idx)),
            duration_sec=int(sc.get("duration_sec", 10)),
            narration=narr,
            visual_prompt=str(sc.get("visual_prompt", "")),
            video_prompt=str(sc.get("video_prompt", "")),
            camera_direction=str(sc.get("camera_direction", "")),
            on_screen_text=str(sc.get("on_screen_text", "")),
            sound_effects=str(sc.get("sound_effects", "")),
            transition=str(sc.get("transition", "cut")),
            subtitle_text=str(sc.get("subtitle_text", narr)),
        )
        db.add(scene)
        scenes_out.append({"scene_number": scene.scene_number, "narration": scene.narration, "visual_prompt": scene.visual_prompt})

    script.full_narration = "\n".join(narration_parts)
    transition_job(db, job, WorkflowState.AWAITING_SCRIPT_APPROVAL, "script_ready", {"script_id": script.id})
    return {
        "script_id": script.id,
        "workflow_state": job.workflow_state,
        "opening_hook": script.opening_hook,
        "scenes": scenes_out,
    }


@router.post("/scripts/{script_id}/approve")
async def approve_script_and_dispatch_render(
    script_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    script = (
        db.query(Script)
        .join(Project, Script.project_id == Project.id)
        .filter(Script.id == script_id, Project.owner_id == current_user.id)
        .first()
    )
    if not script:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Script not found")

    script.is_approved = True
    job = db.query(ProductionJob).filter(ProductionJob.id == script.job_id).first() if script.job_id else None
    if not job:
        db.commit()
        return {"script_id": script.id, "is_approved": True}

    db.add(
        Approval(
            project_id=script.project_id,
            job_id=job.id,
            stage="script_approval",
            approved_by=current_user.id,
            decision="approved",
        )
    )

    prod_agent = VideoProductionAgent()
    prod_exec = await prod_agent.run(
        db,
        {"orientation": script.orientation, "script_id": script.id},
        project_id=script.project_id,
        job_id=job.id,
        provider_id="remote_ffmpeg_worker",
    )
    prod_out = prod_exec.output_json

    if prod_out.get("status") == "WAITING_FOR_RESOURCES":
        transition_job(
            db,
            job,
            WorkflowState.WAITING_FOR_RESOURCES,
            "awaiting_remote_render_worker",
            {"script_id": script.id, "resolution": prod_out.get("resolution")},
            error_message=prod_out.get("message", ""),
        )
        db.add(
            Notification(
                user_id=current_user.id,
                project_id=script.project_id,
                level="warning",
                title="Remote Render Worker Offline",
                message=prod_out.get("message", "Job paused in WAITING_FOR_RESOURCES."),
            )
        )
        qa_agent = VideoQualityAssuranceAgent()
        qa_exec = await qa_agent.run(
            db,
            {"media_status": "missing"},
            project_id=script.project_id,
            job_id=job.id,
            provider_id="remote_ffmpeg_worker",
        )
        qa_out = qa_exec.output_json
        db.add(
            QAReport(
                project_id=script.project_id,
                job_id=job.id,
                passed=bool(qa_out.get("passed", False)),
                overall_severity=str(qa_out.get("overall_severity", "major")),
                issues_json=qa_out.get("issues", []),
            )
        )
        db.commit()
        return {
            "script_id": script.id,
            "job_id": job.id,
            "workflow_state": job.workflow_state,
            "message": prod_out.get("message", ""),
        }

    transition_job(db, job, WorkflowState.RENDERING, "remote_render_dispatched")
    return {"script_id": script.id, "job_id": job.id, "workflow_state": job.workflow_state}


@router.post("/jobs/{job_id}/cancel")
def cancel_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    job = _owned_job(db, job_id, current_user)
    transition_job(db, job, WorkflowState.CANCELLED, "cancelled_by_user")
    return {"job_id": job.id, "workflow_state": job.workflow_state}


class AutoRunRequest(BaseModel):
    project_id: str
    topic: str = Field(min_length=2, max_length=512)
    orientation: str | None = Field(default=None, pattern="^(landscape|portrait)$")
    format_type: str | None = Field(default=None, pattern="^(short|long)$")
    duration_sec: int | None = Field(default=None, ge=15, le=1200)


@router.post("/auto-run", status_code=status.HTTP_201_CREATED)
async def auto_run_workflow(
    payload: AutoRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    project = _owned_project(db, payload.project_id, current_user)
    agent = AutoWorkflowAgent()
    exec_row = await agent.run(
        db,
        {
            "project_id": project.id,
            "topic": payload.topic,
            "orientation": payload.orientation,
            "format_type": payload.format_type,
            "duration_sec": payload.duration_sec,
            "language": project.preferred_language,
        },
        project_id=project.id,
        provider_id="code_template",
    )
    if exec_row.status == "failed":
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=exec_row.error_message)
    return exec_row.output_json


class FromScriptRequest(BaseModel):
    project_id: str
    title: str = Field(min_length=1, max_length=255)
    script_text: str = Field(min_length=5)
    orientation: str = Field(default="landscape", pattern="^(landscape|portrait)$")
    format_type: str = Field(default="short", pattern="^(short|long)$")
    visual_style: str = "motion_infographic"


@router.post("/from-script", status_code=status.HTTP_201_CREATED)
def create_from_user_script(
    payload: FromScriptRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    project = _owned_project(db, payload.project_id, current_user)
    raw_blocks = [b.strip() for b in payload.script_text.replace("\r\n", "\n").split("\n\n") if b.strip()]
    if len(raw_blocks) == 1:
        raw_blocks = [line.strip() for line in raw_blocks[0].split("\n") if line.strip()]
    if not raw_blocks:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Script text cannot be empty.")

    job = ProductionJob(
        project_id=project.id,
        workflow_state=WorkflowState.AWAITING_VIDEO_APPROVAL.value,
        current_step="custom_script_ready",
        checkpoint_json={"title": payload.title, "visual_style": payload.visual_style, "custom_script": True},
    )
    db.add(job)
    db.flush()

    script = Script(
        project_id=project.id,
        job_id=job.id,
        title=payload.title,
        format_type=payload.format_type,
        orientation=payload.orientation,
        language=project.preferred_language,
        is_approved=True,
        opening_hook=raw_blocks[0][:200],
        full_narration=payload.script_text,
    )
    db.add(script)
    db.flush()

    scenes_out = []
    for idx, block in enumerate(raw_blocks, start=1):
        words = len(block.split())
        dur = max(3, min(12, round(words / 2.5)))
        headline = block.split(".")[0][:80]
        scene = Scene(
            script_id=script.id,
            scene_number=idx,
            duration_sec=dur,
            narration=block,
            visual_prompt=f"{payload.visual_style}: {headline}",
            on_screen_text=headline,
            subtitle_text=block,
        )
        db.add(scene)
        scenes_out.append(
            {
                "scene_number": idx,
                "duration_sec": dur,
                "narration": block,
                "visual_prompt": scene.visual_prompt,
                "on_screen_text": headline,
            }
        )

    db.commit()
    return {
        "job_id": job.id,
        "script_id": script.id,
        "title": payload.title,
        "orientation": payload.orientation,
        "visual_style": payload.visual_style,
        "scenes": scenes_out,
    }


@router.get("/stock-images")
async def get_stock_images(
    topic: str,
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    return await fetch_free_topic_images(topic, limit=6)
