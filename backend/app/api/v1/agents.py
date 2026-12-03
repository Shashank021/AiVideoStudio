from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents.analysis_research import (
    ResearchAgent,
    TrendIntelligenceAgent,
    VideoAnalysisAgent,
)
from app.agents.auto_workflow import AutoWorkflowAgent
from app.agents.production_qa import VideoProductionAgent, VideoQualityAssuranceAgent
from app.agents.publish_supervisor import (
    PublishingAgent,
    SupervisorAgent,
    ThumbnailMetadataAgent,
)
from app.agents.strategy_script import ContentStrategyAgent, ScriptwritingAgent
from app.api.deps import get_current_user
from app.db.models import AgentExecution, User
from app.db.session import get_db
from app.providers.llm_client import ProviderUnavailableError, generate_text
from app.services.trainer_bot import trainer_bot

router = APIRouter(prefix="/agents", tags=["agents"])

ALL_AGENTS = [
    VideoAnalysisAgent(),
    ResearchAgent(),
    TrendIntelligenceAgent(),
    ContentStrategyAgent(),
    ScriptwritingAgent(),
    VideoProductionAgent(),
    VideoQualityAssuranceAgent(),
    ThumbnailMetadataAgent(),
    PublishingAgent(),
    SupervisorAgent(),
    AutoWorkflowAgent(),
]


class TestLLMRequest(BaseModel):
    provider_id: str = "groq"
    prompt: str = "Reply with one sentence confirming remote inference is online."


@router.get("")
def list_agents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    results = []
    for agent in ALL_AGENTS:
        latest = (
            db.query(AgentExecution)
            .filter(AgentExecution.agent_id == agent.agent_id)
            .order_by(AgentExecution.started_at.desc())
            .first()
        )
        results.append(
            {
                "agent_id": agent.agent_id,
                "agent_name": agent.agent_name,
                "responsibility": agent.responsibility,
                "retry_limit": agent.retry_limit,
                "last_status": latest.status if latest else "idle",
                "last_run_at": latest.started_at.isoformat() if latest else None,
                "last_error": latest.error_message if latest and latest.error_message else None,
            }
        )
    return results


@router.get("/executions")
def list_executions(
    limit: int = 30,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    rows = (
        db.query(AgentExecution)
        .order_by(AgentExecution.started_at.desc())
        .limit(min(limit, 100))
        .all()
    )
    return [
        {
            "id": r.id,
            "agent_id": r.agent_id,
            "agent_name": r.agent_name,
            "provider_id": r.provider_id,
            "status": r.status,
            "error_message": r.error_message,
            "started_at": r.started_at.isoformat(),
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
        }
        for r in rows
    ]


@router.post("/supervisor/scan")
async def run_supervisor_scan(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    agent = SupervisorAgent()
    execution = await agent.run(db, {}, provider_id="system")
    return {
        "execution_id": execution.id,
        "status": execution.status,
        "report": execution.output_json,
    }


@router.post("/test-llm")
async def test_remote_llm(
    payload: TestLLMRequest,
    current_user: User = Depends(get_current_user),
) -> dict:
    try:
        return await generate_text(payload.prompt, provider_id=payload.provider_id)
    except ProviderUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "message": exc.reason,
                "provider_id": exc.provider_id,
                "free_fallback_id": exc.fallback_id,
            },
        )


@router.get("/bot/status")
def get_bot_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    return trainer_bot.status(db)


@router.post("/bot/toggle")
def toggle_bot(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    trainer_bot.enabled = not trainer_bot.enabled
    return trainer_bot.status(db)


@router.post("/bot/run-now")
def run_bot_now(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    trainer_bot.run_cycle(db)
    return trainer_bot.status(db)
