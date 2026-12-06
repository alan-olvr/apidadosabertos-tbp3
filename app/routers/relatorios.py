"""Relatórios e estatísticas (A6): consultas com aggregate() sobre `contratos`.

Estágios usados: $match, $group, $sort, $project, $limit, $lookup e $unwind.
Todos os endpoints aceitam os mesmos filtros opcionais (UF, programa, setor,
porte, tipo de pessoa, zona, intervalo de datas e faixa de valor).
"""
import logging
from datetime import date, datetime, time, timedelta
from enum import Enum
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.database import get_db

logger = logging.getLogger("relatorios")
router = APIRouter(prefix="/relatorios", tags=["Relatórios / Agregações"])

# Modelos de resposta
class CampoAgrupamento(str, Enum):
    uf = "uf"
    programa = "programa"
    setor = "setor"
    porte = "porte"
    tipo_pessoa = "tipo_pessoa"
    urbano_rural = "urbano_rural"

class TipoPessoa(str, Enum):
    PF = "PF"
    PJ = "PJ"

class Zona(str, Enum):
    urbano = "Urbano"
    rural = "Rural"

class OrdenarRanking(str, Enum):
    valor_total = "valor_total"
    qtd_contratos = "qtd_contratos"

class ResumoGeral(BaseModel):
    qtd_contratos: int = 0
    valor_total: float = 0.0
    valor_medio: float = 0.0
    valor_minimo: float | None = None
    valor_maximo: float | None = None
    primeiro_contrato: datetime | None = None
    ultimo_contrato: datetime | None = None

class Grupo(BaseModel):
    grupo: str
    qtd_contratos: int
    valor_total: float
    valor_medio: float
    valor_maximo: float

class PontoMensal(BaseModel):
    mes: str
    qtd_contratos: int
    valor_total: float
    valor_medio: float

class MunicipioRanking(BaseModel):
    cod_municipio: int
    municipio: str | None = None
    uf: str | None = None
    microrregiao: str | None = None
    qtd_contratos: int
    valor_total: float

class MesorregiaoRanking(BaseModel):
    mesorregiao_id: int | None = None
    mesorregiao: str | None = None
    uf: str | None = None
    qtd_municipios: int
    qtd_contratos: int
    valor_total: float

class ProgramaSetor(BaseModel):
    programa: str
    setor: str
    qtd_contratos: int
    valor_total: float

# Filtros comuns e utilitários
def filtros_contratos(
    uf: list[str] | None = Query(default=None, description="Uma ou mais UFs (ex.: uf=CE&uf=PI)."),
    programa: str | None = Query(default=None, description="Nome exato do programa."),
    setor: str | None = Query(default=None, description="Nome exato do setor."),
    porte: str | None = Query(default=None, description="Porte exato (ex.: Mini, Micro)."),
    tipo_pessoa: TipoPessoa | None = Query(default=None, description="PF ou PJ."),
    urbano_rural: Zona | None = Query(default=None, description="Urbano ou Rural."),
    inicio: date | None = Query(default=None, description="Data inicial (AAAA-MM-DD), inclusiva."),
    fim: date | None = Query(default=None, description="Data final (AAAA-MM-DD), inclusiva."),
    valor_min: float | None = Query(default=None, ge=0, description="Valor contratado mínimo."),
    valor_max: float | None = Query(default=None, ge=0, description="Valor contratado máximo."),
) -> dict:
    """Valida os parâmetros e monta o filtro do estágio $match."""
    if inicio and fim and inicio > fim:
        raise HTTPException(status_code=422, detail="A data inicial não pode ser maior que a data final.")
    if valor_min is not None and valor_max is not None and valor_min > valor_max:
        raise HTTPException(status_code=422, detail="valor_min não pode ser maior que valor_max.")

    condicoes: list[dict] = []
    if uf:
        siglas = [u.strip().upper() for u in uf]
        if any(len(s) != 2 or not s.isalpha() for s in siglas):
            raise HTTPException(status_code=422, detail="UF inválida: use a sigla de 2 letras (ex.: CE).")
        condicoes.append({"uf": {"$in": siglas}})
    if programa:
        condicoes.append({"programa": programa})
    if setor:
        condicoes.append({"setor": setor})
    if porte:
        condicoes.append({"porte": porte})
    if tipo_pessoa:
        condicoes.append({"tipo_pessoa": tipo_pessoa.value})
    if urbano_rural:
        condicoes.append({"urbano_rural": urbano_rural.value})

    intervalo_data: dict = {}
    if inicio:
        intervalo_data["$gte"] = datetime.combine(inicio, time.min)
    if fim:
        intervalo_data["$lt"] = datetime.combine(fim + timedelta(days=1), time.min)
    if intervalo_data:
        condicoes.append({"data_contratacao": intervalo_data})

    faixa_valor: dict = {}
    if valor_min is not None:
        faixa_valor["$gte"] = valor_min
    if valor_max is not None:
        faixa_valor["$lte"] = valor_max
    if faixa_valor:
        condicoes.append({"valor_contratado": faixa_valor})

    return {"$and": condicoes} if condicoes else {}

