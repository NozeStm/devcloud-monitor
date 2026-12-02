"""Collecte des métriques en parallèle sur toutes les machines avec asyncio.

Paramiko est bloquant : chaque connexion SSH est lancée dans un thread avec
asyncio.to_thread(), et asyncio.gather() les exécute toutes en même temps.
Résultat : collecter 2 ou 20 machines prend à peu près le même temps.
"""
import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import delete
from sqlmodel import Session, select

from app.config import settings
from app.database import engine
from app.models import Host, Metric
from app.models.base import utcnow
from app.schemas.metrics import DashboardResponse, HostMetrics, HostStatus
from app.services.metrics import collect_metrics
from app.services.ssh_service import SSHError, SSHTarget, target_from_host

logger = logging.getLogger("uvicorn.error")


@dataclass
class _Job:
    host_id: int
    name: str
    target: SSHTarget | None
    error: str | None = None


def _load_jobs() -> list[_Job]:
    """Lit les machines en base et prépare les cibles SSH."""
    jobs = []
    with Session(engine) as session:
        for host in session.exec(select(Host).order_by(Host.id)).all():
            try:
                jobs.append(_Job(host.id, host.name, target_from_host(host)))
            except SSHError as exc:
                jobs.append(_Job(host.id, host.name, None, str(exc)))
    return jobs


async def _collect_one(job: _Job) -> HostStatus:
    if job.target is None:
        return HostStatus(host_id=job.host_id, name=job.name, is_up=False, error=job.error)
    try:
        metrics: HostMetrics = await asyncio.to_thread(collect_metrics, job.target)
    except (SSHError, ValueError) as exc:
        return HostStatus(host_id=job.host_id, name=job.name, is_up=False, error=str(exc))
    return HostStatus(host_id=job.host_id, name=job.name, is_up=True, metrics=metrics)


def _save(statuses: list[HostStatus]) -> None:
    """Enregistre les mesures, met à jour l'état des machines et purge l'ancien historique."""
    with Session(engine) as session:
        for st in statuses:
            host = session.get(Host, st.host_id)
            if host is None:  # supprimée pendant la collecte
                continue
            host.is_up = st.is_up
            if st.metrics:
                m = st.metrics
                host.last_seen = m.collected_at
                host.os_info = f"{m.os_name} ({m.kernel})"
                session.add(Metric(
                    host_id=st.host_id,
                    collected_at=m.collected_at,
                    cpu_percent=m.cpu_percent,
                    ram_used_mb=m.ram_used_mb,
                    ram_total_mb=m.ram_total_mb,
                    ram_percent=m.ram_percent,
                    disk_percent=m.disk_percent,
                    load_avg_1m=m.load_avg_1m,
                ))
            session.add(host)
        limit = utcnow() - timedelta(hours=settings.metrics_retention_hours)
        session.connection().execute(delete(Metric).where(Metric.collected_at < limit))
        session.commit()


async def collect_all() -> DashboardResponse:
    """Collecte toutes les machines EN PARALLÈLE et enregistre les résultats."""
    jobs = await asyncio.to_thread(_load_jobs)
    start = time.perf_counter()
    statuses = list(await asyncio.gather(*(_collect_one(job) for job in jobs)))
    duration = round((time.perf_counter() - start) * 1000, 1)
    await asyncio.to_thread(_save, statuses)

    up = sum(st.is_up for st in statuses)
    logger.info("Collecte : %d/%d machine(s) joignable(s) en %.0f ms", up, len(statuses), duration)
    return DashboardResponse(
        collected_at=utcnow(),
        duration_ms=duration,
        hosts_total=len(statuses),
        hosts_up=up,
        hosts=statuses,
    )


async def run_periodic(interval: int) -> None:
    """Tâche de fond : collecte toutes les `interval` secondes, sans jamais s'arrêter."""
    logger.info("Collecteur démarré (toutes les %d s)", interval)
    while True:
        try:
            await collect_all()
        except Exception:  # une erreur ne doit pas tuer le collecteur
            logger.exception("Erreur pendant la collecte périodique")
        await asyncio.sleep(interval)
