"""Routes de supervision : test de connexion SSH et métriques en direct."""
from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import select

from app.core.deps import CurrentUser, SessionDep
from app.models import Host, Metric
from app.models.base import utcnow
from app.routers.hosts import get_host_or_404
from app.schemas.metrics import DashboardResponse, HostMetrics, MetricRead, PingResult
from app.services.collector import collect_all
from app.services.metrics import collect_metrics
from app.services.ssh_service import SSHAuthError, SSHError, ping, target_from_host

router = APIRouter(prefix="/hosts", tags=["Supervision"])
dashboard_router = APIRouter(tags=["Supervision"])


def _update_status(session: SessionDep, host: Host, up: bool, os_info: str | None = None) -> None:
    host.is_up = up
    if up:
        host.last_seen = utcnow()
    if os_info:
        host.os_info = os_info
    session.add(host)
    session.commit()


@router.post("/{host_id}/ping", response_model=PingResult)
def ping_host(host_id: int, session: SessionDep, _user: CurrentUser):
    """Teste la connexion SSH à la machine et met à jour son état (is_up)."""
    host = get_host_or_404(session, host_id)
    try:
        latency = ping(target_from_host(host))
    except SSHError as exc:
        _update_status(session, host, up=False)
        return PingResult(host_id=host_id, reachable=False, detail=str(exc))
    _update_status(session, host, up=True)
    return PingResult(host_id=host_id, reachable=True, latency_ms=latency, detail="Connexion SSH réussie")


@router.get("/{host_id}/metrics/live", response_model=HostMetrics)
def live_metrics(host_id: int, session: SessionDep, _user: CurrentUser):
    """Se connecte en SSH et renvoie CPU, RAM, disque, charge et OS en direct (~1,5 s)."""
    host = get_host_or_404(session, host_id)
    try:
        metrics = collect_metrics(target_from_host(host))
    except SSHAuthError as exc:
        _update_status(session, host, up=False)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    except SSHError as exc:
        _update_status(session, host, up=False)
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

    _update_status(session, host, up=True, os_info=f"{metrics.os_name} ({metrics.kernel})")
    return metrics


@router.get("/{host_id}/metrics", response_model=list[MetricRead])
def metrics_history(
    host_id: int,
    session: SessionDep,
    _user: CurrentUser,
    limit: int = Query(default=50, ge=1, le=1000, description="Nombre de mesures (les plus récentes)"),
):
    """Historique des mesures enregistrées par le collecteur, de la plus récente à la plus ancienne."""
    get_host_or_404(session, host_id)
    query = (
        select(Metric)
        .where(Metric.host_id == host_id)
        .order_by(Metric.collected_at.desc())
        .limit(limit)
    )
    return session.exec(query).all()


@dashboard_router.get("/dashboard", response_model=DashboardResponse)
async def dashboard(_user: CurrentUser):
    """Collecte TOUTES les machines en parallèle (asyncio) et renvoie leur état.

    Le champ `duration_ms` montre l'intérêt du parallélisme : il reste proche
    de la durée d'une seule machine (~1,5 s), quel que soit le nombre de machines.
    """
    return await collect_all()
