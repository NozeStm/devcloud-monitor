import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from sqlalchemy import text

from app.config import settings
from app.core.deps import SessionDep
from app.routers import auth, hosts, jobs, monitoring
from app.services.collector import run_periodic


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Démarre le collecteur en tâche de fond au lancement de l'API, et l'arrête à la fin."""
    task = None
    if settings.collector_enabled:
        task = asyncio.create_task(run_periodic(settings.collect_interval_seconds))
    yield
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    title="DevCloud Monitor",
    description="API de supervision et d'administration de machines Linux",
    version="0.6.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(hosts.router)
app.include_router(monitoring.router)
app.include_router(monitoring.dashboard_router)
app.include_router(jobs.router)


@app.get("/health", tags=["Système"])
def health():
    """Vérifie que l'API répond."""
    return {"status": "ok"}


@app.get("/health/db", tags=["Système"])
def health_db(session: SessionDep):
    """Vérifie que l'API arrive à joindre la base de données."""
    session.connection().execute(text("SELECT 1"))
    return {"database": "ok"}
