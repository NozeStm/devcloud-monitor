"""Table des machines supervisées."""
from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel

from app.models.base import utcnow


class Host(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True, max_length=50)
    ip: str = Field(max_length=45)
    ssh_port: int = Field(default=22)
    ssh_user: str = Field(max_length=50)
    ssh_password_enc: str  # chiffré en AES-GCM (phase 6)
    snmp_community_enc: str | None = None  # chiffré en AES-GCM (optionnel)
    os_info: str | None = Field(default=None, max_length=255)
    is_up: bool = Field(default=False)
    last_seen: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    created_at: datetime = Field(default_factory=utcnow, sa_type=DateTime(timezone=True))
