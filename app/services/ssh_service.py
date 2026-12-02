"""Connexion SSH aux machines avec Paramiko."""
import socket
import time
from dataclasses import dataclass

import paramiko
from cryptography.exceptions import InvalidTag

from app.core.crypto import decrypt
from app.models import Host


class SSHError(Exception):
    """Erreur générique de connexion ou d'exécution SSH."""


class SSHAuthError(SSHError):
    """Identifiant ou mot de passe refusé par la machine."""


class SSHUnreachableError(SSHError):
    """Machine éteinte, IP incorrecte ou réseau indisponible."""


@dataclass
class SSHTarget:
    host: str
    port: int
    username: str
    password: str


@dataclass
class CommandResult:
    stdout: str
    stderr: str
    exit_code: int


def target_from_host(host: Host) -> SSHTarget:
    """Construit la cible SSH en déchiffrant le mot de passe stocké en base."""
    try:
        password = decrypt(host.ssh_password_enc)
    except (InvalidTag, ValueError) as exc:
        raise SSHError("Impossible de déchiffrer les identifiants (clé AES modifiée ?)") from exc
    return SSHTarget(host=host.ip, port=host.ssh_port, username=host.ssh_user, password=password)


def _connect(target: SSHTarget, timeout: float) -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    # En labo, on accepte automatiquement la clé de la machine au premier contact.
    # En production, il faudrait vérifier son empreinte (fichier known_hosts).
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            hostname=target.host,
            port=target.port,
            username=target.username,
            password=target.password,
            timeout=timeout,
            banner_timeout=timeout,
            auth_timeout=timeout,
            look_for_keys=False,
            allow_agent=False,
        )
    except paramiko.AuthenticationException as exc:
        client.close()
        raise SSHAuthError("Authentification SSH refusée") from exc
    except (socket.timeout, TimeoutError, OSError, paramiko.SSHException) as exc:
        client.close()
        raise SSHUnreachableError(f"Machine injoignable : {exc}") from exc
    return client


def run_commands(target: SSHTarget, commands: dict[str, str], timeout: float = 10.0) -> dict[str, CommandResult]:
    """Ouvre UNE connexion SSH, exécute plusieurs commandes, puis la referme."""
    client = _connect(target, timeout)
    try:
        results: dict[str, CommandResult] = {}
        for key, command in commands.items():
            _, stdout, stderr = client.exec_command(command, timeout=timeout)
            out = stdout.read().decode("utf-8", errors="replace")
            err = stderr.read().decode("utf-8", errors="replace")
            code = stdout.channel.recv_exit_status()
            results[key] = CommandResult(stdout=out, stderr=err, exit_code=code)
        return results
    except (socket.timeout, TimeoutError, paramiko.SSHException) as exc:
        raise SSHUnreachableError(f"Erreur pendant l'exécution : {exc}") from exc
    finally:
        client.close()


def ping(target: SSHTarget, timeout: float = 5.0) -> float:
    """Teste la connexion SSH et renvoie la durée en millisecondes."""
    start = time.perf_counter()
    run_commands(target, {"echo": "echo ok"}, timeout=timeout)
    return round((time.perf_counter() - start) * 1000, 1)
