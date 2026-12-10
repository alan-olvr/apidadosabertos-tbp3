import re
from typing import Literal
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.database import get_db
from app.models import PaginaResposta, UFAtualizacao, UFEntrada, UFSaida
from app.utils import garantir_existe, paginar_consulta, to_api

router = APIRouter(prefix="/ufs", tags=["UFs"])

CAMPOS_ORDENACAO = {"_id", "nome", "qtd_municipios", "qtd_contratos", "valor_total", "valor_medio"}

@router.post("", response_model=UFSaida, status_code=status.HTTP_201_CREATED)
def criar_uf(dados: UFEntrada):
    db = get_db()
    if db.ufs.find_one({"_id": dados._id}):
        raise HTTPException(
            status_code=409,
            detail=f"Já existe uma UF cadastrada com o código {dados._id}.",
        )
    payload = dados.model_dump()
    doc = {
        "_id": payload.pop("_id"),
        **payload,
        "qtd_municipios": 0,
        "qtd_contratos": 0,
        "valor_total": 0.0,
        "valor_medio": 0.0,
        "data_primeiro_contrato": None,
        "data_ultimo_contrato": None,
    }
    db.ufs.insert_one(doc)
    return to_api(doc)

@router.get("", response_model=PaginaResposta[UFSaida])
def listar_ufs(
    nome: str | None = Query(default=None, description="Busca parcial por nome da UF ($regex)"),
    sort_by: str = Query(default="_id"),
    ordem: Literal["asc", "desc"] = Query(default="asc"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=50),
):
    if sort_by not in CAMPOS_ORDENACAO:
        raise HTTPException(
            status_code=422,
            detail=f"Campo de ordenação inválido. Opções: {', '.join(sorted(CAMPOS_ORDENACAO))}.",
            )

    filtro = {}
    if nome:
        filtro["nome"] = {"$regex": re.escape(nome.strip()), "$options": "i"}

    db = get_db()
    direcao = 1 if ordem == "asc" else -1
    return paginar_consulta(
        db.ufs, filtro, skip=skip, limit=limit, ordenacao=[(sort_by, direcao)]
    )

@router.get("/{sigla}", response_model=UFSaida)
def obter_uf(sigla: str):
    db = get_db()
    doc = garantir_existe(db.ufs, {"_id": sigla.strip().upper()}, f"UF '{sigla}' não encontrada.")
    return to_api(doc)

@router.patch("/{sigla}", response_model=UFSaida)
def atualizar_uf(sigla: str, dados: UFAtualizacao):
    chave = sigla.strip().upper()
    db = get_db()
    atual = garantir_existe(db.ufs, {"_id": chave}, f"UF '{chave}' não encontrada.")

    alteracoes = dados.model_dump(exclude_unset=True)
    if not alteracoes:
        return to_api(atual)

    db.ufs.update_one({"_id": chave}, {"$set": alteracoes})
    atualizado = db.ufs.find_one({"_id": chave})
    return to_api(atualizado)

@router.delete("/{sigla}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_uf(sigla: str):
    chave = sigla.strip().upper()
    db = get_db()
    garantir_existe(db.ufs, {"_id": chave}, f"UF '{chave}' não encontrada.")

    if db.municipios.find_one({"uf": chave}) or db.contratos.find_one({"uf": chave}):
        raise HTTPException(
            status_code=409,
            detail=f"Não é possível remover a UF '{chave}' pois existem municípios ou contratos vinculados.",
        )

    db.ufs.delete_one({"_id": chave})
    return Response(status_code=status.HTTP_204_NO_CONTENT)