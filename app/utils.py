from typing import any
from fastapi import Request
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongocollection import Collection

def validar_object_id(id: str)-> ObjectID:
    if not ObjectId.is_valid(id):
        raise HTTPException(status_code=400, detail="ID inválido")
    return ObjectId(id_str)

def to_api(doc:dict[str, any] | None) -> dict[str, any] | None: 
    if doc is None:
        return None

    saida = dict(doc)
    raw_id = saida.pop("_id", None)
    if raw_id is not None:
        saida["_id"] = str(raw_id) if isinstance(raw_id, ObjectId) else raw_id
    return saida

def paginar_consulta(
    colecao: Collection,
    filtro: dict[str, any],
    skip:int = 0,
    limit:int = 20,
    ordenacao: list[tuple[str, int]] | None = None
) -> dict[str, any]:
    total = colecao.count_documents(filtro)
    cursor = colecao.find(filtro)
    if ordenacao:
        cursor = cursor.sort(ordenacao)
    itens = [to_api(doc) for doc in cursor.skip(skip).limit(limit)]
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "itens": itens,
    }

def garantir_existe(colecao: Collection, filtro: dict[str, any], mensagem: str) -> dict[str, any]:
    doc = colecao.find_one(filtro)
    if not doc:
        raise HTTPException(status_code=404, detail=mensagem)
    return doc