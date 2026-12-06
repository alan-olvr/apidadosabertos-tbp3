"""Consultas estatísticas (aggregate) que alimentam os gráficos e o relatório.

Todas leem a coleção `contratos` e, quando precisam de nomes, fazem $lookup
na coleção `municipios`.
"""
from pymongo.database import Database

CAMPOS_PERMITIDOS = {"uf", "programa", "setor", "porte", "tipo_pessoa", "urbano_rural"}

LIMITES_FAIXAS = [0, 2_000, 5_000, 6_000, 6_001, 10_000, 100_000, 1_000_000, 10_000_000, 1_000_000_000]
ROTULOS_FAIXAS = {
    0: "até 2 mil",
    2_000: "2 a 5 mil",
    5_000: "5 a 6 mil",
    6_000: "R$ 6 mil",
    6_001: "6 a 10 mil",
    10_000: "10 a 100 mil",
    100_000: "100 mil a 1 mi",
    1_000_000: "1 a 10 mi",
    10_000_000: "acima de 10 mi",
}

def _agregar(db: Database, pipeline: list[dict]) -> list[dict]:
    return list(db.contratos.aggregate(pipeline, allowDiskUse=True))

def resumo_geral(db: Database) -> dict:
    pipeline = [
        {"$group": {
            "_id": None,
            "qtd_contratos": {"$sum": 1},
            "valor_total": {"$sum": "$valor_contratado"},
            "valor_medio": {"$avg": "$valor_contratado"},
            "valor_maximo": {"$max": "$valor_contratado"},
            "primeiro": {"$min": "$data_contratacao"},
            "ultimo": {"$max": "$data_contratacao"},
        }},
        {"$project": {"_id": 0}},
    ]
    resultado = _agregar(db, pipeline)
    if not resultado:
        raise RuntimeError("A coleção `contratos` está vazia. Rode antes: python -m scripts.importar_fne")
    return resultado[0]

def evolucao_mensal(db: Database) -> list[dict]:
    pipeline = [
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m", "date": "$data_contratacao"}},
            "qtd_contratos": {"$sum": 1},
            "valor_total": {"$sum": "$valor_contratado"},
        }},
        {"$sort": {"_id": 1}},
        {"$project": {"_id": 0, "mes": "$_id", "qtd_contratos": 1, "valor_total": 1}},
    ]
    return _agregar(db, pipeline)

def agrupar_por(db: Database, campo: str) -> list[dict]:
    if campo not in CAMPOS_PERMITIDOS:
        raise ValueError(f"Campo inválido: {campo}")
    pipeline = [
        {"$group": {
            "_id": f"${campo}",
            "qtd_contratos": {"$sum": 1},
            "valor_total": {"$sum": "$valor_contratado"},
            "valor_medio": {"$avg": "$valor_contratado"},
        }},
        {"$sort": {"valor_total": -1, "_id": 1}},
        {"$project": {"_id": 0, "grupo": "$_id", "qtd_contratos": 1, "valor_total": 1, "valor_medio": 1}},
    ]
    return _agregar(db, pipeline)

def top_municipios(db: Database, limite: int = 10) -> list[dict]:
    pipeline = [
        {"$group": {
            "_id": "$cod_municipio",
            "qtd_contratos": {"$sum": 1},
            "valor_total": {"$sum": "$valor_contratado"},
        }},
        {"$sort": {"valor_total": -1, "_id": 1}},
        {"$limit": limite},
        {"$lookup": {"from": "municipios", "localField": "_id", "foreignField": "_id", "as": "municipio"}},
        {"$unwind": {"path": "$municipio", "preserveNullAndEmptyArrays": True}},
        {"$project": {
            "_id": 0,
            "cod_municipio": "$_id",
            "municipio": "$municipio.nome",
            "uf": "$municipio.uf",
            "qtd_contratos": 1,
            "valor_total": 1,
        }},
    ]
    return _agregar(db, pipeline)

def top_mesorregioes(db: Database, limite: int = 10) -> list[dict]:
    pipeline = [
        {"$group": {
            "_id": "$cod_municipio",
            "qtd_contratos": {"$sum": 1},
            "valor_total": {"$sum": "$valor_contratado"},
        }},
        {"$lookup": {"from": "municipios", "localField": "_id", "foreignField": "_id", "as": "municipio"}},
        {"$unwind": {"path": "$municipio", "preserveNullAndEmptyArrays": True}},
        {"$group": {
            "_id": {"nome": "$municipio.mesorregiao.nome", "uf": "$municipio.uf"},
            "qtd_contratos": {"$sum": "$qtd_contratos"},
            "valor_total": {"$sum": "$valor_total"},
        }},
        {"$sort": {"valor_total": -1, "_id.nome": 1}},
        {"$limit": limite},
        {"$project": {
            "_id": 0, "mesorregiao": "$_id.nome", "uf": "$_id.uf",
            "qtd_contratos": 1, "valor_total": 1,
        }},
    ]
    return _agregar(db, pipeline)

def matriz_programa_setor(db: Database) -> list[dict]:
    pipeline = [
        {"$group": {
            "_id": {"programa": "$programa", "setor": "$setor"},
            "qtd_contratos": {"$sum": 1},
            "valor_total": {"$sum": "$valor_contratado"},
        }},
        {"$project": {
            "_id": 0, "programa": "$_id.programa", "setor": "$_id.setor",
            "qtd_contratos": 1, "valor_total": 1,
        }},
    ]
    return _agregar(db, pipeline)

def faixas_de_valor(db: Database) -> list[dict]:
    pipeline = [
        {"$bucket": {
            "groupBy": "$valor_contratado",
            "boundaries": LIMITES_FAIXAS,
            "default": "fora_da_faixa",
            "output": {"qtd_contratos": {"$sum": 1}, "valor_total": {"$sum": "$valor_contratado"}},
        }},
    ]
    encontrados = {doc["_id"]: doc for doc in _agregar(db, pipeline)}
    resultado = []
    for limite, rotulo in ROTULOS_FAIXAS.items():
        doc = encontrados.get(limite, {})
        resultado.append({
            "faixa": rotulo,
            "qtd_contratos": doc.get("qtd_contratos", 0),
            "valor_total": doc.get("valor_total", 0.0),
        })
    return resultado