"""Éléments communs aux modèles."""
from datetime import datetime, timezone


def utcnow() -> datetime:
    """Date et heure actuelles en UTC."""
    return datetime.now(timezone.utc)
