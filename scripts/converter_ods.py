"""Converte o FNE_2022.ods em CSV (UTF-8) lendo o XML em streaming.

O XML interno do ODS tem ~915 MB; abrir com pandas estoura a memória.
Uso (na raiz do projeto):
    python -m scripts.converter_ods
"""
import argparse
import csv
import logging
import zipfile
from pathlib import Path
from lxml import etree

from scripts.fne_transformacao import COLUNAS_FNE, normalizar_coluna

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("converter_ods")

PASTA_DADOS = Path(__file__).resolve().parents[1] / "dados"
TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"

def valor_celula(celula) -> str:
    tipo = celula.get(OFFICE + "value-type")
    if tipo is None:
        return ""
    if tipo in ("float", "percentage", "currency"):
        return celula.get(OFFICE + "value")
    if tipo == "date":
        return celula.get(OFFICE + "date-value")
    if tipo == "boolean":
        return celula.get(OFFICE + "boolean-value")
    return "".join(celula.itertext()).strip()

def converter(ods: Path, saida: Path) -> int:
    """Converte a primeira aba do ODS. Retorna o número de linhas de dados."""
    if not ods.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {ods}")

    linhas = 0
    abas = 0
    with zipfile.ZipFile(ods) as z, z.open("content.xml") as xml, \
            saida.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        for evento, el in etree.iterparse(xml, events=("start", "end"), huge_tree=True):
            if evento == "start" and el.tag == TABLE + "table":
                abas += 1
                if abas > 1:
                    logger.warning("O arquivo tem mais de uma aba: só a primeira foi convertida.")
                    break
            elif evento == "end" and el.tag == TABLE + "table-row":
                linha = []
                for celula in el:
                    if celula.tag not in (TABLE + "table-cell", TABLE + "covered-table-cell"):
                        continue
                    repeticao = int(celula.get(TABLE + "number-columns-repeated", "1"))
                    valor = valor_celula(celula)
                    if valor == "" and repeticao > 200:
                        repeticao = 1 
                    linha.extend([valor] * repeticao)
                while linha and linha[-1] == "":
                    linha.pop()
                if linha:
                    for _ in range(int(el.get(TABLE + "number-rows-repeated", "1"))):
                        escritor.writerow(linha)
                        linhas += 1
                el.clear()
                while el.getprevious() is not None:
                    del el.getparent()[0]
    return linhas - 1

def validar_cabecalho(csv_path: Path) -> None:
    with csv_path.open(encoding="utf-8", newline="") as f:
        cabecalho = [normalizar_coluna(c) for c in next(csv.reader(f))]
    if cabecalho != COLUNAS_FNE:
        raise ValueError(f"Cabeçalho inesperado: {cabecalho}")

def main() -> None:
    p = argparse.ArgumentParser(description="Converter FNE_2022.ods em CSV")
    p.add_argument("--ods", type=Path, default=PASTA_DADOS / "FNE_2022.ods")
    p.add_argument("--saida", type=Path, default=PASTA_DADOS / "fne_2022.csv")
    args = p.parse_args()

    logger.info("Convertendo %s (leva cerca de 1 minuto)...", args.ods.name)
    total = converter(args.ods, args.saida)
    validar_cabecalho(args.saida)
    logger.info("Concluído: %d linhas de dados em %s", total, args.saida)

if __name__ == "__main__":
    main()