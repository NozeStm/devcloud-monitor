from fastapi import FastAPI
from sqlalchemy import text

from app.core.deps import SessionDep
from app.routers import auth, hosts

app = FastAPI(
    title="DevCloud Monitor",
    description="API de supervision et d'administration de machines Linux",
    version="0.3.0",
)

app.include_router(auth.router)
app.include_router(hosts.router)


@app.get("/health", tags=["Système"])
def health():
    """Vérifie que l'API répond."""
    return {"status": "ok"}


@app.get("/health/db", tags=["Système"])
def health_db(session: SessionDep):
    """Vérifie que l'API arrive à joindre la base de données."""
    session.connection().execute(text("SELECT 1"))
    return {"database": "ok"}
