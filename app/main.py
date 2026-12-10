import logging
import time
from fastapi import FastAPI, Request

from app.routers import contratos 
from app.errors import registrar_handlers_erro
from app.database import get_db
from app.routers import contratos, relatorios, estatisticas

from app.routers import (
    contratos,
    estatisticas,
    municipios,
    programas,
    relatorios,
    setores,
    ufs,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger("api.main")

app = FastAPI(
    title="API FNE 2022",
    description="FastAPI + PyMongo com dados abertos do FNE (SUDENE).",
    version="1.0.0",
)

registrar_handlers_erro(app)

@app.middleware("http")
async def log_requisicoes(request: Request, call_next):
    inicio = time.perf_counter()
    resposta = await call_next(request)
    duracao = (time.perf_counter() - inicio) * 1000
    logger.info(
        "%s %s - %d (%.2f ms)",
        request.method,
        request.url.path,
        resposta.status_code,
        duracao,
    )
    return resposta


app.include_router(relatorios.router)
app.include_router(estatisticas.router)
app.include_router(contratos.router)
app.include_router(municipios.router)
app.include_router(ufs.router)
app.include_router(programas.router)
app.include_router(setores.router)

@app.get("/", tags=["Sistema"])
def home():
    return {"mensagem": "API FNE 2022 ativa.", "documentacao": "/docs"}


@app.get("/saude", tags=["Sistema"])
def saude():
    get_db().client.admin.command("ping")
    return {"mongodb": "ok", "banco": get_db().name}