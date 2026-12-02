"""Hachage des mots de passe et gestion des tokens JWT."""
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import settings

# Argon2 : algorithme de hachage recommandé pour les mots de passe
password_hash = PasswordHash.recommended()

# Hash factice utilisé quand l'utilisateur n'existe pas, pour que la réponse
# prenne le même temps (empêche de deviner les noms d'utilisateur existants)
DUMMY_HASH = password_hash.hash("mot-de-passe-factice")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_access_token(user_id: int, role: str) -> str:
    """Crée un token JWT signé, valable quelques minutes."""
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {"sub": str(user_id), "role": role, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Vérifie la signature et l'expiration du token, puis renvoie son contenu."""
    return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
