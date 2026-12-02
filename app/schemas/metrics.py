"""Schémas Pydantic de supervision."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class HostMetrics(BaseModel):
    hostname: str
    os_name: str
    kernel: str
    cpu_percent: float
    ram_total_mb: int
    ram_used_mb: int
    ram_percent: float
    disk_percent: float
    load_avg_1m: float
    uptime_seconds: int
    collected_at: datetime


class PingResult(BaseModel):
    host_id: int
    reachable: bool
    latency_ms: float | None = None
    detail: str


class MetricRead(BaseModel):
    """Une mesure de l'historique."""
    model_config = ConfigDict(from_attributes=True)

    collected_at: datetime
    cpu_percent: float
    ram_used_mb: int
    ram_total_mb: int
    ram_percent: float
    disk_percent: float
    load_avg_1m: float


class HostStatus(BaseModel):
    """État d'une machine lors d'une collecte."""
    host_id: int
    name: str
    is_up: bool
    error: str | None = None
    metrics: HostMetrics | None = None


class DashboardResponse(BaseModel):
    """Résultat d'une collecte parallèle sur toutes les machines."""
    collected_at: datetime
    duration_ms: float
    hosts_total: int
    hosts_up: int
    hosts: list[HostStatus]
