"""Table des commandes exécutées à distance (sert aussi de journal d'audit)."""
from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel

from app.models.base import utcnow


class Job(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    # Les liens passent à NULL si la machine ou l'utilisateur est supprimé,
    # mais les noms sont recopiés : le journal d'audit reste lisible.
    host_id: int | None = Field(default=None, foreign_key="host.id", index=True, ondelete="SET NULL")
    host_name: str = Field(max_length=50)
    user_id: int | None = Field(default=None, foreign_key="user.id", index=True, ondelete="SET NULL")
    username: str = Field(max_length=50)

    command_name: str = Field(max_length=50)   # nom dans la liste blanche
    command: str = Field(max_length=255)       # commande réellement exécutée
    status: str = Field(max_length=20)         # success / failed / error
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""

    started_at: datetime = Field(default_factory=utcnow, index=True, sa_type=DateTime(timezone=True))
    finished_at: datetime = Field(default_factory=utcnow, sa_type=DateTime(timezone=True))
    duration_ms: float = 0
