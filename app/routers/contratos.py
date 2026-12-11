import re
from datetime import datetime, time
from typing import Literal
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.database import get_db
from app.models import (
    ContratoAtualizacao,
    ContratoEntrada,
    ContratoSaida,
    PaginaResposta,
)
from app.utils import garantir_existe, paginar_consulta, to_api, validar_object_id

router = APIRouter(prefix="/contratos", tags=["Contratos"])

CAMPOS_ORDENACAO = {
    "data_contratacao",
    "valor_contratado",
    "codigo_contrato",
    "uf",
    "cod_municipio",
    "programa",
    "setor",
}

def validar_referencias(db, uf: str | None = None, cod_municipio: int | None = None) -> None:
    if uf is not None:
        garantir_existe(
            db.ufs,
            {"_id": uf},
            f"UF {uf} não encontrada.",
        )
    if cod_municipio is not None:
        municipio = garantir_existe(
            db.municipios,
            {"_id": cod_municipio},
            f"Município com código IBGE {cod_municipio} não encontrado.",
        )
        if uf is not None and municipio.get("uf") != uf:
            raise HTTPException(
                status_code=422,
                detail=f"O município {cod_municipio} ({municipio.get('nome')}) pertence à UF '{municipio.get('uf')}', e não a '{uf}'.",
            )
        
def montar_filtro_contratos(
    uf: list[str] | None = None,
    cod_municipio: int | None = None,
    programa: str | None = None,
    programa_ne: str | None = None,
    setor: str | None = None,
    porte: str | None = None,
    tipo_pessoa: Literal["PF", "PJ"] | None = None,
    urbano_rural: Literal["Urbano", "Rural"] | None = None,
    codigo_regex: str | None = None,
    busca: str | None = None,
    valor_gt: float | None = None,
    valor_gte: float | None = None,
    valor_lt: float | None = None,
    valor_lte: float | None = None,
    data_inicio: datetime | None = None,
    data_fim: datetime | None = None,
) -> dict:
    condicoes: list[dict] = []

    if uf:
        siglas = [u.strip().upper() for u in uf if u.strip()]
        if siglas:
            condicoes.append({"uf": {"$in": siglas}})

    if cod_municipio is not None:
        condicoes.append({"cod_municipio": cod_municipio})

    if programa:
        condicoes.append({"programa": programa.strip()})

    if programa_ne:
        condicoes.append({"programa": {"$ne": programa_ne.strip()}})

    if setor:
        condicoes.append({"setor": setor.strip()})

    if porte:
        condicoes.append({"porte": porte.strip()})

    if tipo_pessoa:
        condicoes.append({"tipo_pessoa": tipo_pessoa})

    if urbano_rural:
        condicoes.append({"urbano_rural": urbano_rural})

    if codigo_regex:
        padrao = re.escape(codigo_regex.strip())
        condicoes.append({"codigo_contrato": {"$regex": padrao, "$options": "i"}})

    if busca:
        padrao = re.escape(busca.strip())
        condicoes.append(
            {
                "$or": [
                    {"codigo_contrato": {"$regex": padrao, "$options": "i"}},
                    {"programa": {"$regex": padrao, "$options": "i"}},
                    {"setor": {"$regex": padrao, "$options": "i"}},
                ]
            }
        )
    faixa_valor: dict = {}
    if valor_gt is not None:
        faixa_valor["$gt"] = valor_gt

    if valor_gte is not None:
        faixa_valor["$gte"] = valor_gte

    if valor_lt is not None:
        faixa_valor["$lt"] = valor_lt

    if valor_lte is not None:
        faixa_valor["$lte"] = valor_lte

    if faixa_valor:
        condicoes.append({"valor_contratado": faixa_valor})

    if data_inicio and data_fim and data_inicio > data_fim:
        raise HTTPException(
            status_code=422,
            detail="A data inicial (data_inicio) não pode ser maior que a data final (data_fim).",
        )
    faixa_data: dict = {}
    if data_inicio is not None:
        faixa_data["$gte"] = data_inicio

    if data_fim is not None:
        if data_fim.time() == time(0, 0):
            data_fim = data_fim.replace(hour=23, minute=59, second=59, microsecond=999999)
        faixa_data["$lte"] = data_fim

    if faixa_data:
        condicoes.append({"data_contratacao": faixa_data})

    if not condicoes:
        return {}

    if len(condicoes) == 1:
        return condicoes[0]
    return {"$and": condicoes}


@router.post("", response_model=ContratoSaida, status_code=status.HTTP_201_CREATED)
def criar_contrato(dados: ContratoEntrada):
    db = get_db()
    validar_referencias(db, uf=dados.uf, cod_municipio=dados.cod_municipio)
    payload = dados.model_dump()
    resultado = db.contratos.insert_one(payload)
    criado = db.contratos.find_one({"_id": resultado.inserted_id})
    return to_api(criado)

