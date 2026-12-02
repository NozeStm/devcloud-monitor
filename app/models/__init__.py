"""Importer ici chaque modèle pour qu'Alembic détecte toutes les tables."""
from app.models.host import Host
from app.models.job import Job
from app.models.metric import Metric
from app.models.user import User

__all__ = ["Host", "Job", "Metric", "User"]
