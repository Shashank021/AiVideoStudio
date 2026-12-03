from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.models import MediaAsset, Notification, ProductionJob, Project, SystemEvent, User
from app.db.session import get_db
from app.providers.registry import provider_registry

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health")
def system_health(db: Session = Depends(get_db)) -> dict:
    db_ok = False
    db_error = ""
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        db_error = str(exc)

    providers = provider_registry.list_providers()
    online_providers = sum(1 for p in providers if p.is_available)

    return {
        "status": "healthy" if db_ok else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "architecture": "cloud-first",
        "database": {
            "connected": db_ok,
            "mode": "supabase_postgresql" if settings.is_cloud_database else "sqlite_dev_fallback",
            "error": db_error or None,
        },
        "storage": {
            "provider": "supabase_storage",
            "configured": settings.is_supabase_storage_configured,
            "bucket": settings.SUPABASE_STORAGE_BUCKET,
        },
        "providers": {
            "total": len(providers),
            "online": online_providers,
        },
    }


@router.get("/providers")
def list_providers() -> dict:
    return {
        "free_first_policy": True,
        "never_auto_switch_to_paid": True,
        "providers": [p.model_dump() for p in provider_registry.list_providers()],
    }


@router.get("/dashboard")
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    projects_q = db.query(Project).filter(Project.owner_id == current_user.id, Project.is_archived.is_(False))
    total_projects = projects_q.count()

    jobs_q = db.query(ProductionJob).join(Project, ProductionJob.project_id == Project.id).filter(
        Project.owner_id == current_user.id
    )
    active_jobs = jobs_q.filter(
        ProductionJob.workflow_state.notin_(["COMPLETED", "FAILED", "CANCELLED"])
    ).count()
    awaiting_approval = jobs_q.filter(
        ProductionJob.workflow_state.in_(
            [
                "AWAITING_IDEA_APPROVAL",
                "AWAITING_SCRIPT_APPROVAL",
                "AWAITING_VIDEO_APPROVAL",
                "AWAITING_PUBLISH_APPROVAL",
            ]
        )
    ).count()
    failed_tasks = jobs_q.filter(ProductionJob.workflow_state == "FAILED").count()
    waiting_for_resources = jobs_q.filter(ProductionJob.workflow_state == "WAITING_FOR_RESOURCES").count()

    total_videos = (
        db.query(MediaAsset)
        .join(Project, MediaAsset.project_id == Project.id)
        .filter(Project.owner_id == current_user.id, MediaAsset.media_type == "video", MediaAsset.status == "ready")
        .count()
    )

    notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(10)
        .all()
    )

    events = db.query(SystemEvent).order_by(SystemEvent.created_at.desc()).limit(15).all()

    return {
        "metrics": {
            "total_projects": total_projects,
            "total_videos_generated": total_videos,
            "active_production_jobs": active_jobs,
            "videos_awaiting_approval": awaiting_approval,
            "published_videos": 0,
            "failed_tasks": failed_tasks,
            "waiting_for_resources": waiting_for_resources,
        },
        "notifications": [
            {
                "id": n.id,
                "level": n.level,
                "title": n.title,
                "message": n.message,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in notifications
        ],
        "recent_events": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "severity": e.severity,
                "source": e.source,
                "message": e.message,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ],
    }


@router.get("/events")
def list_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    events = db.query(SystemEvent).order_by(SystemEvent.created_at.desc()).limit(50).all()
    return [
        {
            "id": e.id,
            "event_type": e.event_type,
            "severity": e.severity,
            "source": e.source,
            "message": e.message,
            "details": e.details_json,
            "created_at": e.created_at.isoformat(),
        }
        for e in events
    ]
