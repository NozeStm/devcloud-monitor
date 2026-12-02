"""Collecte et analyse des métriques système via SSH (sans agent sur les machines)."""
from app.models.base import utcnow
from app.schemas.metrics import HostMetrics
from app.services.ssh_service import SSHTarget, run_commands

# Commandes Linux standard, présentes sur toute distribution
COMMANDS = {
    "hostname": "hostname",
    "os": "cat /etc/os-release",
    "kernel": "uname -r",
    "cpu": "head -n1 /proc/stat; sleep 1; head -n1 /proc/stat",  # 2 relevés à 1 s d'écart
    "mem": "cat /proc/meminfo",
    "disk": "df -P /",
    "load": "cat /proc/loadavg",
    "uptime": "cat /proc/uptime",
}


def parse_os(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("PRETTY_NAME="):
            return line.split("=", 1)[1].strip().strip('"')
    return "Linux"


def parse_cpu(text: str) -> float:
    """Pourcentage d'utilisation CPU entre deux relevés de /proc/stat."""
    lines = [line for line in text.splitlines() if line.startswith("cpu ")]
    if len(lines) < 2:
        raise ValueError("Relevé CPU incomplet")
    first, second = (list(map(int, line.split()[1:])) for line in lines[:2])
    idle_first = first[3] + first[4]    # idle + iowait
    idle_second = second[3] + second[4]
    total_delta = sum(second) - sum(first)
    idle_delta = idle_second - idle_first
    if total_delta <= 0:
        return 0.0
    return round(100 * (total_delta - idle_delta) / total_delta, 1)


def parse_mem(text: str) -> tuple[int, int]:
    """Renvoie (total_mo, utilisé_mo) à partir de /proc/meminfo."""
    values = {}
    for line in text.splitlines():
        key, _, rest = line.partition(":")
        values[key] = int(rest.split()[0])  # valeurs en kB
    total = values["MemTotal"]
    used = total - values["MemAvailable"]
    return total // 1024, used // 1024


def parse_disk(text: str) -> float:
    """Pourcentage d'occupation de la partition racine."""
    fields = text.strip().splitlines()[-1].split()
    return float(fields[4].rstrip("%"))


def collect_metrics(target: SSHTarget) -> HostMetrics:
    """Se connecte à la machine et renvoie ses métriques actuelles."""
    r = run_commands(target, COMMANDS, timeout=10.0)
    try:
        ram_total, ram_used = parse_mem(r["mem"].stdout)
        return HostMetrics(
            hostname=r["hostname"].stdout.strip(),
            os_name=parse_os(r["os"].stdout),
            kernel=r["kernel"].stdout.strip(),
            cpu_percent=parse_cpu(r["cpu"].stdout),
            ram_total_mb=ram_total,
            ram_used_mb=ram_used,
            ram_percent=round(100 * ram_used / ram_total, 1) if ram_total else 0.0,
            disk_percent=parse_disk(r["disk"].stdout),
            load_avg_1m=float(r["load"].stdout.split()[0]),
            uptime_seconds=int(float(r["uptime"].stdout.split()[0])),
            collected_at=utcnow(),
        )
    except (KeyError, IndexError, ValueError) as exc:
        raise ValueError(f"Réponse inattendue de la machine : {exc}") from exc
