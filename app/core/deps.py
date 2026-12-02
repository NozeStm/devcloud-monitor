"""Dépendances FastAPI réutilisables : session, utilisateur connecté, rôle admin."""
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from app.core.security import decode_access_token
from app.database import get_session
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

SessionDep = Annotated[Session, Depends(get_session)]


def _user_from_token(token: str, session: Session) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token invalide ou expiré",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise credentials_error
    user = session.get(User, user_id)
    if user is None:
        raise credentials_error
    return user


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep
) -> User:
    """Renvoie l'utilisateur connecté, ou une erreur 401."""
    return _user_from_token(token, session)


def get_current_user_optional(
    token: Annotated[str | None, Depends(oauth2_scheme_optional)], session: SessionDep
) -> User | None:
    """Comme get_current_user, mais renvoie None si aucun token n'est fourni."""
    if token is None:
        return None
    return _user_from_token(token, session)


def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    """Autorise uniquement les administrateurs (sinon erreur 403)."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Action réservée aux administrateurs",
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_admin)]
