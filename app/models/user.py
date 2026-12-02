"""Table des utilisateurs de l'API."""
from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel

from app.models.base import utcnow


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True, max_length=50)
    hashed_password: str  # jamais le mot de passe en clair (bcrypt, phase 5)
    role: str = Field(default="viewer", max_length=20)  # "admin" ou "viewer"
    created_at: datetime = Field(default_factory=utcnow, sa_type=DateTime(timezone=True))
