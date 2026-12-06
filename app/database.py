import logging
from functools import lru_cache
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

from app.config import mongo_db_name, mongo_uri

logger = logging.getLogger("database")

@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    return MongoClient(mongo_uri(), serverSelectionTimeoutMS=4000)

def get_db() -> Database:
    return get_client()[mongo_db_name()]

INDICES = {
    "contratos": [
        ([("data_contratacao", ASCENDING)], {}),                          
        ([("cod_municipio", ASCENDING), ("data_contratacao", ASCENDING)], {}),  
        ([("uf", ASCENDING), ("programa", ASCENDING)], {}),               
        ([("programa", ASCENDING), ("setor", ASCENDING)], {}),           
        ([("valor_contratado", ASCENDING)], {}),                          
        ([("codigo_contrato", ASCENDING)], {}),                           
    ],
    "municipios": [
        ([("uf", ASCENDING), ("nome", ASCENDING)], {}),
        ([("nome", ASCENDING)], {}),                                      
    ],
    "programas": [([("nome", ASCENDING)], {"unique": True})],
    "setores": [([("nome", ASCENDING)], {"unique": True})],
}

def criar_indices(db: Database) -> list[str]:
    criados = []
    for colecao, indices in INDICES.items():
        for campos, opcoes in indices:
            nome = db[colecao].create_index(campos, **opcoes)
            criados.append(f"{colecao}.{nome}")
    logger.info("Índices garantidos: %d", len(criados))
    return criados