def _agregar(db: Database, pipeline: list[dict]) -> list[dict]:
    try:
        return list(db.contratos.aggregate(pipeline, allowDiskUse=True))
    except PyMongoError as erro:
        logger.exception("Falha ao executar a agregação")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível consultar o banco de dados no momento.",
        ) from erro

def _arredondar(docs: list[dict], campos: tuple[str, ...]) -> list[dict]:
    for doc in docs:
        for campo in campos:
            if doc.get(campo) is not None:
                doc[campo] = round(doc[campo], 2)
    return docs

_ESTATISTICAS = {
    "qtd_contratos": {"$sum": 1},
    "valor_total": {"$sum": "$valor_contratado"},
    "valor_medio": {"$avg": "$valor_contratado"},
}
_MONETARIOS = ("valor_total", "valor_medio", "valor_maximo", "valor_minimo")

# Endpoints
@router.get("/resumo", response_model=ResumoGeral)
def resumo(filtro: dict = Depends(filtros_contratos), db: Database = Depends(get_db)):
    pipeline = [
        {"$match": filtro},
        {"$group": {
            "_id": None,
            **_ESTATISTICAS,
            "valor_minimo": {"$min": "$valor_contratado"},
            "valor_maximo": {"$max": "$valor_contratado"},
            "primeiro_contrato": {"$min": "$data_contratacao"},
            "ultimo_contrato": {"$max": "$data_contratacao"},
        }},
        {"$project": {"_id": 0}},
    ]
    resultado = _arredondar(_agregar(db, pipeline), _MONETARIOS)
    if not resultado or not resultado[0].get("qtd_contratos"):
        return ResumoGeral()  # nenhum contrato para o filtro informado
    return resultado[0]

@router.get("/agrupado", response_model=list[Grupo])
def agrupado(
    por: CampoAgrupamento = Query(description="Campo de agrupamento."),
    filtro: dict = Depends(filtros_contratos),
    db: Database = Depends(get_db),
):
    pipeline = [
        {"$match": filtro},
        {"$group": {
            "_id": f"${por.value}",
            **_ESTATISTICAS,
            "valor_maximo": {"$max": "$valor_contratado"},
        }},
        {"$sort": {"valor_total": -1, "_id": 1}},
        {"$project": {
            "_id": 0, "grupo": "$_id", "qtd_contratos": 1,
            "valor_total": 1, "valor_medio": 1, "valor_maximo": 1,
        }},
    ]
    return _arredondar(_agregar(db, pipeline), _MONETARIOS)

