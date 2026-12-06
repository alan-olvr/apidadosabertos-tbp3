"""Importa o FNE 2022 (CSV) e os municípios do IBGE (JSON) para o MongoDB.

Uso (na raiz do projeto, depois de rodar scripts.converter_ods):
    python -m scripts.importar_fne
    python -m scripts.importar_fne --limite 50000   # teste rápido

A coleção `contratos` não tem chave natural (o código do contrato se repete),
por isso a importação RECRIA a coleção a cada execução (evita duplicar linhas).
"""
import argparse
import csv
import json
import logging
from pathlib import Path
from pymongo import ReplaceOne
from pymongo.database import Database

from app.database import criar_indices, get_db
from app.estatisticas import recalcular_estatisticas
from scripts.fne_transformacao import (
    COLUNAS_FNE,
    normalizar_coluna,
    transformar_contrato,
    transformar_municipio,
    transformar_uf,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("importar_fne")

PASTA_DADOS = Path(__file__).resolve().parents[1] / "dados"

def importar_contratos(db: Database, csv_path: Path, lote: int = 5000, limite: int = 0) -> dict:
    if not csv_path.is_file():
        raise FileNotFoundError(f"{csv_path} não encontrado. Rode antes: python -m scripts.converter_ods")
    if lote < 1 or limite < 0:
        raise ValueError("lote deve ser >= 1 e limite >= 0")

    db.contratos.drop()
    buffer, total, ignorados = [], 0, 0
    with csv_path.open(encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        leitor.fieldnames = [normalizar_coluna(c) for c in (leitor.fieldnames or [])]
        faltando = set(COLUNAS_FNE) - set(leitor.fieldnames or [])
        if faltando:
            raise ValueError(f"Colunas ausentes no CSV: {', '.join(sorted(faltando))}")

        for linha in leitor:
            try:
                buffer.append(transformar_contrato(linha))
            except ValueError as erro:
                ignorados += 1
                logger.warning("Linha ignorada: %s", erro)
                continue
            total += 1
            if len(buffer) >= lote:
                db.contratos.insert_many(buffer, ordered=False)
                buffer.clear()
                logger.info("contratos: %d inseridos...", total)
            if limite and total >= limite:
                break
    if buffer:
        db.contratos.insert_many(buffer, ordered=False)

    logger.info("contratos: %d inseridos, %d linhas ignoradas", total, ignorados)
    return {"inseridos": total, "ignorados": ignorados}

def importar_territorio(db: Database, json_path: Path) -> dict:
    if not json_path.is_file():
        raise FileNotFoundError(f"{json_path} não encontrado (JSON de municípios do IBGE).")

    codigos = set(db.contratos.distinct("cod_municipio"))
    ibge = {m["id"]: m for m in json.loads(json_path.read_text(encoding="utf-8"))}

    ausentes = codigos - ibge.keys()
    if ausentes:
        logger.warning("%d códigos de município não encontrados no IBGE: %s", len(ausentes), sorted(ausentes)[:10])

    municipios, ufs = [], {}
    for codigo in sorted(codigos & ibge.keys()):
        bruto = ibge[codigo]
        doc = transformar_municipio(bruto)
        municipios.append(ReplaceOne({"_id": codigo}, doc, upsert=True))
        ufs.setdefault(doc["uf"], transformar_uf(bruto))

    if municipios:
        db.municipios.bulk_write(municipios, ordered=False)
    if ufs:
        db.ufs.bulk_write([ReplaceOne({"_id": k}, v, upsert=True) for k, v in ufs.items()], ordered=False)

    logger.info("municipios: %d | ufs: %d", len(municipios), len(ufs))
    return {"municipios": len(municipios), "ufs": len(ufs)}

def main() -> None:
    p = argparse.ArgumentParser(description="Importar FNE 2022 + municípios do IBGE para o MongoDB")
    p.add_argument("--csv", type=Path, default=PASTA_DADOS / "fne_2022.csv")
    p.add_argument("--municipios", type=Path, default=PASTA_DADOS / "municipios.json")
    p.add_argument("--lote", type=int, default=5000)
    p.add_argument("--limite", type=int, default=0, help="0 importa tudo")
    args = p.parse_args()

    db = get_db()
    db.client.admin.command("ping")  
    logger.info("Conectado ao banco '%s'", db.name)

    print(importar_contratos(db, args.csv, lote=args.lote, limite=args.limite))
    print(importar_territorio(db, args.municipios))
    print(recalcular_estatisticas(db))
    criar_indices(db)
    print("Importação finalizada.")

if __name__ == "__main__":
    main()