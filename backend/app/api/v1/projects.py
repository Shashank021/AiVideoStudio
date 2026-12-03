from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import Project, ProjectSettings, SystemEvent, User
from app.db.session import get_db
from app.schemas.project import (
    ProjectCreate,
    ProjectRead,
    ProjectSettingsRead,
    ProjectSettingsUpdate,
    ProjectUpdate,
)

router = APIRouter(prefix="/projects", tags=["projects"])


def _get_owned_project(db: Session, project_id: str, user: User) -> Project:
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.owner_id == user.id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(
    include_archived: bool = Query(default=False),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ProjectRead]:
    query = db.query(Project).filter(Project.owner_id == current_user.id)
    if not include_archived:
        query = query.filter(Project.is_archived.is_(False))
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(Project.name.ilike(pattern) | Project.brand_name.ilike(pattern))
    projects = query.order_by(Project.updated_at.desc()).all()
    return [ProjectRead.model_validate(p) for p in projects]


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectRead:
    project = Project(
        owner_id=current_user.id,
        **payload.model_dump(),
    )
    db.add(project)
    db.flush()

    settings = ProjectSettings(project_id=project.id)
    db.add(settings)
    db.add(
        SystemEvent(
            event_type="project_created",
            severity="info",
            source="projects",
            message=f"Project '{project.name}' created",
            details_json={"project_id": project.id, "owner_id": current_user.id},
        )
    )
    db.commit()
    db.refresh(project)
    return ProjectRead.model_validate(project)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectRead:
    project = _get_owned_project(db, project_id, current_user)
    return ProjectRead.model_validate(project)


@router.put("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectRead:
    project = _get_owned_project(db, project_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return ProjectRead.model_validate(project)


@router.put("/{project_id}/settings", response_model=ProjectSettingsRead)
def update_project_settings(
    project_id: str,
    payload: ProjectSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectSettingsRead:
    project = _get_owned_project(db, project_id, current_user)
    if not project.settings:
        project.settings = ProjectSettings(project_id=project.id)
        db.add(project.settings)
        db.flush()
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project.settings, field, value)
    db.commit()
    db.refresh(project.settings)
    return ProjectSettingsRead.model_validate(project.settings)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    project = _get_owned_project(db, project_id, current_user)
    db.add(
        SystemEvent(
            event_type="project_deleted",
            severity="warning",
            source="projects",
            message=f"Project '{project.name}' deleted",
            details_json={"project_id": project.id, "owner_id": current_user.id},
        )
    )
    db.delete(project)
    db.commit()