@router.get("/evolucao-mensal", response_model=list[PontoMensal])
def evolucao_mensal(filtro: dict = Depends(filtros_contratos), db: Database = Depends(get_db)):
    pipeline = [
        {"$match": filtro},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m", "date": "$data_contratacao"}},
            **_ESTATISTICAS,
        }},
        {"$sort": {"_id": 1}},
        {"$project": {"_id": 0, "mes": "$_id", "qtd_contratos": 1, "valor_total": 1, "valor_medio": 1}},
    ]
    return _arredondar(_agregar(db, pipeline), _MONETARIOS)

@router.get("/top-municipios", response_model=list[MunicipioRanking])
def top_municipios(
    limite: int = Query(default=10, ge=1, le=100, description="Quantidade de municípios no ranking."),
    ordenar_por: OrdenarRanking = Query(default=OrdenarRanking.valor_total),
    filtro: dict = Depends(filtros_contratos),
    db: Database = Depends(get_db),
):
    pipeline = [
        {"$match": filtro},
        {"$group": {
            "_id": "$cod_municipio",
            "qtd_contratos": {"$sum": 1},
            "valor_total": {"$sum": "$valor_contratado"},
        }},
        {"$sort": {ordenar_por.value: -1, "_id": 1}},
        {"$limit": limite},
        {"$lookup": {
            "from": "municipios",
            "localField": "_id",
            "foreignField": "_id",
            "as": "municipio",
        }},
        {"$unwind": {"path": "$municipio", "preserveNullAndEmptyArrays": True}},
        {"$project": {
            "_id": 0,
            "cod_municipio": "$_id",
            "municipio": "$municipio.nome",
            "uf": "$municipio.uf",
            "microrregiao": "$municipio.microrregiao.nome",
            "qtd_contratos": 1,
            "valor_total": 1,
        }},
    ]
    return _arredondar(_agregar(db, pipeline), _MONETARIOS)

@router.get("/por-mesorregiao", response_model=list[MesorregiaoRanking])
def por_mesorregiao(filtro: dict = Depends(filtros_contratos), db: Database = Depends(get_db)):
    pipeline = [
        {"$match": filtro},
        {"$group": {
            "_id": "$cod_municipio",
            "qtd_contratos": {"$sum": 1},
            "valor_total": {"$sum": "$valor_contratado"},
        }},
        {"$lookup": {
            "from": "municipios",
            "localField": "_id",
            "foreignField": "_id",
            "as": "municipio",
        }},
        {"$unwind": {"path": "$municipio", "preserveNullAndEmptyArrays": True}},
        {"$group": {
            "_id": {
                "id": "$municipio.mesorregiao.id",
                "nome": "$municipio.mesorregiao.nome",
                "uf": "$municipio.uf",
            },
            "qtd_municipios": {"$sum": 1},
            "qtd_contratos": {"$sum": "$qtd_contratos"},
            "valor_total": {"$sum": "$valor_total"},
        }},
        {"$sort": {"valor_total": -1, "_id.nome": 1}},
        {"$project": {
            "_id": 0,
            "mesorregiao_id": "$_id.id",
            "mesorregiao": "$_id.nome",
            "uf": "$_id.uf",
            "qtd_municipios": 1,
            "qtd_contratos": 1,
            "valor_total": 1,
        }},
    ]
    return _arredondar(_agregar(db, pipeline), _MONETARIOS)

@router.get("/programa-setor", response_model=list[ProgramaSetor])
def programa_setor(filtro: dict = Depends(filtros_contratos), db: Database = Depends(get_db)):
    pipeline = [
        {"$match": filtro},
        {"$group": {
            "_id": {"programa": "$programa", "setor": "$setor"},
            "qtd_contratos": {"$sum": 1},
            "valor_total": {"$sum": "$valor_contratado"},
        }},
        {"$sort": {"valor_total": -1, "_id.programa": 1, "_id.setor": 1}},
        {"$project": {
            "_id": 0,
            "programa": "$_id.programa",
            "setor": "$_id.setor",
            "qtd_contratos": 1,
            "valor_total": 1,
        }},
    ]
    return _arredondar(_agregar(db, pipeline), _MONETARIOS)