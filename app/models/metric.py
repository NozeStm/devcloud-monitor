"""Table de l'historique des métriques collectées."""
from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel

from app.models.base import utcnow


class Metric(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    # Si la machine est supprimée, son historique l'est aussi (CASCADE)
    host_id: int = Field(foreign_key="host.id", index=True, ondelete="CASCADE")
    collected_at: datetime = Field(default_factory=utcnow, index=True, sa_type=DateTime(timezone=True))
    cpu_percent: float
    ram_used_mb: int
    ram_total_mb: int
    ram_percent: float
    disk_percent: float
    load_avg_1m: float
