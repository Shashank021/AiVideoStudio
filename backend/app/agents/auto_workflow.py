from typing import Any
from sqlalchemy.orm import Session

from app.agents.analysis_research import ResearchAgent, TrendIntelligenceAgent
from app.agents.base import BaseAgent
from app.agents.publish_supervisor import ThumbnailMetadataAgent
from app.agents.strategy_script import ContentStrategyAgent, ScriptwritingAgent
from app.db.models import (
    ContentIdea,
    ModelConfiguration,
    ProductionJob,
    PublishingRecord,
    ResearchReport,
    ResearchSource,
    Scene,
    Script,
    TrendReport,
)
from app.workflows.state_machine import WorkflowState, transition_job


class AutoWorkflowAgent(BaseAgent):
    agent_id = "agent_auto_workflow"
    agent_name = "Automated Workflow Agent"
    responsibility = (
        "Automatically run Research, Trends, Strategy, Scriptwriting, and Metadata "
        "in one click using the 24x7 Trainer Bot's learned code-generator profile."
    )

    async def execute(self, db: Session, context: dict[str, Any]) -> dict[str, Any]:
        project_id = context["project_id"]
        topic = context["topic"]
        orientation = context.get("orientation")
        format_type = context.get("format_type")
        duration_sec = context.get("duration_sec")
        language = context.get("language", "en")

        # Load 24x7 Trainer Bot learned defaults if not explicitly overridden
        cfg = (
            db.query(ModelConfiguration)
            .filter(ModelConfiguration.provider_id == "code_template")
            .first()
        )
        learned = cfg.config_json if cfg else {}
        final_orientation = orientation or learned.get("preferred_orientation", "landscape")
        final_format = format_type or learned.get("preferred_format", "short")
        final_duration = int(duration_sec or learned.get("optimal_duration_sec", 45))

        job = ProductionJob(
            project_id=project_id,
            workflow_state=WorkflowState.RESEARCHING.value,
            current_step="auto_research_started",
            checkpoint_json={"topic": topic, "auto_mode": True},
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        # 1. Research
        r_exec = await ResearchAgent().run(
            db, {"topic": topic, "provider_id": "code_template"}, project_id=project_id, job_id=job.id, provider_id="code_template"
        )
        r_out = r_exec.output_json if r_exec.status == "completed" else {}
        report = ResearchReport(
            project_id=project_id,
            job_id=job.id,
            topic=topic,
            summary=r_out.get("summary", f"Automated research for {topic}"),
        )
        db.add(report)
        db.flush()
        for s in r_out.get("sources", []):
            db.add(
                ResearchSource(
                    research_report_id=report.id,
                    title=s.get("title", "Source")[:512],
                    url=s.get("url", ""),
                    publisher=s.get("publisher", ""),
                    snippet=s.get("snippet", ""),
                )
            )

        # 2. Trends
        t_exec = await TrendIntelligenceAgent().run(
            db, {"subject": topic, "provider_id": "code_template"}, project_id=project_id, job_id=job.id, provider_id="code_template"
        )
        t_out = t_exec.output_json if t_exec.status == "completed" else {}
        db.add(
            TrendReport(
                project_id=project_id,
                job_id=job.id,
                subject=topic,
                verified_signals_json=t_out.get("verified_signals", []),
                ai_predictions_json=t_out.get("ai_predictions", []),
            )
        )

        # 3. Strategy (pick top concept automatically)
        transition_job(db, job, WorkflowState.STRATEGY_READY, "auto_generating_concepts")
        s_exec = await ContentStrategyAgent().run(
            db,
            {"topic": topic, "research_summary": report.summary, "provider_id": "code_template"},
            project_id=project_id,
            job_id=job.id,
            provider_id="code_template",
        )
        ideas = s_exec.output_json.get("ideas", [])
        chosen = ideas[0] if ideas else {"title": topic, "content_angle": "Clear visual breakdown"}
        idea_row = ContentIdea(
            project_id=project_id,
            job_id=job.id,
            title=str(chosen.get("title", topic))[:512],
            topic=topic[:512],
            content_angle=str(chosen.get("content_angle", "")),
            hook=str(chosen.get("hook", "")),
            suggested_duration_sec=final_duration,
            format_type=final_format,
            is_selected=True,
        )
        db.add(idea_row)
        db.flush()

        # 4. Scriptwriting
        transition_job(db, job, WorkflowState.SCRIPTING, "auto_writing_script")
        sc_exec = await ScriptwritingAgent().run(
            db,
            {
                "title": idea_row.title,
                "content_angle": idea_row.content_angle,
                "format_type": final_format,
                "orientation": final_orientation,
                "duration_sec": final_duration,
                "language": language,
                "provider_id": "code_template",
            },
            project_id=project_id,
            job_id=job.id,
            provider_id="code_template",
        )
        sc_out = sc_exec.output_json
        script = Script(
            project_id=project_id,
            job_id=job.id,
            idea_id=idea_row.id,
            title=idea_row.title,
            format_type=final_format,
            orientation=final_orientation,
            language=language,
            opening_hook=str(sc_out.get("opening_hook", "")),
            cta_text=str(sc_out.get("cta_text", "")),
            is_approved=True,
        )
        db.add(script)
        db.flush()

        scenes_out = []
        for idx, sc in enumerate(sc_out.get("scenes", []), start=1):
            scene = Scene(
                script_id=script.id,
                scene_number=int(sc.get("scene_number", idx)),
                duration_sec=int(sc.get("duration_sec", 5)),
                narration=str(sc.get("narration", "")),
                visual_prompt=str(sc.get("visual_prompt", "")),
                on_screen_text=str(sc.get("on_screen_text", "")),
                subtitle_text=str(sc.get("subtitle_text", "")),
            )
            db.add(scene)
            scenes_out.append(
                {
                    "scene_number": scene.scene_number,
                    "duration_sec": scene.duration_sec,
                    "narration": scene.narration,
                    "visual_prompt": scene.visual_prompt,
                    "on_screen_text": scene.on_screen_text,
                }
            )

        # 5. Metadata package
        meta_exec = await ThumbnailMetadataAgent().run(
            db,
            {"title": idea_row.title, "summary": report.summary, "provider_id": "code_template"},
            project_id=project_id,
            job_id=job.id,
            provider_id="code_template",
        )
        m_out = meta_exec.output_json if meta_exec.status == "completed" else {}
        db.add(
            PublishingRecord(
                project_id=project_id,
                job_id=job.id,
                platform="youtube",
                status="awaiting_approval",
                title=str(m_out.get("youtube_title", idea_row.title))[:512],
                description=str(m_out.get("youtube_description", "")),
                caption=str(m_out.get("instagram_caption", "")),
                hashtags_json=m_out.get("instagram_hashtags", []),
                pinned_comment=str(m_out.get("instagram_pinned_comment", "")),
                thumbnail_concepts_json=m_out.get("thumbnail_concepts", []),
                is_approved=False,
            )
        )

        transition_job(
            db,
            job,
            WorkflowState.AWAITING_VIDEO_APPROVAL,
            "ready_for_browser_render",
            {"script_id": script.id, "orientation": final_orientation},
        )

        return {
            "job_id": job.id,
            "script_id": script.id,
            "title": idea_row.title,
            "orientation": final_orientation,
            "format_type": final_format,
            "sources_count": len(r_out.get("sources", [])),
            "scenes": scenes_out,
        }
