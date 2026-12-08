from fastapi import FastAPI
from sqlmodel import Session, select

# On importe ce qu'on a écrit dans database.py
from database import Machine, engine, creer_tables

app = FastAPI(title="Mini superviseur")

# Au démarrage de l'API, on crée les tables
creer_tables()


@app.get("/")
def accueil():
    return {"message": "Bonjour"}


# POST = on ENVOIE des données pour créer quelque chose
@app.post("/machines")
def ajouter_machine(machine: Machine):
    # On ouvre une session : c'est une "conversation" avec la base
    with Session(engine) as session:
        session.add(machine)      # on prépare l'ajout de la machine
        session.commit()          # on enregistre pour de vrai
        session.refresh(machine)  # on relit la machine pour récupérer son id
        return machine


# GET = on LIT des données
@app.get("/machines")
def lister_machines():
    with Session(engine) as session:
        # select(Machine) = "SELECT * FROM machine" en SQL
        machines = session.exec(select(Machine)).all()
        return machines