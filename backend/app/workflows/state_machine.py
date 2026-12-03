from enum import Enum
from typing import Any
from sqlalchemy.orm import Session

from app.db.models import ProductionJob, SystemEvent


class WorkflowState(str, Enum):
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    ANALYZING = "ANALYZING"
    RESEARCHING = "RESEARCHING"
    STRATEGY_READY = "STRATEGY_READY"
    AWAITING_IDEA_APPROVAL = "AWAITING_IDEA_APPROVAL"
    SCRIPTING = "SCRIPTING"
    AWAITING_SCRIPT_APPROVAL = "AWAITING_SCRIPT_APPROVAL"
    GENERATING = "GENERATING"
    RENDERING = "RENDERING"
    QUALITY_CHECK = "QUALITY_CHECK"
    RETRYING = "RETRYING"
    AWAITING_VIDEO_APPROVAL = "AWAITING_VIDEO_APPROVAL"
    GENERATING_METADATA = "GENERATING_METADATA"
    AWAITING_PUBLISH_APPROVAL = "AWAITING_PUBLISH_APPROVAL"
    PUBLISHING = "PUBLISHING"
    COMPLETED = "COMPLETED"
    WAITING_FOR_RESOURCES = "WAITING_FOR_RESOURCES"
    NEEDS_ATTENTION = "NEEDS_ATTENTION"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


def transition_job(
    db: Session,
    job: ProductionJob,
    new_state: WorkflowState,
    step_label: str,
    checkpoint_update: dict[str, Any] | None = None,
    error_message: str = "",
) -> ProductionJob:
    prev_state = job.workflow_state
    job.workflow_state = new_state.value
    job.current_step = step_label
    if error_message:
        job.error_message = error_message
    if checkpoint_update:
        merged = dict(job.checkpoint_json or {})
        merged.update(checkpoint_update)
        job.checkpoint_json = merged

    db.add(
        SystemEvent(
            event_type="workflow_transition",
            severity="warning" if new_state in (WorkflowState.WAITING_FOR_RESOURCES, WorkflowState.NEEDS_ATTENTION) else "info",
            source="workflow_orchestrator",
            message=f"Job {job.id}: {prev_state} -> {new_state.value} ({step_label})",
            details_json={"job_id": job.id, "from": prev_state, "to": new_state.value},
        )
    )
    db.commit()
    db.refresh(job)
    return job
