from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class MediaUploadUrlRequest(BaseModel):
    project_id: str
    filename: str = Field(min_length=1, max_length=255)
    mime_type: str
    size_bytes: int = Field(gt=0)
    media_type: str = Field(default="video", pattern="^(video|image|audio|thumbnail|brand)$")


class MediaUploadUrlResponse(BaseModel):
    media_id: str
    storage_bucket: str
    storage_key: str
    signed_url: Optional[str] = None
    storage_configured: bool
    message: str


class MediaAssetRead(BaseModel):
    id: str
    project_id: str
    name: str
    media_type: str
    storage_bucket: str
    storage_key: str
    mime_type: str
    size_bytes: int
    status: str
    version: int
    production_mode: str
    metadata_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    download_url: Optional[str] = None

    model_config = {"from_attributes": True}
