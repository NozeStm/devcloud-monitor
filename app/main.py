from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlmodel import Session

from app.database import get_session

app = FastAPI(
    title="DevCloud Monitor",
    description="API de supervision et d'administration de machines Linux",
    version="0.1.0",
)


@app.get("/health", tags=["Système"])
def health():
    """Vérifie que l'API répond."""
    return {"status": "ok"}


@app.get("/health/db", tags=["Système"])
def health_db(session: Annotated[Session, Depends(get_session)]):
    """Vérifie que l'API arrive à joindre la base de données."""
    session.connection().execute(text("SELECT 1"))
    return {"database": "ok"}
