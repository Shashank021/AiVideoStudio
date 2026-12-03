from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.db.models import AgentExecution, SystemEvent


class BaseAgent(ABC):
    agent_id: str
    agent_name: str
    responsibility: str
    retry_limit: int = 2

    @abstractmethod
    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        """Perform the agent's real work and return structured output."""

    async def run(
        self,
        db: Session,
        context: dict[str, Any],
        project_id: Optional[str] = None,
        job_id: Optional[str] = None,
        provider_id: str = "",
    ) -> AgentExecution:
        execution = AgentExecution(
            project_id=project_id,
            job_id=job_id,
            agent_id=self.agent_id,
            agent_name=self.agent_name,
            provider_id=provider_id,
            status="running",
            input_json=context,
            logs_json=[f"[{datetime.now(timezone.utc).isoformat()}] Started {self.agent_name}"],
        )
        db.add(execution)
        db.commit()
        db.refresh(execution)

        try:
            output = await self.execute(db, context)
            execution.status = "completed"
            execution.output_json = output
            execution.logs_json = [
                *execution.logs_json,
                f"[{datetime.now(timezone.utc).isoformat()}] Completed successfully",
            ]
            execution.completed_at = datetime.now(timezone.utc)
        except Exception as exc:
            execution.status = "failed"
            execution.error_message = str(exc)
            execution.logs_json = [
                *execution.logs_json,
                f"[{datetime.now(timezone.utc).isoformat()}] Failed: {exc}",
            ]
            execution.completed_at = datetime.now(timezone.utc)
            db.add(
                SystemEvent(
                    event_type="agent_execution_failed",
                    severity="error",
                    source=self.agent_id,
                    message=f"{self.agent_name} failed: {exc}",
                    details_json={"execution_id": execution.id, "job_id": job_id},
                )
            )
        db.commit()
        db.refresh(execution)
        return execution
