"""Recálculo manual dos campos agregados de ufs, municipios, programas e setores."""
import logging
import time
from threading import Lock
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.database import get_db
from app.estatisticas import recalcular_estatisticas

logger = logging.getLogger("estatisticas")
router = APIRouter(prefix="/estatisticas", tags=["Estatísticas"])

# Impede dois recálculos ao mesmo tempo
_trava = Lock()

class ResultadoRecalculo(BaseModel):
    mensagem: str
    documentos_atualizados: dict[str, int]
    duracao_ms: int

@router.post("/recalcular", response_model=ResultadoRecalculo)
def recalcular(db: Database = Depends(get_db)):
    if not _trava.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="Já existe um recálculo em andamento. Tente novamente em instantes.",
        )
    try:
        inicio = time.perf_counter()
        atualizados = recalcular_estatisticas(db)
        duracao_ms = round((time.perf_counter() - inicio) * 1000)
        logger.info("Recálculo concluído em %d ms: %s", duracao_ms, atualizados)
        return ResultadoRecalculo(
            mensagem="Estatísticas recalculadas com sucesso.",
            documentos_atualizados=atualizados,
            duracao_ms=duracao_ms,
        )
    except PyMongoError as erro:
        logger.exception("Falha ao recalcular as estatísticas")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível recalcular as estatísticas no momento.",
        ) from erro
    finally:
        _trava.release()