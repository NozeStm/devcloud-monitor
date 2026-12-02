"""Routes d'exécution de commandes à distance et journal d'audit."""
import asyncio

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import Session, select

from app.core.deps import AdminUser, CurrentUser, SessionDep
from app.database import engine
from app.models import Host, Job, User
from app.models.base import utcnow
from app.routers.hosts import get_host_or_404
from app.schemas.job import BroadcastCreate, CommandInfo, JobCreate, JobRead
from app.services.jobs import COMMANDS, AllowedCommand, JobOutcome, execute
from app.services.ssh_service import SSHError, SSHTarget, target_from_host

router = APIRouter(tags=["Commandes à distance"])


def _build_job(host_id: int, host_name: str, user: User, name: AllowedCommand, out: JobOutcome) -> Job:
    return Job(
        host_id=host_id,
        host_name=host_name,
        user_id=user.id,
        username=user.username,
        command_name=name.value,
        command=out.command,
        status=out.status,
        exit_code=out.exit_code,
        stdout=out.stdout,
        stderr=out.stderr,
        started_at=out.started_at,
        finished_at=out.finished_at,
        duration_ms=out.duration_ms,
    )


def _safe_execute(target: SSHTarget | None, error: str | None, name: AllowedCommand) -> JobOutcome:
    if target is None:
        now = utcnow()
        return JobOutcome(COMMANDS[name][0], "error", None, "", error or "Cible invalide", now, now, 0)
    return execute(target, name)


@router.get("/commands", response_model=list[CommandInfo])
def list_commands(_user: CurrentUser):
    """Liste blanche des commandes autorisées."""
    return [CommandInfo(name=n, command=c, description=d) for n, (c, d) in COMMANDS.items()]


@router.post("/hosts/{host_id}/jobs", response_model=JobRead, status_code=status.HTTP_201_CREATED)
def run_job(host_id: int, data: JobCreate, session: SessionDep, admin: AdminUser):
    """Exécute une commande autorisée sur une machine (admin) et l'enregistre dans le journal."""
    host = get_host_or_404(session, host_id)
    try:
        target, error = target_from_host(host), None
    except SSHError as exc:
        target, error = None, str(exc)
    outcome = _safe_execute(target, error, data.command)
    job = _build_job(host.id, host.name, admin, data.command, outcome)
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@router.post("/jobs/broadcast", response_model=list[JobRead], status_code=status.HTTP_201_CREATED)
async def broadcast_job(data: BroadcastCreate, admin: AdminUser):
    """Exécute la même commande sur plusieurs machines EN PARALLÈLE (admin).

    Laisser `host_ids` à `null` pour viser toutes les machines.
    """
    admin_id, admin_name = admin.id, admin.username

    def load_targets():
        with Session(engine) as session:
            query = select(Host).order_by(Host.id)
            if data.host_ids is not None:
                query = query.where(Host.id.in_(data.host_ids))
            items = []
            for host in session.exec(query).all():
                try:
                    items.append((host.id, host.name, target_from_host(host), None))
                except SSHError as exc:
                    items.append((host.id, host.name, None, str(exc)))
            return items

    targets = await asyncio.to_thread(load_targets)
    if not targets:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Aucune machine trouvée")

    outcomes = await asyncio.gather(
        *(asyncio.to_thread(_safe_execute, target, error, data.command) for _, _, target, error in targets)
    )

    def save():
        user = User(id=admin_id, username=admin_name, hashed_password="", role="admin")
        with Session(engine) as session:
            jobs = [
                _build_job(host_id, host_name, user, data.command, out)
                for (host_id, host_name, _, _), out in zip(targets, outcomes)
            ]
            session.add_all(jobs)
            session.commit()
            return [JobRead.model_validate(job) for job in jobs]

    return await asyncio.to_thread(save)


@router.get("/jobs", response_model=list[JobRead])
def list_jobs(
    session: SessionDep,
    _admin: AdminUser,
    host_id: int | None = Query(default=None, description="Filtrer par machine"),
    limit: int = Query(default=50, ge=1, le=500),
):
    """Journal d'audit : qui a exécuté quoi, sur quelle machine, et avec quel résultat (admin)."""
    query = select(Job).order_by(Job.started_at.desc()).limit(limit)
    if host_id is not None:
        query = query.where(Job.host_id == host_id)
    return session.exec(query).all()


@router.get("/jobs/{job_id}", response_model=JobRead)
def get_job(job_id: int, session: SessionDep, _admin: AdminUser):
    """Détail d'une exécution (admin)."""
    job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exécution introuvable")
    return job
