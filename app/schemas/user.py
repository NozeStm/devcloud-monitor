"""Schémas Pydantic d'entrée et de sortie pour les utilisateurs."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["admin", "viewer"]


class UserCreate(BaseModel):
    """Données reçues pour créer un compte."""
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)
    role: Role = "viewer"


class UserRead(BaseModel):
    """Données renvoyées par l'API (jamais le mot de passe)."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: Role
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PasswordChange(BaseModel):
    """Changement de son propre mot de passe : l'ancien est exigé."""
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class PasswordReset(BaseModel):
    """Réinitialisation par un admin : l'ancien mot de passe n'est pas nécessaire."""
    new_password: str = Field(min_length=8, max_length=128)
