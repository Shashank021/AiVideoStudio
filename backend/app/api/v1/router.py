from fastapi import APIRouter

from app.api.v1 import agents, auth, media, projects, publishing, research, studio, system, wizard

api_router = APIRouter()
api_router.include_router(wizard.router)
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(media.router)
api_router.include_router(agents.router)
api_router.include_router(research.router)
api_router.include_router(studio.router)
api_router.include_router(publishing.router)
api_router.include_router(system.router)
