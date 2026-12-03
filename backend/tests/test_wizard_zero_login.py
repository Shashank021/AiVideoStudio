import asyncio
import os
import tempfile
from pathlib import Path

import httpx
import pytest

if hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

_tmp_db = Path(tempfile.gettempdir()) / "ai_video_studio_wizard_test.db"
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


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    )


@pytest.mark.anyio
async def test_zero_login_5_step_wizard_and_master_agent():
    async with _client() as client:
        # Step 1 & 2: Zero-login script analysis + trends + suggestions
        analyze = await client.post(
            "/api/v1/wizard/analyze",
            json={
                "mode": "script",
                "title": "Consistency Beats Talent",
                "script_text": "Most people quit early.\n\nDaily habits compound fast.\n\nStart today.",
            },
        )
        assert analyze.status_code == 200, analyze.text
        adata = analyze.json()
        job_id = adata["job_id"]
        assert len(adata["suggestions"]) == 5

        # Step 3: Prepare video scenes
        prep = await client.post(
            "/api/v1/wizard/prepare-video",
            json={
                "job_id": job_id,
                "chosen_angle": adata["suggestions"][0]["title"],
                "visual_style": "kinetic_typography",
                "orientation": "landscape",
            },
        )
        assert prep.status_code == 200, prep.text
        pdata = prep.json()
        assert len(pdata["scenes"]) == 3
        assert pdata["visual_style"] == "kinetic_typography"

        # Step 4: Revise based on user feedback
        rev = await client.post(
            "/api/v1/wizard/revise",
            json={
                "job_id": job_id,
                "feedback": "Switch to whiteboard sketch and vertical 9:16",
            },
        )
        assert rev.status_code == 200, rev.text
        rdata = rev.json()
        assert rdata["visual_style"] == "whiteboard_sketch"
        assert rdata["orientation"] == "portrait"

        # Step 5: Generate 3 related thumbnails
        thumbs = await client.post(f"/api/v1/wizard/thumbnails?job_id={job_id}")
        assert thumbs.status_code == 200, thumbs.text
        assert len(thumbs.json()["thumbnails"]) == 3

        # Master Supervisor Agent status
        master = await client.get("/api/v1/wizard/master-agent")
        assert master.status_code == 200
        assert len(master.json()["monitored_agents"]) == 7
