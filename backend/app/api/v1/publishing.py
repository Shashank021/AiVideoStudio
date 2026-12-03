from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.publish_supervisor import PublishingAgent, ThumbnailMetadataAgent
from app.api.deps import get_current_user
from app.db.models import Project, PublishingRecord, SocialAccount, User
from app.db.session import get_db

router = APIRouter(prefix="/publishing", tags=["publishing"])


def _owned_project(db: Session, project_id: str, user: User) -> Project:
    proj = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not proj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return proj


class PreparePublishingRequest(BaseModel):
    project_id: str
    job_id: str | None = None
    platform: str = Field(pattern="^(youtube|instagram)$")
    title: str
    summary: str = ""
    provider_id: str = "code_template"


@router.get("/project/{project_id}")
def list_publishing(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    _owned_project(db, project_id, current_user)
    records = (
        db.query(PublishingRecord)
        .filter(PublishingRecord.project_id == project_id)
        .order_by(PublishingRecord.created_at.desc())
        .all()
    )
    accounts = (
        db.query(SocialAccount)
        .filter(SocialAccount.project_id == project_id)
        .all()
    )
    return {
        "records": [
            {
                "id": r.id,
                "platform": r.platform,
                "status": r.status,
                "title": r.title,
                "description": r.description,
                "caption": r.caption,
                "hashtags": r.hashtags_json,
                "pinned_comment": r.pinned_comment,
                "thumbnail_concepts": r.thumbnail_concepts_json,
                "is_approved": r.is_approved,
                "published_url": r.published_url,
                "error_message": r.error_message,
            }
            for r in records
        ],
        "social_accounts": [
            {
                "id": a.id,
                "platform": a.platform,
                "account_name": a.account_name,
                "is_connected": a.is_connected,
            }
            for a in accounts
        ],
    }


@router.post("/prepare", status_code=status.HTTP_201_CREATED)
async def prepare_publishing(
    payload: PreparePublishingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    project = _owned_project(db, payload.project_id, current_user)
    agent = ThumbnailMetadataAgent()
    exec_row = await agent.run(
        db,
        {"title": payload.title, "summary": payload.summary, "provider_id": payload.provider_id},
        project_id=project.id,
        job_id=payload.job_id,
        provider_id=payload.provider_id,
    )
    if exec_row.status == "failed":
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exec_row.error_message)

    out = exec_row.output_json
    rec = PublishingRecord(
        project_id=project.id,
        job_id=payload.job_id,
        platform=payload.platform,
        status="awaiting_approval",
        title=str(out.get("youtube_title", payload.title))[:512],
        description=str(out.get("youtube_description", "")),
        caption=str(out.get("instagram_caption", "")),
        hashtags_json=out.get("instagram_hashtags", []),
        pinned_comment=str(out.get("instagram_pinned_comment", "")),
        keywords_json=out.get("keywords", []),
        thumbnail_concepts_json=out.get("thumbnail_concepts", []),
        is_approved=False,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "status": rec.status, "title": rec.title, "is_approved": rec.is_approved}


@router.post("/{record_id}/approve")
def approve_publishing(
    record_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    rec = (
        db.query(PublishingRecord)
        .join(Project, PublishingRecord.project_id == Project.id)
        .filter(PublishingRecord.id == record_id, Project.owner_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publishing record not found")
    rec.is_approved = True
    rec.status = "approved_ready"
    db.commit()
    return {"id": rec.id, "is_approved": True, "status": rec.status}


@router.post("/{record_id}/publish")
async def publish_record(
    record_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    rec = (
        db.query(PublishingRecord)
        .join(Project, PublishingRecord.project_id == Project.id)
        .filter(PublishingRecord.id == record_id, Project.owner_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publishing record not found")

    account = (
        db.query(SocialAccount)
        .filter(
            SocialAccount.project_id == rec.project_id,
            SocialAccount.platform == rec.platform,
            SocialAccount.is_connected.is_(True),
        )
        .first()
    )

    agent = PublishingAgent()
    exec_row = await agent.run(
        db,
        {
            "is_approved": rec.is_approved,
            "platform": rec.platform,
            "account_connected": bool(account),
        },
        project_id=rec.project_id,
        job_id=rec.job_id,
        provider_id=rec.platform,
    )
    if exec_row.status == "failed":
        rec.error_message = exec_row.error_message
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exec_row.error_message)

    return {"id": rec.id, "status": rec.status, "output": exec_row.output_json}