@router.get("", response_model=PaginaResposta[ContratoSaida])
def listar_contratos(
    uf: list[str] | None = Query(default=None, description="Filtra por uma ou mais UFs ($in)"),
    cod_municipio: int | None = Query(default=None, gt=0),
    programa: str | None = Query(default=None),
    programa_ne: str | None = Query(default=None, description="Exclui um programa ($ne)"),
    setor: str | None = Query(default=None),
    porte: str | None = Query(default=None),
    tipo_pessoa: Literal["PF", "PJ"] | None = Query(default=None),
    urbano_rural: Literal["Urbano", "Rural"] | None = Query(default=None),
    codigo_regex: str | None = Query(default=None, description="Busca parcial no código do contrato ($regex)"),
    busca: str | None = Query(default=None, description="Busca textual em código, programa ou setor ($or + $regex)"),
    valor_gt: float | None = Query(default=None, ge=0, description="Valor estritamente maior ($gt)"),
    valor_gte: float | None = Query(default=None, ge=0, description="Valor maior ou igual ($gte)"),
    valor_lt: float | None = Query(default=None, ge=0, description="Valor estritamente menor ($lt)"),
    valor_lte: float | None = Query(default=None, ge=0, description="Valor menor ou igual ($lte)"),
    data_inicio: datetime | None = Query(default=None, description="Data inicial ISO (ex: 2022-03-01)"),
    data_fim: datetime | None = Query(default=None, description="Data final ISO (ex: 2022-03-31)"),
    sort_by: str = Query(default="data_contratacao", description="Campo para ordenação"),
    ordem: Literal["asc", "desc"] = Query(default="desc", description="Direção da ordenação"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=200),
):
    if sort_by not in CAMPOS_ORDENACAO:
        raise HTTPException(
            status_code=422,
            detail=f"Campo de ordenação inválido. Opções permitidas: {', '.join(sorted(CAMPOS_ORDENACAO))}.",
        )

    db = get_db()
    
    filtro = montar_filtro_contratos(
        uf=uf,
        cod_municipio=cod_municipio,
        programa=programa,
        programa_ne=programa_ne,
        setor=setor,
        porte=porte,
        tipo_pessoa=tipo_pessoa,
        urbano_rural=urbano_rural,
        codigo_regex=codigo_regex,
        busca=busca,
        valor_gt=valor_gt,
        valor_gte=valor_gte,
        valor_lt=valor_lt,
        valor_lte=valor_lte,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )
    direcao = 1 if ordem == "asc" else -1
    return paginar_consulta(db.contratos, filtro, skip = skip, limit = limit, ordenacao = [(sort_by, direcao)])

@router.get("/por-periodo", response_model=PaginaResposta[ContratoSaida])
def consultar_contratos_por_periodo(
    data_inicio: datetime = Query(..., description="Início do período (ex: 2022-01-01)"),
    data_fim: datetime = Query(..., description="Fim do período (ex: 2022-01-31)"),
    uf: list[str] | None = Query(default=None),
    programa: str | None = Query(default=None),
    setor: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=200),
):
    db = get_db()
    filtro = montar_filtro_contratos(
        uf=uf,
        programa=programa,
        setor=setor,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )
    return paginar_consulta(db.contratos, filtro, skip=skip, limit=limit, ordenacao=[("data_contratacao", 1)])

@router.get("/{contrato_id}", response_model=ContratoSaida)
def obter_contrato(contrato_id: str):
    oid = validar_object_id(contrato_id)
    db = get_db()
    doc = garantir_existe(db.contratos, {"_id": oid}, f"Contrato não encontrado.")
    return to_api(doc)

@router.patch("/{contrato_id}", response_model=ContratoSaida)
def atualizar_contrato(contrato_id: str, dados: ContratoAtualizacao):
    oid = validar_object_id(contrato_id)
    db = get_db()
    atual = garantir_existe(db.contratos, {"_id": oid}, f"Contrato não encontrado.")

    alteracoes = dados.model_dump(exclude_unset=True)
    if not alteracoes:
        return to_api(atual)
    nova_uf = alteracoes.get("uf", atual.get("uf"))
    novo_mun = alteracoes.get("cod_municipio", atual.get("cod_municipio"))
    if "uf" in alteracoes or "cod_municipio" in alteracoes:
        validar_referencias(db, uf=nova_uf, cod_municipio=novo_mun)

    db.contratos.update_one({"_id": oid}, {"$set": alteracoes})
    atualizado = db.contratos.find_one({"_id": oid})
    return to_api(atualizado)

@router.delete("/lote")
def deletar_contratos_em_lote(
    uf: list[str] | None = Query(default=None, description="Uma ou mais UFs ($in)"),
    cod_municipio: int | None = Query(default=None, gt=0),
    programa: str | None = Query(default=None),
    setor: str | None = Query(default=None),
    data_inicio: datetime | None = Query(default=None, description="Data inicial ISO (ex: 2022-03-01)"),
    data_fim: datetime | None = Query(default=None, description="Data final ISO (ex: 2022-03-31)"),
):
    filtro = montar_filtro_contratos(
        uf=uf,
        cod_municipio=cod_municipio,
        programa=programa,
        setor=setor,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )
    if not filtro:
        raise HTTPException(
            status_code=400,
            detail="Informe ao menos um filtro para a exclusão em lote.",
        )

    db = get_db()
    resultado = db.contratos.delete_many(filtro)
    return {"removidos": resultado.deleted_count}

@router.delete("/{contrato_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_contrato(contrato_id: str):
    oid = validar_object_id(contrato_id)
    db = get_db()
    resultado = db.contratos.delete_one({"_id": oid})
    if resultado.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Contrato não encontrado.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)