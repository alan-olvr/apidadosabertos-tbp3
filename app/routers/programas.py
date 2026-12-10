import re
from typing import Literal
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.database import get_db
from app.models import (
    PaginaResposta,
    ProgramaAtualizacao,
    ProgramaEntrada,
    ProgramaSaida,
)
from app.utils import garantir_existe, paginar_consulta, to_api, validar_object_id

router = APIRouter(prefix="/programas", tags=["Programas"])

CAMPOS_ORDENACAO = {"nome", "qtd_contratos", "valor_total", "valor_medio", "valor_maximo"}


@router.post("", response_model=ProgramaSaida, status_code=status.HTTP_201_CREATED)
def criar_programa(dados: ProgramaEntrada):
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
    resultado = db.programas.insert_one(doc)
    criado = db.programas.find_one({"_id": resultado.inserted_id})
    return to_api(criado)


@router.get("", response_model=PaginaResposta[ProgramaSaida])
def listar_programas(
    nome: str | None = Query(default=None, description="Busca parcial por nome do programa ($regex)"),
    uf: str | None = Query(default=None, min_length=2, max_length=2, description="Filtra programas atuantes na UF"),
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
    return paginar_consulta(db.programas, filtro, skip=skip, limit=limit, ordenacao=[(sort_by, direcao)])


@router.get("/{programa_id}", response_model=ProgramaSaida)
def obter_programa(programa_id: str):
    oid = validar_object_id(programa_id)
    db = get_db()
    doc = garantir_existe(db.programas, {"_id": oid}, "Programa não encontrado.")
    return to_api(doc)


@router.patch("/{programa_id}", response_model=ProgramaSaida)
def atualizar_programa(programa_id: str, dados: ProgramaAtualizacao):
    oid = validar_object_id(programa_id)
    db = get_db()
    atual = garantir_existe(db.programas, {"_id": oid}, "Programa não encontrado.")

    alteracoes = dados.model_dump(exclude_unset=True)
    if not alteracoes:
        return to_api(atual)

    db.programas.update_one({"_id": oid}, {"$set": alteracoes})
    atualizado = db.programas.find_one({"_id": oid})
    return to_api(atualizado)


@router.delete("/{programa_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_programa(programa_id: str):
    oid = validar_object_id(programa_id)
    db = get_db()
    doc = garantir_existe(db.programas, {"_id": oid}, "Programa não encontrado.")

    if db.contratos.find_one({"programa": doc["nome"]}):
        raise HTTPException(
            status_code=409,
            detail=f"Não é possível remover o programa '{doc['nome']}' pois existem contratos vinculados.",
        )

    db.programas.delete_one({"_id": oid})
    return Response(status_code=status.HTTP_204_NO_CONTENT)