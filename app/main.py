from fastapi import FastAPI

from app.database import get_db
from app.routers import relatorios, estatisticas

app = FastAPI(
    title="API FNE 2022",
    description="FastAPI + PyMongo com dados abertos do FNE (SUDENE).",
    version="1.0.0",
)

app.include_router(relatorios.router)
app.include_router(estatisticas.router)

@app.get("/", tags=["Sistema"])
def home():
    return {"mensagem": "API FNE 2022 ativa.", "documentacao": "/docs"}


@app.get("/saude", tags=["Sistema"])
def saude():
    get_db().client.admin.command("ping")
    return {"mongodb": "ok", "banco": get_db().name}