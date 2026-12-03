from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""
    brand_name: str = ""
    industry: str = ""
    target_audience: str = ""
    preferred_language: str = "en"
    content_tone: str = "informative"
    brand_colors: list[str] = Field(default_factory=list)
    logo_url: str = ""
    social_platforms: list[str] = Field(default_factory=list)
    content_objectives: str = ""


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    brand_name: Optional[str] = None
    industry: Optional[str] = None
    target_audience: Optional[str] = None
    preferred_language: Optional[str] = None
    content_tone: Optional[str] = None
    brand_colors: Optional[list[str]] = None
    logo_url: Optional[str] = None
    social_platforms: Optional[list[str]] = None
    content_objectives: Optional[str] = None
    is_archived: Optional[bool] = None


class ProjectSettingsRead(BaseModel):
    id: str
    project_id: str
    default_orientation: str
    default_format: str
    default_duration_sec: int
    auto_retry_limit: int
    automation_mode: str
    preferred_llm_provider: str
    preferred_tts_provider: str
    preferred_image_provider: str
    preferred_video_provider: str
    extra_config: dict[str, Any]
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectSettingsUpdate(BaseModel):
    default_orientation: Optional[str] = Field(default=None, pattern="^(landscape|portrait)$")
    default_format: Optional[str] = Field(default=None, pattern="^(short|long)$")
    default_duration_sec: Optional[int] = Field(default=None, ge=15, le=1200)
    auto_retry_limit: Optional[int] = Field(default=None, ge=0, le=5)
    automation_mode: Optional[str] = Field(default=None, pattern="^(manual|semi_auto|autonomous)$")
    preferred_llm_provider: Optional[str] = None
    preferred_tts_provider: Optional[str] = None
    preferred_image_provider: Optional[str] = None
    preferred_video_provider: Optional[str] = None
    extra_config: Optional[dict[str, Any]] = None


class ProjectRead(BaseModel):
    id: str
    owner_id: str
    name: str
    description: str
    brand_name: str
    industry: str
    target_audience: str
    preferred_language: str
    content_tone: str
    brand_colors: list[str]
    logo_url: str
    social_platforms: list[str]
    content_objectives: str
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    settings: Optional[ProjectSettingsRead] = None

    model_config = {"from_attributes": True}
