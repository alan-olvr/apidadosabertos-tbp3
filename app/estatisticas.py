"""Recalcula os campos agregados das coleções ufs, municipios, programas e setores
a partir da coleção `contratos`, usando o aggregate() do MongoDB.

Esses campos são um "snapshot": ficam desatualizados quando contratos são
inseridos, alterados ou removidos pela API. Basta chamar recalcular_estatisticas().
"""
import logging
from pymongo import UpdateOne
from pymongo.database import Database

logger = logging.getLogger("estatisticas")

def _contar_se(campo: str, valor: str) -> dict:
    return {"$sum": {"$cond": [{"$eq": [campo, valor]}, 1, 0]}}

def _agrupar(db: Database, campo: str, extras: dict | None = None) -> list[dict]:
    pipeline = [
        {
            "$group": {
                "_id": f"${campo}",
                "qtd_contratos": {"$sum": 1},
                "valor_total": {"$sum": "$valor_contratado"},
                **(extras or {}),
            }
        },
        {"$sort": {"_id": 1}},
    ]
    return list(db.contratos.aggregate(pipeline, allowDiskUse=True))

def _media(grupo: dict) -> float:
    return round(grupo["valor_total"] / grupo["qtd_contratos"], 2)

def recalcular_municipios(db: Database) -> int:
    db.municipios.update_many({}, {"$set": {"qtd_contratos": 0, "valor_total": 0.0}})
    ops = [
        UpdateOne(
            {"_id": g["_id"]},
            {"$set": {"qtd_contratos": g["qtd_contratos"], "valor_total": round(g["valor_total"], 2)}},
        )
        for g in _agrupar(db, "cod_municipio")
    ]
    if ops:
        db.municipios.bulk_write(ops, ordered=False)
    return len(ops)

def recalcular_ufs(db: Database) -> int:
    db.ufs.update_many(
        {},
        {"$set": {
            "qtd_municipios": 0, "qtd_contratos": 0, "valor_total": 0.0, "valor_medio": 0.0,
            "data_primeiro_contrato": None, "data_ultimo_contrato": None,
        }},
    )
    extras = {
        "municipios": {"$addToSet": "$cod_municipio"},
        "primeiro": {"$min": "$data_contratacao"},
        "ultimo": {"$max": "$data_contratacao"},
    }
    ops = [
        UpdateOne(
            {"_id": g["_id"]},
            {"$set": {
                "qtd_municipios": len(g["municipios"]),
                "qtd_contratos": g["qtd_contratos"],
                "valor_total": round(g["valor_total"], 2),
                "valor_medio": _media(g),
                "data_primeiro_contrato": g["primeiro"],
                "data_ultimo_contrato": g["ultimo"],
            }},
        )
        for g in _agrupar(db, "uf", extras)
    ]
    if ops:
        db.ufs.bulk_write(ops, ordered=False)
    return len(ops)

def _recalcular_dimensao(db: Database, colecao: str, campo: str, lista_campo: str, lista_origem: str) -> int:
    """programas (campo=programa) e setores (campo=setor), com o array da relação N:N."""
    db[colecao].update_many(
        {},
        {"$set": {
            "qtd_contratos": 0, "valor_total": 0.0, "valor_medio": 0.0, "valor_maximo": 0.0,
            "qtd_pf": 0, "qtd_pj": 0, "ufs_atuantes": [], lista_campo: [],
        }},
    )
    extras = {
        "valor_maximo": {"$max": "$valor_contratado"},
        "qtd_pf": _contar_se("$tipo_pessoa", "PF"),
        "qtd_pj": _contar_se("$tipo_pessoa", "PJ"),
        "ufs_atuantes": {"$addToSet": "$uf"},
        "relacionados": {"$addToSet": f"${lista_origem}"},
    }
    ops = [
        UpdateOne(
            {"nome": g["_id"]},
            {"$set": {
                "qtd_contratos": g["qtd_contratos"],
                "valor_total": round(g["valor_total"], 2),
                "valor_medio": _media(g),
                "valor_maximo": g["valor_maximo"],
                "qtd_pf": g["qtd_pf"],
                "qtd_pj": g["qtd_pj"],
                "ufs_atuantes": sorted(g["ufs_atuantes"]),
                lista_campo: sorted(g["relacionados"]),
            }},
            upsert=True,
        )
        for g in _agrupar(db, campo, extras)
    ]
    if ops:
        db[colecao].bulk_write(ops, ordered=False)
    return len(ops)

def recalcular_programas(db: Database) -> int:
    return _recalcular_dimensao(db, "programas", "programa", "setores", "setor")

def recalcular_setores(db: Database) -> int:
    return _recalcular_dimensao(db, "setores", "setor", "programas", "programa")

def recalcular_estatisticas(db: Database) -> dict:
    resultado = {
        "ufs": recalcular_ufs(db),
        "municipios": recalcular_municipios(db),
        "programas": recalcular_programas(db),
        "setores": recalcular_setores(db),
    }
    logger.info("Estatísticas recalculadas: %s", resultado)
    return resultado