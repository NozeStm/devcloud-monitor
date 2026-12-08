# On importe la classe FastAPI depuis la librairie fastapi
from fastapi import FastAPI

# On crée notre application (notre API)
app = FastAPI(title="Mini superviseur")


# Quand quelqu'un fait une requête GET sur l'adresse "/",
# FastAPI appelle la fonction juste en dessous
@app.get("/")
def accueil():
    # On renvoie un dictionnaire Python.
    # FastAPI le transforme automatiquement en JSON.
    return {"message": "Bonjour"}


# Ici, {prenom} est une partie variable de l'adresse.
# Par exemple /bonjour/Nolann donne prenom = "Nolann"
@app.get("/bonjour/{prenom}")
def dire_bonjour(prenom: str):
    return {"message": "Bonjour " + prenom}