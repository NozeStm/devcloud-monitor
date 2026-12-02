"""Routes de gestion des machines supervisées."""
from fastapi import APIRouter, HTTPException, Response, status
from sqlmodel import select

from app.core.crypto import encrypt
from app.core.deps import AdminUser, CurrentUser, SessionDep
from app.models import Host
from app.schemas.host import HostCreate, HostRead, HostUpdate

router = APIRouter(prefix="/hosts", tags=["Machines"])


def get_host_or_404(session: SessionDep, host_id: int) -> Host:
    host = session.get(Host, host_id)
    if host is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Machine introuvable")
    return host


def ensure_name_free(session: SessionDep, name: str) -> None:
    if session.exec(select(Host).where(Host.name == name)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce nom de machine existe déjà")


@router.get("", response_model=list[HostRead])
def list_hosts(session: SessionDep, _user: CurrentUser):
    """Liste toutes les machines."""
    return session.exec(select(Host).order_by(Host.id)).all()


@router.get("/{host_id}", response_model=HostRead)
def get_host(host_id: int, session: SessionDep, _user: CurrentUser):
    """Détail d'une machine."""
    return get_host_or_404(session, host_id)


@router.post("", response_model=HostRead, status_code=status.HTTP_201_CREATED)
def create_host(data: HostCreate, session: SessionDep, _admin: AdminUser):
    """Ajoute une machine (admin). Les identifiants sont chiffrés en AES avant l'enregistrement."""
    ensure_name_free(session, data.name)
    host = Host(
        name=data.name,
        ip=str(data.ip),
        ssh_port=data.ssh_port,
        ssh_user=data.ssh_user,
        ssh_password_enc=encrypt(data.ssh_password),
        snmp_community_enc=encrypt(data.snmp_community) if data.snmp_community else None,
    )
    session.add(host)
    session.commit()
    session.refresh(host)
    return host


@router.patch("/{host_id}", response_model=HostRead)
def update_host(host_id: int, data: HostUpdate, session: SessionDep, _admin: AdminUser):
    """Modifie une machine (admin). Seuls les champs envoyés sont changés."""
    host = get_host_or_404(session, host_id)
    updates = data.model_dump(exclude_unset=True)

    if "name" in updates and updates["name"] not in (None, host.name):
        ensure_name_free(session, updates["name"])
    if "ip" in updates and updates["ip"] is not None:
        updates["ip"] = str(updates["ip"])

    password = updates.pop("ssh_password", None)
    if password:
        host.ssh_password_enc = encrypt(password)

    if "snmp_community" in updates:
        community = updates.pop("snmp_community")
        host.snmp_community_enc = encrypt(community) if community else None

    for field, value in updates.items():
        if value is not None:
            setattr(host, field, value)

    session.add(host)
    session.commit()
    session.refresh(host)
    return host


@router.delete("/{host_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_host(host_id: int, session: SessionDep, _admin: AdminUser):
    """Supprime une machine (admin)."""
    host = get_host_or_404(session, host_id)
    session.delete(host)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
