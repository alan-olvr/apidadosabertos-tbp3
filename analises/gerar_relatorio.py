"""Gera os gráficos (PNG) e o relatório (Markdown) a partir do MongoDB.

Uso (na raiz do projeto, com o MongoDB rodando e os dados importados):
    python -m analises.gerar_relatorio
"""
import argparse
import logging
from datetime import datetime
from pathlib import Path

from app.database import get_db
from analises import consultas, graficos
from analises.graficos import fmt_int, fmt_reais, _br

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("analises")

PASTA_SAIDA = Path(__file__).resolve().parent / "graficos"

def _pct(parte: float, total: float) -> str:
    return f"{_br(100 * parte / total, 1)}%" if total else "0,0%"

def _tabela(cabecalho: list[str], linhas: list[list[str]]) -> str:
    saida = ["| " + " | ".join(cabecalho) + " |", "|" + "|".join("---" for _ in cabecalho) + "|"]
    saida += ["| " + " | ".join(linha) + " |" for linha in linhas]
    return "\n".join(saida)

def montar_relatorio(db, saida: Path) -> str:
    resumo = consultas.resumo_geral(db)
    total_q, total_v = resumo["qtd_contratos"], resumo["valor_total"]
    por_uf = consultas.agrupar_por(db, "uf")
    por_programa = consultas.agrupar_por(db, "programa")
    por_setor = consultas.agrupar_por(db, "setor")
    por_pessoa = consultas.agrupar_por(db, "tipo_pessoa")
    por_zona = consultas.agrupar_por(db, "urbano_rural")
    mensal = consultas.evolucao_mensal(db)
    municipios = consultas.top_municipios(db, 10)
    meso = consultas.top_mesorregioes(db, 5)
    faixas = consultas.faixas_de_valor(db)

    graficos.grafico_evolucao_mensal(mensal, saida)
    graficos.grafico_valor_por_uf(por_uf, saida)
    graficos.grafico_valor_por_programa(por_programa, saida)
    graficos.grafico_top_municipios(municipios, saida)
    graficos.grafico_heatmap_programa_setor(consultas.matriz_programa_setor(db), saida)
    graficos.grafico_faixas_valor(faixas, saida)

    mes_valor = max(mensal, key=lambda d: d["valor_total"])
    mes_qtd = max(mensal, key=lambda d: d["qtd_contratos"])
    linhas_grupo = lambda dados, n=None: [  # noqa: E731
        [str(d["grupo"]), fmt_int(d["qtd_contratos"]), _pct(d["qtd_contratos"], total_q),
         fmt_reais(d["valor_total"]), _pct(d["valor_total"], total_v), fmt_reais(d["valor_medio"])]
        for d in dados[:n]
    ]
    cab_grupo = ["Grupo", "Contratos", "% contratos", "Valor total", "% valor", "Valor médio"]

    partes = [
        f"_Gerado em {datetime.now():%d/%m/%Y %H:%M} a partir das agregações do MongoDB._",
        "\n".join([
            f"- **Contratos:** {fmt_int(total_q)}",
            f"- **Valor contratado:** {fmt_reais(total_v)}",
            f"- **Valor médio por contrato:** {fmt_reais(resumo['valor_medio'])}",
            f"- **Maior contrato:** {fmt_reais(resumo['valor_maximo'])}",
            f"- **Período:** {resumo['primeiro']:%d/%m/%Y} a {resumo['ultimo']:%d/%m/%Y}",
            f"- **Mês com maior valor contratado:** {mes_valor['mes']} ({fmt_reais(mes_valor['valor_total'])})",
            f"- **Mês com mais contratos:** {mes_qtd['mes']} ({fmt_int(mes_qtd['qtd_contratos'])})",
        ]),
        _tabela(cab_grupo, linhas_grupo(por_uf)),
        _tabela(cab_grupo, linhas_grupo(por_programa)),
        _tabela(cab_grupo, linhas_grupo(por_setor)),
        _tabela(cab_grupo, linhas_grupo(por_pessoa)),
        _tabela(cab_grupo, linhas_grupo(por_zona)),
        _tabela(["Município", "UF", "Contratos", "Valor total"],
                [[str(d.get("municipio") or d["cod_municipio"]), str(d.get("uf") or "?"),
                  fmt_int(d["qtd_contratos"]), fmt_reais(d["valor_total"])] for d in municipios]),
        _tabela(["Mesorregião", "UF", "Contratos", "Valor total"],
                [[str(d.get("mesorregiao")), str(d.get("uf")), fmt_int(d["qtd_contratos"]),
                  fmt_reais(d["valor_total"])] for d in meso]),
        _tabela(["Faixa", "Contratos", "% contratos", "Valor total", "% valor"],
                [[d["faixa"], fmt_int(d["qtd_contratos"]), _pct(d["qtd_contratos"], total_q),
                  fmt_reais(d["valor_total"]), _pct(d["valor_total"], total_v)] for d in faixas]),
        *[f"- `{p.name}`" for p in sorted(saida.glob("*.png"))],
    ]
    return "\n\n".join(partes) + "\n"

def main() -> None:
    p = argparse.ArgumentParser(description="Gerar gráficos e relatório de análises do FNE 2022")
    p.add_argument("--saida", type=Path, default=PASTA_SAIDA)
    args = p.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)

    db = get_db()
    db.client.admin.command("ping")
    logger.info("Gerando análises a partir do banco '%s'...", db.name)

    texto = montar_relatorio(db, args.saida)
    (args.saida / "relatorio.md").write_text(texto, encoding="utf-8")
    logger.info("Pronto: %d gráficos e relatorio.md em %s", len(list(args.saida.glob("*.png"))), args.saida)

if __name__ == "__main__":
    main()