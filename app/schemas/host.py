"""Schémas Pydantic d'entrée et de sortie pour les machines."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress


class HostCreate(BaseModel):
    """Données reçues pour ajouter une machine."""
    name: str = Field(min_length=1, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    ip: IPvAnyAddress
    ssh_port: int = Field(default=22, ge=1, le=65535)
    ssh_user: str = Field(min_length=1, max_length=50)
    ssh_password: str = Field(min_length=1, max_length=256)
    snmp_community: str | None = Field(default=None, max_length=100)


class HostUpdate(BaseModel):
    """Données modifiables : seuls les champs envoyés sont mis à jour."""
    name: str | None = Field(default=None, min_length=1, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    ip: IPvAnyAddress | None = None
    ssh_port: int | None = Field(default=None, ge=1, le=65535)
    ssh_user: str | None = Field(default=None, min_length=1, max_length=50)
    ssh_password: str | None = Field(default=None, min_length=1, max_length=256)
    snmp_community: str | None = Field(default=None, max_length=100)


class HostRead(BaseModel):
    """Données renvoyées par l'API : les secrets ne sont jamais renvoyés."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    ip: str
    ssh_port: int
    ssh_user: str
    os_info: str | None
    is_up: bool
    last_seen: datetime | None
    created_at: datetime
