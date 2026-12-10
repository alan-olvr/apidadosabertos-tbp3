import re
from typing import Literal
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.database import get_db
from app.models import (
    PaginaResposta,
    SetorAtualizacao,
    SetorEntrada,
    SetorSaida,
)
from app.utils import garantir_existe, paginar_consulta, to_api, validar_object_id

router = APIRouter(prefix="/setores", tags=["Setores"])

CAMPOS_ORDENACAO = {"nome", "qtd_contratos", "valor_total", "valor_medio", "valor_maximo"}


@router.post("", response_model=SetorSaida, status_code=status.HTTP_201_CREATED)
def criar_setor(dados: SetorEntrada):
    db = get_db()
    doc = {
        **dados.model_dump(),
        "qtd_contratos": 0,
        "valor_total": 0.0,
        "valor_medio": 0.0,
        "valor_maximo": 0.0,
        "qtd_pf": 0,
        "qtd_pj": 0,
    }
    resultado = db.setores.insert_one(doc)
    criado = db.setores.find_one({"_id": resultado.inserted_id})
    return to_api(criado)


@router.get("", response_model=PaginaResposta[SetorSaida])
def listar_setores(
    nome: str | None = Query(default=None, description="Busca parcial por nome do setor ($regex)"),
    uf: str | None = Query(default=None, min_length=2, max_length=2, description="Filtra setores atuantes na UF"),
    sort_by: str = Query(default="valor_total"),
    ordem: Literal["asc", "desc"] = Query(default="desc"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    if sort_by not in CAMPOS_ORDENACAO:
        raise HTTPException(
            status_code=422,
            detail=f"Campo de ordenação inválido. Opções: {', '.join(sorted(CAMPOS_ORDENACAO))}.",
        )

    filtro: dict = {}
    if nome:
        filtro["nome"] = {"$regex": re.escape(nome.strip()), "$options": "i"}
    if uf:
        filtro["ufs_atuantes"] = uf.strip().upper()

    db = get_db()
    direcao = 1 if ordem == "asc" else -1
    return paginar_consulta(db.setores, filtro, skip=skip, limit=limit, ordenacao=[(sort_by, direcao)])


@router.get("/{setor_id}", response_model=SetorSaida)
def obter_setor(setor_id: str):
    oid = validar_object_id(setor_id)
    db = get_db()
    doc = garantir_existe(db.setores, {"_id": oid}, "Setor não encontrado.")
    return to_api(doc)


@router.patch("/{setor_id}", response_model=SetorSaida)
def atualizar_setor(setor_id: str, dados: SetorAtualizacao):
    oid = validar_object_id(setor_id)
    db = get_db()
    atual = garantir_existe(db.setores, {"_id": oid}, "Setor não encontrado.")

    alteracoes = dados.model_dump(exclude_unset=True)
    if not alteracoes:
        return to_api(atual)

    db.setores.update_one({"_id": oid}, {"$set": alteracoes})
    atualizado = db.setores.find_one({"_id": oid})
    return to_api(atualizado)


@router.delete("/{setor_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_setor(setor_id: str):
    oid = validar_object_id(setor_id)
    db = get_db()
    doc = garantir_existe(db.setores, {"_id": oid}, "Setor não encontrado.")

    if db.contratos.find_one({"setor": doc["nome"]}):
        raise HTTPException(
            status_code=409,
            detail=f"Não é possível remover o setor '{doc['nome']}' pois existem contratos vinculados.",
        )

    db.setores.delete_one({"_id": oid})
    return Response(status_code=status.HTTP_204_NO_CONTENT)