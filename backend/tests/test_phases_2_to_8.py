import asyncio
import os
import tempfile
from pathlib import Path

import httpx
import pytest

if hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

_tmp_db = Path(tempfile.gettempdir()) / "ai_video_studio_test_p2_8.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only"

from app.db.base import Base  # noqa: E402
from app.db.models import Project, Script  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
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


async def _auth_headers(client: httpx.AsyncClient) -> tuple[dict[str, str], str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "studio@example.com", "password": "strongpassword123", "full_name": "Studio User"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    proj = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "AI News Channel"},
    )
    assert proj.status_code == 201
    return headers, proj.json()["id"]


@pytest.mark.anyio
async def test_agents_supervisor_and_honest_llm_error():
    async with _client() as client:
        headers, _ = await _auth_headers(client)

        agents_resp = await client.get("/api/v1/agents", headers=headers)
        assert agents_resp.status_code == 200
        assert len(agents_resp.json()) == 11

        scan = await client.post("/api/v1/agents/supervisor/scan", headers=headers)
        assert scan.status_code == 200
        assert scan.json()["status"] == "completed"

        # Without GROQ_API_KEY configured, test-llm must honestly return 503, never fake text
        llm_resp = await client.post(
            "/api/v1/agents/test-llm",
            headers=headers,
            json={"provider_id": "groq", "prompt": "Hello"},
        )
        assert llm_resp.status_code == 503


@pytest.mark.anyio
async def test_studio_waiting_for_resources_and_cancel():
    async with _client() as client:
        headers, pid = await _auth_headers(client)

        job_resp = await client.post(
            "/api/v1/studio/jobs",
            headers=headers,
            json={"project_id": pid, "topic": "Future of AI"},
        )
        assert job_resp.status_code == 201
        job_id = job_resp.json()["id"]

        # Create a script directly to test approval -> WAITING_FOR_RESOURCES when remote FFmpeg is offline
        db = SessionLocal()
        script = Script(project_id=pid, job_id=job_id, title="Test Script", orientation="portrait")
        db.add(script)
        db.commit()
        db.refresh(script)
        script_id = script.id
        db.close()

        approve_resp = await client.post(f"/api/v1/studio/scripts/{script_id}/approve", headers=headers)
        assert approve_resp.status_code == 200
        assert approve_resp.json()["workflow_state"] == "WAITING_FOR_RESOURCES"

        cancel_resp = await client.post(f"/api/v1/studio/jobs/{job_id}/cancel", headers=headers)
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["workflow_state"] == "CANCELLED"


@pytest.mark.anyio
async def test_video_url_validation_and_publishing_gate():
    async with _client() as client:
        headers, pid = await _auth_headers(client)

        bad_url = await client.post(
            "/api/v1/research/analyze-video",
            headers=headers,
            json={"project_id": pid, "source_url": "not-a-valid-url"},
        )
        assert bad_url.status_code == 400


@pytest.mark.anyio
async def test_zero_key_code_template_idea_and_script():
    async with _client() as client:
        headers, pid = await _auth_headers(client)

        job_resp = await client.post(
            "/api/v1/studio/jobs",
            headers=headers,
            json={"project_id": pid, "topic": "Zero Key Video Engine"},
        )
        assert job_resp.status_code == 201
        job_id = job_resp.json()["id"]

        ideas_resp = await client.post(
            f"/api/v1/studio/jobs/{job_id}/ideas",
            headers=headers,
            json={"topic": "Zero Key Video Engine", "provider_id": "code_template"},
        )
        assert ideas_resp.status_code == 200
        ideas = ideas_resp.json()["ideas"]
        assert len(ideas) == 5

        script_resp = await client.post(
            f"/api/v1/studio/jobs/{job_id}/script",
            headers=headers,
            json={
                "idea_id": ideas[0]["id"],
                "title": ideas[0]["title"],
                "format_type": "short",
                "orientation": "landscape",
                "duration_sec": 30,
                "language": "en",
                "provider_id": "code_template",
            },
        )
        assert script_resp.status_code == 200
        assert len(script_resp.json()["scenes"]) == 4

        # Zero-key video analysis (transcript-based)
        va_resp = await client.post(
            "/api/v1/research/analyze-video",
            headers=headers,
            json={
                "project_id": pid,
                "source_url": "https://example.com/demo.mp4",
                "title": "Code Video Demo",
                "transcript": "This is a clean watermark-free explainer. It works without API keys.",
                "provider_id": "code_template",
            },
        )
        assert va_resp.status_code == 201
        assert va_resp.json()["analysis"]["analysis_mode"] == "code_template"

        # Zero-key publishing metadata preparation + approval gate
        pub_resp = await client.post(
            "/api/v1/publishing/prepare",
            headers=headers,
            json={
                "project_id": pid,
                "platform": "youtube",
                "title": "Code Video Demo",
                "provider_id": "code_template",
            },
        )
        assert pub_resp.status_code == 201
        rec_id = pub_resp.json()["id"]
        assert pub_resp.json()["is_approved"] is False


@pytest.mark.anyio
async def test_24x7_trainer_bot_and_auto_workflow_agent():
    async with _client() as client:
        headers, pid = await _auth_headers(client)

        # 24x7 Trainer Bot run & toggle
        bot_run = await client.post("/api/v1/agents/bot/run-now", headers=headers)
        assert bot_run.status_code == 200
        assert bot_run.json()["cycles_completed"] >= 1
        assert "preferred_format" in bot_run.json()["learned_profile"]

        bot_toggle = await client.post("/api/v1/agents/bot/toggle", headers=headers)
        assert bot_toggle.status_code == 200

        # 1-Click Automated Workflow Agent (zero API keys)
        auto_resp = await client.post(
            "/api/v1/studio/auto-run",
            headers=headers,
            json={"project_id": pid, "topic": "Healthy Morning Routine", "orientation": "portrait"},
        )
        assert auto_resp.status_code == 201, auto_resp.text
        data = auto_resp.json()
        assert data["orientation"] == "portrait"
        assert len(data["scenes"]) == 4

        # Custom user script -> exact scenes
        custom_resp = await client.post(
            "/api/v1/studio/from-script",
            headers=headers,
            json={
                "project_id": pid,
                "title": "My Custom Sketch Video",
                "script_text": "Scene one hook.\n\nScene two explanation.\n\nScene three CTA.",
                "orientation": "landscape",
                "visual_style": "whiteboard_sketch",
            },
        )
        assert custom_resp.status_code == 201, custom_resp.text
        cdata = custom_resp.json()
        assert cdata["visual_style"] == "whiteboard_sketch"
        assert len(cdata["scenes"]) == 3
