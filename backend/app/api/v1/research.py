from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.analysis_research import (
    ResearchAgent,
    TrendIntelligenceAgent,
    VideoAnalysisAgent,
)
from app.api.deps import get_current_user
from app.db.models import (
    Project,
    ResearchReport,
    ResearchSource,
    TrendReport,
    User,
    VideoAnalysisReport,
    VideoSource,
)
from app.db.session import get_db

router = APIRouter(prefix="/research", tags=["research"])


def _owned_project(db: Session, project_id: str, user: User) -> Project:
    proj = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not proj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return proj


class AnalyzeVideoRequest(BaseModel):
    project_id: str
    source_url: str = ""
    media_asset_id: str | None = None
    title: str = ""
    transcript: str = ""
    provider_id: str = "code_template"


class StartResearchRequest(BaseModel):
    project_id: str
    topic: str = Field(min_length=2, max_length=512)
    provider_id: str = "code_template"


@router.post("/analyze-video", status_code=status.HTTP_201_CREATED)
async def analyze_video(
    payload: AnalyzeVideoRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    project = _owned_project(db, payload.project_id, current_user)
    if not payload.source_url and not payload.media_asset_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either source_url or media_asset_id.",
        )

    agent = VideoAnalysisAgent()
    execution = await agent.run(
        db,
        {
            "source_url": payload.source_url,
            "title": payload.title,
            "transcript": payload.transcript,
            "target_audience": project.target_audience,
            "provider_id": payload.provider_id,
        },
        project_id=project.id,
        provider_id=payload.provider_id,
    )
    if execution.status == "failed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=execution.error_message)

    out = execution.output_json
    source = VideoSource(
        project_id=project.id,
        source_type="url" if payload.source_url else "upload",
        source_url=payload.source_url,
        media_asset_id=payload.media_asset_id,
        title=out.get("title") or payload.title,
        author=out.get("metadata", {}).get("author", ""),
        transcript=payload.transcript,
        metadata_json=out.get("metadata", {}),
    )
    db.add(source)
    db.flush()

    analysis_data = out.get("analysis", {})
    report = VideoAnalysisReport(
        project_id=project.id,
        video_source_id=source.id,
        central_topic=str(analysis_data.get("central_topic", "")),
        opening_hook=str(analysis_data.get("opening_hook", "")),
        storytelling_structure=str(analysis_data.get("storytelling_structure", "")),
        target_audience=str(analysis_data.get("target_audience", "")),
        editing_style=str(analysis_data.get("editing_style", "")),
        report_json=analysis_data,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return {
        "video_source_id": source.id,
        "analysis_report_id": report.id,
        "title": source.title,
        "analysis": report.report_json,
        "provider_warning": out.get("provider_warning", ""),
    }


@router.post("/start", status_code=status.HTTP_201_CREATED)
async def start_research(
    payload: StartResearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    project = _owned_project(db, payload.project_id, current_user)

    research_agent = ResearchAgent()
    r_exec = await research_agent.run(
        db,
        {"topic": payload.topic, "provider_id": payload.provider_id},
        project_id=project.id,
        provider_id=payload.provider_id,
    )
    if r_exec.status == "failed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=r_exec.error_message)

    r_out = r_exec.output_json
    report = ResearchReport(
        project_id=project.id,
        topic=payload.topic,
        summary=r_out.get("summary", ""),
        findings_json={"provider_warning": r_out.get("provider_warning", "")},
    )
    db.add(report)
    db.flush()

    for s in r_out.get("sources", []):
        db.add(
            ResearchSource(
                research_report_id=report.id,
                title=s.get("title", "Source")[:512],
                url=s.get("url", ""),
                publisher=s.get("publisher", ""),
                snippet=s.get("snippet", ""),
            )
        )

    trend_agent = TrendIntelligenceAgent()
    t_exec = await trend_agent.run(
        db,
        {"subject": payload.topic, "provider_id": payload.provider_id},
        project_id=project.id,
        provider_id=payload.provider_id,
    )
    t_out = t_exec.output_json if t_exec.status == "completed" else {}
    trend = TrendReport(
        project_id=project.id,
        subject=payload.topic,
        verified_signals_json=t_out.get("verified_signals", []),
        ai_predictions_json=t_out.get("ai_predictions", []),
    )
    db.add(trend)
    db.commit()

    return {
        "research_report_id": report.id,
        "trend_report_id": trend.id,
        "topic": payload.topic,
        "summary": report.summary,
        "sources_count": len(r_out.get("sources", [])),
        "verified_signals_count": len(t_out.get("verified_signals", [])),
        "provider_warning": r_out.get("provider_warning", ""),
    }


@router.get("/project/{project_id}")
def get_project_research(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    _owned_project(db, project_id, current_user)
    analyses = (
        db.query(VideoAnalysisReport)
        .filter(VideoAnalysisReport.project_id == project_id)
        .order_by(VideoAnalysisReport.created_at.desc())
        .all()
    )
    research = (
        db.query(ResearchReport)
        .filter(ResearchReport.project_id == project_id)
        .order_by(ResearchReport.created_at.desc())
        .all()
    )
    trends = (
        db.query(TrendReport)
        .filter(TrendReport.project_id == project_id)
        .order_by(TrendReport.created_at.desc())
        .all()
    )

    return {
        "video_analyses": [
            {
                "id": a.id,
                "central_topic": a.central_topic,
                "opening_hook": a.opening_hook,
                "report": a.report_json,
                "created_at": a.created_at.isoformat(),
            }
            for a in analyses
        ],
        "research_reports": [
            {
                "id": r.id,
                "topic": r.topic,
                "summary": r.summary,
                "sources": [
                    {"id": s.id, "title": s.title, "url": s.url, "publisher": s.publisher}
                    for s in r.sources
                ],
                "created_at": r.created_at.isoformat(),
            }
            for r in research
        ],
        "trend_reports": [
            {
                "id": t.id,
                "subject": t.subject,
                "verified_signals": t.verified_signals_json,
                "ai_predictions": t.ai_predictions_json,
                "created_at": t.created_at.isoformat(),
            }
            for t in trends
        ],
    }
