import asyncio
import os
import tempfile
from pathlib import Path

import httpx
import pytest

if hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Ensure tests use an isolated temporary SQLite DB and never touch user/cloud data
_tmp_db = Path(tempfile.gettempdir()) / "ai_video_studio_test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only"

from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _make_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    )


async def _register_and_auth(client: httpx.AsyncClient, email: str = "creator@example.com") -> str:
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "strongpassword123", "full_name": "Test Creator"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["access_token"]


@pytest.mark.anyio
async def test_health_and_providers():
    async with _make_client() as client:
        health = await client.get("/api/v1/system/health")
        assert health.status_code == 200
        body = health.json()
        assert body["status"] == "healthy"
        assert body["architecture"] == "cloud-first"
        assert body["database"]["connected"] is True

        providers = await client.get("/api/v1/system/providers")
        assert providers.status_code == 200
        pdata = providers.json()
        assert pdata["free_first_policy"] is True
        assert pdata["never_auto_switch_to_paid"] is True
        assert len(pdata["providers"]) >= 5


@pytest.mark.anyio
async def test_auth_and_project_crud_and_isolation():
    async with _make_client() as client:
        token_a = await _register_and_auth(client, "user_a@example.com")
        token_b = await _register_and_auth(client, "user_b@example.com")
        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}

        # Create project
        create_resp = await client.post(
            "/api/v1/projects",
            headers=headers_a,
            json={
                "name": "Tech Explainers",
                "brand_name": "Studio Alpha",
                "industry": "Technology",
                "preferred_language": "en",
                "content_tone": "analytical",
                "brand_colors": ["#0F172A", "#38BDF8"],
                "social_platforms": ["youtube", "instagram"],
            },
        )
        assert create_resp.status_code == 201, create_resp.text
        project = create_resp.json()
        pid = project["id"]
        assert project["settings"]["default_orientation"] == "landscape"

        # User B cannot access User A's project
        forbidden_resp = await client.get(f"/api/v1/projects/{pid}", headers=headers_b)
        assert forbidden_resp.status_code == 404

        # Edit project
        update_resp = await client.put(
            f"/api/v1/projects/{pid}",
            headers=headers_a,
            json={"name": "Tech Explainers v2", "content_tone": "energetic"},
        )
        assert update_resp.status_code == 200
        assert update_resp.json()["name"] == "Tech Explainers v2"

        # Update project settings
        settings_resp = await client.put(
            f"/api/v1/projects/{pid}/settings",
            headers=headers_a,
            json={"default_orientation": "portrait", "default_format": "short", "default_duration_sec": 45},
        )
        assert settings_resp.status_code == 200
        assert settings_resp.json()["default_orientation"] == "portrait"

        # Request upload URL (validation + graceful unconfigured storage report)
        bad_upload = await client.post(
            "/api/v1/media/upload-url",
            headers=headers_a,
            json={
                "project_id": pid,
                "filename": "malware.exe",
                "mime_type": "application/x-msdownload",
                "size_bytes": 1024,
                "media_type": "video",
            },
        )
        assert bad_upload.status_code == 400

        ok_upload = await client.post(
            "/api/v1/media/upload-url",
            headers=headers_a,
            json={
                "project_id": pid,
                "filename": "reference.mp4",
                "mime_type": "video/mp4",
                "size_bytes": 5_000_000,
                "media_type": "video",
            },
        )
        assert ok_upload.status_code == 201
        media_id = ok_upload.json()["media_id"]

        complete_resp = await client.post(f"/api/v1/media/{media_id}/complete", headers=headers_a)
        assert complete_resp.status_code == 200
        assert complete_resp.json()["status"] == "ready"

        # Dashboard reflects 1 project & 1 ready video
        dash = await client.get("/api/v1/system/dashboard", headers=headers_a)
        assert dash.status_code == 200
        assert dash.json()["metrics"]["total_projects"] == 1
        assert dash.json()["metrics"]["total_videos_generated"] == 1

        # Delete project
        del_resp = await client.delete(f"/api/v1/projects/{pid}", headers=headers_a)
        assert del_resp.status_code == 204
        assert (await client.get(f"/api/v1/projects/{pid}", headers=headers_a)).status_code == 404
