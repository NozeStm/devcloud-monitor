"""Exécution de commandes à distance, limitées à une liste blanche.

L'utilisateur ne choisit jamais le texte de la commande : il choisit un NOM
dans la liste ci-dessous. Impossible donc d'injecter « rm -rf / » ou autre.
"""
import time
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from app.models.base import utcnow
from app.services.ssh_service import SSHError, SSHTarget, run_commands

MAX_OUTPUT = 20_000  # caractères conservés par sortie


class AllowedCommand(StrEnum):
    uptime = "uptime"
    disk_usage = "disk_usage"
    memory = "memory"
    top_processes = "top_processes"
    network_interfaces = "network_interfaces"
    listening_ports = "listening_ports"
    logged_users = "logged_users"
    ssh_service_status = "ssh_service_status"


COMMANDS: dict[AllowedCommand, tuple[str, str]] = {
    AllowedCommand.uptime: ("uptime", "Durée de fonctionnement et charge"),
    AllowedCommand.disk_usage: ("df -h", "Occupation des disques"),
    AllowedCommand.memory: ("free -m", "Utilisation de la mémoire"),
    AllowedCommand.top_processes: ("ps aux --sort=-%cpu | head -n 11", "10 processus les plus gourmands en CPU"),
    AllowedCommand.network_interfaces: ("ip -brief address", "Interfaces réseau et adresses IP"),
    AllowedCommand.listening_ports: ("ss -tuln", "Ports en écoute"),
    AllowedCommand.logged_users: ("who", "Utilisateurs connectés"),
    AllowedCommand.ssh_service_status: ("systemctl status ssh --no-pager", "État du service SSH"),
}


@dataclass
class JobOutcome:
    command: str
    status: str
    exit_code: int | None
    stdout: str
    stderr: str
    started_at: datetime
    finished_at: datetime
    duration_ms: float


def execute(target: SSHTarget, name: AllowedCommand) -> JobOutcome:
    """Exécute une commande autorisée et renvoie son résultat (ne lève pas d'exception)."""
    command = COMMANDS[name][0]
    started = utcnow()
    t0 = time.perf_counter()
    try:
        result = run_commands(target, {"cmd": command}, timeout=15.0)["cmd"]
        status = "success" if result.exit_code == 0 else "failed"
        exit_code, stdout, stderr = result.exit_code, result.stdout, result.stderr
    except SSHError as exc:
        status, exit_code, stdout, stderr = "error", None, "", str(exc)
    return JobOutcome(
        command=command,
        status=status,
        exit_code=exit_code,
        stdout=stdout[:MAX_OUTPUT],
        stderr=stderr[:MAX_OUTPUT],
        started_at=started,
        finished_at=utcnow(),
        duration_ms=round((time.perf_counter() - t0) * 1000, 1),
    )
