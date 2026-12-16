from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.commercial import router as commercial_router
from app.api.commercial_chain import router as commercial_chain_router
from app.api.project_team import router as project_team_router
from app.api.projects import router as projects_router
from app.core.config import get_settings

app = FastAPI(title="FormWork API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins + ["http://127.0.0.1:4183", "http://localhost:4183"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(project_team_router)
app.include_router(commercial_router)
app.include_router(commercial_chain_router)
