# On importe les outils de SQLModel
from sqlmodel import SQLModel, Field, create_engine


# Cette classe décrit une machine à superviser.
# table=True veut dire : "crée une table 'machine' dans la base de données"
class Machine(SQLModel, table=True):
    # L'id est un numéro unique, donné automatiquement par la base
    id: int | None = Field(default=None, primary_key=True)
    nom: str
    ip: str
    utilisateur: str
    mot_de_passe: str


# On se connecte à la base de données SQLite.
# Le fichier supervision.db sera créé automatiquement.
engine = create_engine("sqlite:///supervision.db")


# Cette fonction crée les tables dans la base si elles n'existent pas encore
def creer_tables():
    SQLModel.metadata.create_all(engine)