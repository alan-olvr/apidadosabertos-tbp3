from typing import Any
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.collection import Collection


def validar_object_id(id_str: str) -> ObjectId:
    if not ObjectId.is_valid(id_str):
        raise InvalidId(f"'{id_str}' não é um ObjectId válido.")
    return ObjectId(id_str)


def to_api(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    saida = dict(doc)
    raw_id = saida.pop("_id", None)
    if raw_id is not None:
        saida["id"] = str(raw_id) if isinstance(raw_id, ObjectId) else raw_id
    return saida


def paginar_consulta(
    colecao: Collection,
    filtro: dict[str, Any],
    skip: int = 0,
    limit: int = 20,
    ordenacao: list[tuple[str, int]] | None = None,
) -> dict[str, Any]:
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


def garantir_existe(colecao: Collection, filtro: dict[str, Any], mensagem: str) -> dict[str, Any]:
    doc = colecao.find_one(filtro)
    if not doc:
        raise HTTPException(status_code=404, detail=mensagem)
    return doc