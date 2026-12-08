"""Routes d'authentification et de gestion des comptes."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import func, select

from app.core.deps import AdminUser, CurrentUser, SessionDep, get_current_user_optional
from app.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from app.models import User
from app.schemas.user import PasswordChange, PasswordReset, Token, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["Authentification"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(
    data: UserCreate,
    session: SessionDep,
    current_user: Annotated[User | None, Depends(get_current_user_optional)],
):
    """Crée un compte.

    - Le **tout premier compte** est créé sans être connecté et devient automatiquement **admin**.
    - Ensuite, **seul un admin** peut créer de nouveaux comptes.
    """
    nb_users = session.exec(select(func.count()).select_from(User)).one()

    if nb_users == 0:
        role = "admin"
    else:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentification requise",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Seul un administrateur peut créer des comptes",
            )
        role = data.role

    if session.exec(select(User).where(User.username == data.username)).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ce nom d'utilisateur existe déjà",
        )

    user = User(username=data.username, hashed_password=hash_password(data.password), role=role)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
):
    """Vérifie l'identifiant et le mot de passe, puis renvoie un token JWT."""
    user = session.exec(select(User).where(User.username == form.username)).first()

    if user is None:
        verify_password(form.password, DUMMY_HASH)  # même durée de réponse
        valid = False
    else:
        valid = verify_password(form.password, user.hashed_password)

    if not valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiant ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.id, user.role))


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser):
    """Renvoie l'utilisateur connecté."""
    return user


@router.get("/users", response_model=list[UserRead])
def list_users(session: SessionDep, _admin: AdminUser):
    """Liste tous les comptes (réservé aux admins)."""
    return session.exec(select(User).order_by(User.id)).all()


@router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_my_password(data: PasswordChange, session: SessionDep, user: CurrentUser):
    """Change le mot de passe de l'utilisateur connecté (l'ancien mot de passe est exigé)."""
    if not verify_password(data.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mot de passe actuel incorrect",
        )
    if data.new_password == data.current_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le nouveau mot de passe doit être différent de l'ancien",
        )
    user.hashed_password = hash_password(data.new_password)
    session.add(user)
    session.commit()


@router.put("/users/{user_id}/password", status_code=status.HTTP_204_NO_CONTENT)
def reset_user_password(user_id: int, data: PasswordReset, session: SessionDep, _admin: AdminUser):
    """Réinitialise le mot de passe de n'importe quel compte (admin)."""
    target = session.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable")
    target.hashed_password = hash_password(data.new_password)
    session.add(target)
    session.commit()
