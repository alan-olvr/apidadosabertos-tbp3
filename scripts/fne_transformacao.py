"""Transformação dos dados do FNE (CSV) e dos municípios (JSON do IBGE)
em documentos prontos para o MongoDB."""
import unicodedata
from datetime import datetime

COL_DATA = "DATA_CONTRATA\u00c7\u00c3O"

COLUNAS_FNE = [
    COL_DATA,
    "CONTRATO",
    "COD_MUNICIPIO_EMPREEDIMENTO",
    "UF",
    "URBANO_RURAL",
    "TIPO_PESSOA",
    "PORTE",
    "PROGRAMA",
    "SETOR",
    "VALOR_CONTRATADO",
]

def normalizar_coluna(nome: str) -> str:
    return unicodedata.normalize("NFC", nome).lstrip("\ufeff").strip()

def _texto(linha: dict, coluna: str) -> str:
    valor = (linha.get(coluna) or "").strip()
    if not valor:
        raise ValueError(f"Campo obrigatório vazio: {coluna}")
    return valor

def transformar_contrato(linha: dict) -> dict:
    try:
        data = datetime.fromisoformat(_texto(linha, COL_DATA))
        cod_municipio = int(_texto(linha, "COD_MUNICIPIO_EMPREEDIMENTO"))
        valor = float(_texto(linha, "VALOR_CONTRATADO"))
    except (TypeError, KeyError) as erro:
        raise ValueError(str(erro)) from erro

    uf = _texto(linha, "UF").upper()
    if len(uf) != 2:
        raise ValueError(f"UF inválida: {uf}")
    if valor < 0:
        raise ValueError("Valor contratado negativo")

    return {
        "data_contratacao": data,
        "codigo_contrato": _texto(linha, "CONTRATO"),
        "cod_municipio": cod_municipio,
        "uf": uf,
        "urbano_rural": _texto(linha, "URBANO_RURAL"),
        "tipo_pessoa": _texto(linha, "TIPO_PESSOA").upper(),
        "porte": _texto(linha, "PORTE"),
        "programa": _texto(linha, "PROGRAMA"),
        "setor": _texto(linha, "SETOR"),
        "valor_contratado": valor,
    }
# IBGE
def _uf_ibge(municipio: dict) -> dict:
    """UF do município no JSON do IBGE.

    Um município do arquivo não traz `microrregiao`; nesse caso usamos
    a hierarquia da região imediata.
    """
    micro = municipio.get("microrregiao")
    if micro:
        return micro["mesorregiao"]["UF"]
    return municipio["regiao-imediata"]["regiao-intermediaria"]["UF"]


def _sub(item: dict | None) -> dict | None:
    return {"id": item["id"], "nome": item["nome"]} if item else None


def transformar_municipio(municipio: dict) -> dict:
    """Documento da coleção `municipios` (estatísticas entram depois)."""
    uf = _uf_ibge(municipio)
    micro = municipio.get("microrregiao")
    imediata = municipio["regiao-imediata"]
    return {
        "_id": municipio["id"],
        "nome": municipio["nome"],
        "uf": uf["sigla"],
        "regiao": {"sigla": uf["regiao"]["sigla"], "nome": uf["regiao"]["nome"]},
        "mesorregiao": _sub(micro["mesorregiao"]) if micro else None,
        "microrregiao": _sub(micro),
        "regiao_imediata": _sub(imediata),
        "regiao_intermediaria": _sub(imediata["regiao-intermediaria"]),
        "qtd_contratos": 0,
        "valor_total": 0.0,
    }


def transformar_uf(municipio: dict) -> dict:
    """Documento base da coleção `ufs` (estatísticas entram depois)."""
    uf = _uf_ibge(municipio)
    return {
        "_id": uf["sigla"],
        "nome": uf["nome"],
        "regiao": {"sigla": uf["regiao"]["sigla"], "nome": uf["regiao"]["nome"]},
    }