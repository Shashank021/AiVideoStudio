import re
from pathlib import PurePosixPath
from typing import Optional
import httpx

from app.core.config import settings

ALLOWED_MIME_TYPES = {
    "video/mp4",
    "video/webm",
    "video/quicktime",
    "image/png",
    "image/jpeg",
    "image/webp",
    "audio/mpeg",
    "audio/wav",
    "audio/mp4",
}

ALLOWED_EXTENSIONS = {".mp4", ".webm", ".mov", ".png", ".jpg", ".jpeg", ".webp", ".mp3", ".wav", ".m4a"}


def sanitize_filename(filename: str) -> str:
    base = PurePosixPath(filename.replace("\\", "/")).name
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", base)
    return cleaned[:180] or "upload.bin"


def validate_upload_request(filename: str, mime_type: str, size_bytes: int) -> None:
    if size_bytes <= 0:
        raise ValueError("File size must be greater than 0 bytes.")
    if size_bytes > settings.MAX_UPLOAD_SIZE_BYTES:
        max_mb = settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)
        raise ValueError(f"File exceeds maximum allowed size of {max_mb} MB.")
    ext = PurePosixPath(filename.lower()).suffix
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension '{ext}'.")
    if mime_type not in ALLOWED_MIME_TYPES:
        raise ValueError(f"Unsupported MIME type '{mime_type}'.")


def build_storage_key(project_id: str, media_id: str, filename: str) -> str:
    safe_name = sanitize_filename(filename)
    return f"projects/{project_id}/media/{media_id}/{safe_name}"


async def create_signed_upload_url(storage_key: str) -> Optional[dict[str, str]]:
    """Request a short-lived signed upload URL from Supabase Storage."""
    if not settings.is_supabase_storage_configured:
        return None

    base_url = settings.SUPABASE_URL.rstrip("/")
    bucket = settings.SUPABASE_STORAGE_BUCKET
    endpoint = f"{base_url}/storage/v1/object/upload/sign/{bucket}/{storage_key}"
    headers = {
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(endpoint, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        signed_path = data.get("url") or data.get("signedURL") or ""
        full_url = signed_path if signed_path.startswith("http") else f"{base_url}/storage/v1{signed_path}"
        return {"signed_url": full_url, "token": data.get("token", "")}


async def create_signed_download_url(storage_key: str, expires_in: int = 3600) -> Optional[str]:
    """Request a short-lived signed download URL from Supabase Storage."""
    if not settings.is_supabase_storage_configured:
        return None

    base_url = settings.SUPABASE_URL.rstrip("/")
    bucket = settings.SUPABASE_STORAGE_BUCKET
    endpoint = f"{base_url}/storage/v1/object/sign/{bucket}/{storage_key}"
    headers = {
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(endpoint, headers=headers, json={"expiresIn": expires_in})
        resp.raise_for_status()
        data = resp.json()
        signed_path = data.get("signedURL") or data.get("url") or ""
        if not signed_path:
            return None
        return signed_path if signed_path.startswith("http") else f"{base_url}/storage/v1{signed_path}"
