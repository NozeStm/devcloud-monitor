from fastapi import FastAPI

app = FastAPI(
    title="DevCloud Monitor",
    description="API de supervision et d'administration de machines Linux",
    version="0.1.0",
)


@app.get("/health", tags=["Système"])
def health():
    """Vérifie que l'API répond."""
    return {"status": "ok"}