import re
from typing import Literal
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.database import get_db
from app.models import (
    MunicipioAtualizacao,
    MunicipioEntrada,
    MunicipioSaida,
    PaginaResposta,
)
from app.utils import garantir_existe, paginar_consulta, to_api

router = APIRouter(prefix="/municipios", tags=["Municípios"])

CAMPOS_ORDENACAO = {"nome", "uf", "_id", "qtd_contratos", "valor_total"}

@router.post("", response_model=MunicipioSaida, status_code=status.HTTP_201_CREATED)
def criar_municipio(dados: MunicipioEntrada):
    db = get_db()
    garantir_existe(db.ufs, {"_id": dados.uf}, f"UF '{dados.uf}' não encontrada.")
    if db.municipios.find_one({"_id": dados._id}):
        raise HTTPException(
            status_code=409,
            detail=f"Já existe um município cadastrado com o código IBGE {dados._id}.",
        )
    payload = dados.model_dump()
    doc = {
        "_id": payload.pop("_id"),
        **payload
        "qtd_contratos": 0,
        "valor_total": 0.0,
    }
    db.municipios.insert_one(doc)
    return to_api(doc)

@router.get("", response_model=PaginaResposta[MunicipioSaida])
def listar_municipios(
    uf: str | None = Query(default=None, min_length=2, max_length=2),
    nome: str | None = Query(default=None, description="Busca parcial por nome ($regex)"),
    sort_by: str = Query(default="nome"),
    ordem: Literal["asc", "desc"] = Query(default="asc"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=200),
):
    if sort_by not in CAMPOS_ORDENACAO:
        raise HTTPException(
            status_code=422,
            detail=f"Campo de ordenação inválido. Campos válidos: {', '.join(CAMPOS_ORDENACAO)}",
        )

    filtro = {}

    if uf:
        filtro["uf"] = uf.upper()
    if nome:
        filtro["nome"] = {"$regex": re.escape(nome), "$options": "i"}
    db = get_db()
    direcao = 1 if ordem == "asc" else -1
    return paginar_consulta(
        db.municipios, filtro, skip = skip, limit = limit, 
        ordenacao = [(sort_by, direcao)]

    )

@router.get("/{cod_municipio}", response_model=MunicipioSaida)
def obter_municipio(cod_municipio: int):
    db = get_db()
    doc = garantir_existe(
        db.municipios,
        {"_id": cod_municipio},
        f"Município {cod_municipio} não encontrado."
    )
    return to_api(doc)

@router.patch("/{cod_municipio}", response_model=MunicipioSaida)
def atualizar_municipio(cod_municipio: int, dados: MunicipioAtualizacao):
    db = get_db()
    atual = garantir_existe(
        db.municipios,
        {"_id": cod_municipio},
        f"Município {cod_municipio} não encontrado."
    )
    alteracao = dados.model_dump(exclude_unset=True)
    if not alteracao:
        return to_api(atual)
    if "uf" in alteracao:
        garantir_existe(db.ufs, {"_id": alteracao["uf"]}, f"UF '{alteracao['uf']}' não encontrada.")

    db.municipios.update_one({"_id": cod_municipio}, {"$set": alteracao})
    atualizado=  db.municipios.find_one({"_id": cod_municipio})
    return to_api(atualizado)
    

@router.delete("/{cod_municipio}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_municipio(cod_municipio: int):
    db = get_db()
    garantir_existe(
        db.municipios,
        {"_id": cod_municipio},
        f"Município {cod_municipio} não encontrado."
    )

    if db.contratos.find_one({"cod_municipio": cod_municipio}):
        raise HTTPException(
            status_code=409,
            detail="Não é possível remover o município pois existem contratos vinculados a ele.",
        )
    db.municipios.delete_one({"_id": cod_municipio})
    return Response(status_code=status.HTTP_204_NO_CONTENT)

