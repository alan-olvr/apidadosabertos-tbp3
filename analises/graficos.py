"""Gráficos (matplotlib) a partir dos resultados de analises.consultas."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm
from matplotlib.ticker import FuncFormatter

COR = "#1F5F8B"
COR_DESTAQUE = "#E07B39"
DPI = 150

# Formatação pt-BR
def _br(numero: float, casas: int = 0) -> str:
    texto = f"{numero:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")

def fmt_int(n: float) -> str:
    return _br(n, 0)

def fmt_reais(valor: float) -> str:
    for limite, sufixo in ((1e9, "bi"), (1e6, "mi")):
        if abs(valor) >= limite:
            numero = _br(valor / limite, 2).rstrip("0").rstrip(",")  # 175,00 -> 175 ; 1,50 -> 1,5
            return f"R$ {numero} {sufixo}"
    return f"R$ {_br(valor, 0)}"

def _eixo_reais(eixo) -> None:
    eixo.set_major_formatter(FuncFormatter(lambda v, _: fmt_reais(v)))

def _salvar(fig, caminho: Path) -> Path:
    fig.tight_layout()
    fig.savefig(caminho, dpi=DPI)
    plt.close(fig)
    return caminho

def _barras_horizontais(rotulos, valores, textos, titulo, caminho: Path, xlabel: str, figsize=(10, 6)) -> Path:
    fig, ax = plt.subplots(figsize=figsize)
    posicoes = np.arange(len(rotulos))
    ax.barh(posicoes, valores, color=COR)
    ax.set_yticks(posicoes, rotulos)
    ax.invert_yaxis()  # maior valor no topo
    ax.set_title(titulo, fontsize=13, fontweight="bold", loc="left")
    ax.set_xlabel(xlabel)
    _eixo_reais(ax.xaxis)
    limite = max(valores) if len(valores) else 1
    ax.set_xlim(0, limite * 1.32)
    for pos, valor, texto in zip(posicoes, valores, textos):
        ax.text(valor + limite * 0.01, pos, texto, va="center", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    return _salvar(fig, caminho)

# Gráficos
def grafico_evolucao_mensal(dados: list[dict], pasta: Path) -> Path:
    meses = [d["mes"] for d in dados]
    valores = [d["valor_total"] for d in dados]
    qtds = [d["qtd_contratos"] for d in dados]

    fig, ax = plt.subplots(figsize=(11, 5.5))
    posicoes = np.arange(len(meses))
    ax.bar(posicoes, valores, color=COR, label="Valor contratado")
    ax.set_xticks(posicoes, meses, rotation=45, ha="right")
    ax.set_ylabel("Valor contratado")
    _eixo_reais(ax.yaxis)
    ax.set_title("Evolução mensal dos contratos do FNE", fontsize=13, fontweight="bold", loc="left")

    ax2 = ax.twinx()
    ax2.plot(posicoes, qtds, color=COR_DESTAQUE, marker="o", linewidth=2, label="Quantidade de contratos")
    ax2.set_ylabel("Quantidade de contratos")
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_int(v)))
    ax2.set_ylim(bottom=0)

    ax.spines[["top"]].set_visible(False)
    ax2.spines[["top"]].set_visible(False)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False)
    return _salvar(fig, pasta / "01_evolucao_mensal.png")

def grafico_valor_por_uf(dados: list[dict], pasta: Path) -> Path:
    return _barras_horizontais(
        [d["grupo"] for d in dados],
        [d["valor_total"] for d in dados],
        [f"{fmt_reais(d['valor_total'])}  |  {fmt_int(d['qtd_contratos'])} contratos" for d in dados],
        "Valor contratado por UF",
        pasta / "02_valor_por_uf.png",
        "Valor contratado",
        figsize=(10, 5.5),
    )

def grafico_valor_por_programa(dados: list[dict], pasta: Path) -> Path:
    return _barras_horizontais(
        [d["grupo"] for d in dados],
        [d["valor_total"] for d in dados],
        [f"{fmt_reais(d['valor_total'])}  |  {fmt_int(d['qtd_contratos'])} contratos" for d in dados],
        "Valor contratado por programa do FNE",
        pasta / "03_valor_por_programa.png",
        "Valor contratado",
        figsize=(11, 7),
    )

def grafico_top_municipios(dados: list[dict], pasta: Path) -> Path:
    return _barras_horizontais(
        [f"{d.get('municipio') or d['cod_municipio']} ({d.get('uf') or '?'})" for d in dados],
        [d["valor_total"] for d in dados],
        [f"{fmt_reais(d['valor_total'])}  |  {fmt_int(d['qtd_contratos'])} contratos" for d in dados],
        f"Os {len(dados)} municípios com maior valor contratado",
        pasta / "04_top_municipios.png",
        "Valor contratado",
        figsize=(10, 5.5),
    )

def grafico_heatmap_programa_setor(dados: list[dict], pasta: Path) -> Path:
    totais_programa: dict[str, float] = {}
    totais_setor: dict[str, float] = {}
    for d in dados:
        totais_programa[d["programa"]] = totais_programa.get(d["programa"], 0) + d["valor_total"]
        totais_setor[d["setor"]] = totais_setor.get(d["setor"], 0) + d["valor_total"]
    programas = sorted(totais_programa, key=totais_programa.get, reverse=True)
    setores = sorted(totais_setor, key=totais_setor.get, reverse=True)

    matriz = np.zeros((len(programas), len(setores)))
    for d in dados:
        matriz[programas.index(d["programa"]), setores.index(d["setor"])] = d["qtd_contratos"]

    fig, ax = plt.subplots(figsize=(11, 7.5))
    exibida = np.ma.masked_where(matriz == 0, matriz)  # células sem contratos ficam em branco
    imagem = ax.imshow(exibida, cmap="Blues", aspect="auto", norm=LogNorm(vmin=max(1, matriz[matriz > 0].min()), vmax=matriz.max()))
    ax.set_xticks(range(len(setores)), setores, rotation=35, ha="right")
    ax.set_yticks(range(len(programas)), programas)
    ax.set_title("Contratos por programa x setor (escala logarítmica)", fontsize=13, fontweight="bold", loc="left")
    limiar = np.sqrt(matriz[matriz > 0].min() * matriz.max())
    for i in range(len(programas)):
        for j in range(len(setores)):
            if matriz[i, j] > 0:
                ax.text(j, i, fmt_int(matriz[i, j]), ha="center", va="center", fontsize=8,
                        color="white" if matriz[i, j] > limiar else "black")
    fig.colorbar(imagem, ax=ax, label="Quantidade de contratos", shrink=0.8)
    return _salvar(fig, pasta / "05_heatmap_programa_setor.png")

def grafico_faixas_valor(dados: list[dict], pasta: Path) -> Path:
    total_valor = sum(d["valor_total"] for d in dados) or 1
    rotulos = [d["faixa"] for d in dados]
    qtds = [d["qtd_contratos"] for d in dados]

    fig, ax = plt.subplots(figsize=(11, 5.5))
    posicoes = np.arange(len(rotulos))
    ax.bar(posicoes, qtds, color=COR)
    ax.set_yscale("log")
    ax.set_xticks(posicoes, rotulos, rotation=30, ha="right")
    ax.set_ylabel("Quantidade de contratos (escala logarítmica)")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_int(v)))
    ax.set_title("Distribuição dos contratos por faixa de valor", fontsize=13, fontweight="bold", loc="left")
    for pos, d in zip(posicoes, dados):
        if d["qtd_contratos"] > 0:
            ax.text(pos, d["qtd_contratos"] * 1.15,
                    f"{fmt_int(d['qtd_contratos'])}\n{_br(100 * d['valor_total'] / total_valor, 1)}% do valor",
                    ha="center", va="bottom", fontsize=8)
    ax.set_ylim(bottom=0.5, top=max(qtds) * 12 if max(qtds) else 10)
    ax.spines[["top", "right"]].set_visible(False)
    return _salvar(fig, pasta / "06_faixas_de_valor.png")