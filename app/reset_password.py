"""Script de secours : réinitialise le mot de passe d'un compte directement en base.

Utilisation (dans le conteneur) :
    docker compose exec api python -m app.reset_password <nom_utilisateur>
Le nouveau mot de passe est demandé de façon masquée.
"""
import getpass
import sys

from sqlmodel import Session, select

from app.core.security import hash_password
from app.database import engine
from app.models import User


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage : python -m app.reset_password <nom_utilisateur>")
        return 1
    username = sys.argv[1]

    with Session(engine) as session:
        user = session.exec(select(User).where(User.username == username)).first()
        if user is None:
            existing = ", ".join(u.username for u in session.exec(select(User)).all()) or "aucun"
            print(f"Utilisateur « {username} » introuvable. Comptes existants : {existing}")
            return 1

        password = getpass.getpass("Nouveau mot de passe (8 caractères minimum) : ")
        if len(password) < 8:
            print("Mot de passe trop court.")
            return 1
        if password != getpass.getpass("Confirmer le mot de passe : "):
            print("Les deux saisies ne correspondent pas.")
            return 1

        user.hashed_password = hash_password(password)
        session.add(user)
        session.commit()
        print(f"Mot de passe de « {username} » ({user.role}) réinitialisé.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
