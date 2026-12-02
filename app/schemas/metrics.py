"""Schémas Pydantic de supervision."""
from datetime import datetime

from pydantic import BaseModel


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
