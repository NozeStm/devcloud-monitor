"""Connexion à la base de données et session SQLModel."""
from collections.abc import Generator

from sqlmodel import Session, create_engine

from app.config import settings

engine = create_engine(settings.database_url, echo=settings.db_echo, pool_pre_ping=True)


def get_session() -> Generator[Session, None, None]:
    """Dépendance FastAPI : ouvre une session par requête puis la referme."""
    with Session(engine) as session:
        yield session
