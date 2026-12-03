import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.models import MediaAsset, Project, User
from app.db.session import get_db
from app.schemas.media import MediaAssetRead, MediaUploadUrlRequest, MediaUploadUrlResponse
from app.services.storage_service import (
    build_storage_key,
    create_signed_download_url,
    create_signed_upload_url,
    validate_upload_request,
)

router = APIRouter(prefix="/media", tags=["media"])


def _verify_project_owner(db: Session, project_id: str, user: User) -> Project:
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.owner_id == user.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.get("/project/{project_id}", response_model=list[MediaAssetRead])
async def list_project_media(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[MediaAssetRead]:
    _verify_project_owner(db, project_id, current_user)
    assets = (
        db.query(MediaAsset)
        .filter(MediaAsset.project_id == project_id)
        .order_by(MediaAsset.created_at.desc())
        .all()
    )
    results: list[MediaAssetRead] = []
    for asset in assets:
        item = MediaAssetRead.model_validate(asset)
        if asset.status == "ready" and settings.is_supabase_storage_configured:
            try:
                item.download_url = await create_signed_download_url(asset.storage_key)
            except Exception:
                item.download_url = None
        results.append(item)
    return results


@router.post("/upload-url", response_model=MediaUploadUrlResponse, status_code=status.HTTP_201_CREATED)
async def request_upload_url(
    payload: MediaUploadUrlRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MediaUploadUrlResponse:
    _verify_project_owner(db, payload.project_id, current_user)
    try:
        validate_upload_request(payload.filename, payload.mime_type, payload.size_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    media_id = str(uuid.uuid4())
    storage_key = build_storage_key(payload.project_id, media_id, payload.filename)

    asset = MediaAsset(
        id=media_id,
        project_id=payload.project_id,
        name=payload.filename,
        media_type=payload.media_type,
        storage_bucket=settings.SUPABASE_STORAGE_BUCKET,
        storage_key=storage_key,
        mime_type=payload.mime_type,
        size_bytes=payload.size_bytes,
        status="pending",
    )
    db.add(asset)
    db.commit()

    if not settings.is_supabase_storage_configured:
        return MediaUploadUrlResponse(
            media_id=media_id,
            storage_bucket=settings.SUPABASE_STORAGE_BUCKET,
            storage_key=storage_key,
            signed_url=None,
            storage_configured=False,
            message="Supabase Storage is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in backend/.env.",
        )

    signed = await create_signed_upload_url(storage_key)
    return MediaUploadUrlResponse(
        media_id=media_id,
        storage_bucket=settings.SUPABASE_STORAGE_BUCKET,
        storage_key=storage_key,
        signed_url=signed["signed_url"] if signed else None,
        storage_configured=True,
        message="Signed upload URL generated.",
    )


@router.post("/{media_id}/complete", response_model=MediaAssetRead)
def mark_upload_complete(
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MediaAssetRead:
    asset = (
        db.query(MediaAsset)
        .join(Project, MediaAsset.project_id == Project.id)
        .filter(MediaAsset.id == media_id, Project.owner_id == current_user.id)
        .first()
    )
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media asset not found")

    asset.status = "ready"
    db.commit()
    db.refresh(asset)
    return MediaAssetRead.model_validate(asset)
