"""Schémas Pydantic pour l'exécution de commandes et le journal d'audit."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.services.jobs import AllowedCommand


class CommandInfo(BaseModel):
    name: AllowedCommand
    command: str
    description: str


class JobCreate(BaseModel):
    command: AllowedCommand


class BroadcastCreate(BaseModel):
    command: AllowedCommand
    host_ids: list[int] | None = None  # None = toutes les machines


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    host_id: int | None
    host_name: str
    username: str
    command_name: str
    command: str
    status: str
    exit_code: int | None
    stdout: str
    stderr: str
    started_at: datetime
    finished_at: datetime
    duration_ms: float
