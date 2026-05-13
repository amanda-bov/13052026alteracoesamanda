"""
src/visualizacao.py

Geração de gráficos do Plano Mais Produção.
Todos os gráficos são focados no triênio 2023–2025
e evidenciam a evolução temporal.
"""

import io
import logging
from pathlib import Path
from typing import Dict, Optional

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd
import seaborn as sns

logger = logging.getLogger(__name__)

ANOS_TRIENIO = [2023, 2024, 2025]

PALETA_ANOS = {2023: "#90CAF9", 2024: "#1976D2", 2025: "#0D47A1"}

CORES_MISSAO = {
    "Agroindustrial": "#2E7D32",
    "Saúde": "#1565C0",
    "Infraestrutura": "#E65100",
    "Transformação Digital": "#6A1B9A",
    "Descarbonização e bioeconomia": "#00838F",
    "Defesa": "#424242",
}

CORES_FONTE = {
    "BNDES": "#0E5A91",
    "BB": "#F9A825",
    "BNB": "#C62828",
    "BASA": "#2E7D32",
    "CAIXA": "#0277BD",
    "Finep": "#6A1B9A",
}

NOTA_EXCLUSAO_BB = "* Excluídos os valores do Banco do Brasil: R$ 87,4 bilhões"

_IBGE_CODIGOS_UF = {
    "12": "AC", "27": "AL", "16": "AP", "13": "AM", "29": "BA",
    "23": "CE", "53": "DF", "32": "ES", "52": "GO", "21": "MA",
    "51": "MT", "50": "MS", "31": "MG", "15": "PA", "25": "PB",
    "41": "PR", "26": "PE", "22": "PI", "33": "RJ", "24": "RN",
    "43": "RS", "11": "RO", "14": "RR", "42": "SC", "35": "SP",
    "28": "SE", "17": "TO",
}

_GEOJSON_URL = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
    "?formato=application/vnd.geo%2Bjson&qualidade=minima&intrarregiao=UF"
)
_GEOJSON_CACHE = Path("data/shapes/br_estados.geojson")

_CMAP_PMP = LinearSegmentedColormap.from_list(
    "amarelo_verde_laranja", ["#FFEE58", "#66BB6A", "#FFB74D"]
)


def _aplicar_estilo():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "figure.dpi": 110,
    })


def _fmt_bi(x, pos=None):
    return f"R$ {x / 1_000_000_000:,.1f} bi".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_bi_str(x):
    return f"R$ {x / 1_000_000_000:,.1f} bi".replace(",", "X").replace(".", ",").replace("X", ".")


def _fmt_mi_str(x):
    return f"R$ {x / 1_000_000:,.0f} mi".replace(",", ".")


def _fmt_pct(x):
    if pd.isna(x):
        return "–"
    sinal = "+" if x > 0 else ""
    return f"{sinal}{x:,.1f}%".replace(",", "X").replace(".", ",").replace("X", ".")


def adicionar_nota_rodape(fig, nota):
    """Adiciona nota de rodapé italicizada à esquerda da figura."""
    if not nota:
        return
    fig.text(0.01, 0.005, nota, ha="left", va="bottom", fontsize=8, style="italic", color="#666666")


def _titulo_com_asterisco(titulo: str, marcar: bool) -> str:
    if marcar and not titulo.endswith("*"):
        return titulo + " *"
    return titulo


def grafico_evolucao_total(df_consolidado, salvar_em=None):
    """
    Gráfico de barras simples mostrando o total anual de desembolsos
    com variação % entre os anos.
    """
    _aplicar_estilo()
    fig, ax = plt.subplots(figsize=(10, 5.5))

    cores = [PALETA_ANOS[a] for a in df_consolidado["ano"]]
    barras = ax.bar(
        df_consolidado["ano"].astype(str),
        df_consolidado["valor_total_bi"],
        color=cores,
        alpha=0.9,
        width=0.55,
        edgecolor="white",
    )

    for b, val in zip(barras, df_consolidado["valor_total"]):
        ax.text(
            b.get_x() + b.get_width() / 2,
            b.get_height() * 1.01,
            _fmt_bi_str(val),
            ha="center", va="bottom", fontsize=11, fontweight="bold",
        )

    for i in range(1, len(df_consolidado)):
        var = df_consolidado["valor_total_var_pct"].iloc[i]
        if pd.notna(var):
            ax.annotate(
                _fmt_pct(var),
                xy=(i - 0.5, df_consolidado["valor_total_bi"].max() * 1.1),
                ha="center", fontsize=11,
                color="#2E7D32" if var > 0 else "#C62828",
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="gray", alpha=0.9),
            )

    ax.set_ylabel("R$ bilhões")
    ax.set_xlabel("")
    ax.set_title("Evolução do Investimento PMP no Triênio 2023–2025", loc="left", pad=20)
    ax.set_ylim(0, df_consolidado["valor_total_bi"].max() * 1.2)
    plt.tight_layout()
    if salvar_em:
        plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
    return fig


def grafico_evolucao_missao(df_missoes, salvar_em=None):
    """Barras agrupadas: missão × ano. Mostra evolução triênio."""
    _aplicar_estilo()
    fig, ax = plt.subplots(figsize=(12, 6))

    missoes = df_missoes["missao"].unique()
    x = np.arange(len(ANOS_TRIENIO))
    largura = 0.8 / max(len(missoes), 1)

    for i, m in enumerate(missoes):
        dados = (
            df_missoes[df_missoes["missao"] == m]
            .set_index("ano").reindex(ANOS_TRIENIO).reset_index()
        )
        cor = CORES_MISSAO.get(m, "#666666")
        ax.bar(x + i * largura, dados["valor_bi"], largura, label=m, color=cor)

    ax.set_xticks(x + largura * (len(missoes) - 1) / 2)
    ax.set_xticklabels([str(a) for a in ANOS_TRIENIO])
    ax.set_ylabel("R$ bilhões")
    ax.set_title("Evolução do Investimento PMP por Missão (2023–2025)", loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    plt.tight_layout()
    if salvar_em:
        plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
    return fig


def grafico_evolucao_fonte(df_fontes, salvar_em=None):
    """Barras empilhadas: composição por fonte ao longo do triênio."""
    _aplicar_estilo()
    fig, ax = plt.subplots(figsize=(10, 5.5))

    pivot = (
        df_fontes.pivot_table(index="ano", columns="fonte", values="valor_bi", aggfunc="sum")
        .reindex(ANOS_TRIENIO).fillna(0)
    )
    cores = [CORES_FONTE.get(col, "#999") for col in pivot.columns]
    pivot.plot(kind="bar", ax=ax, stacked=True, color=cores, edgecolor="white")

    # pivot já está em bilhões (valor_bi); formatar diretamente sem dividir por 1e9
    totais = pivot.sum(axis=1)
    y_max = totais.max()

    # labels por segmento, na cor de cada fonte, com fundo branco para legibilidade
    cumulative = np.zeros(len(pivot))
    for fonte in pivot.columns:
        cor_fonte = CORES_FONTE.get(fonte, "#999")
        for i, val in enumerate(pivot[fonte].values):
            if val >= 1.0:
                y_center = cumulative[i] + val / 2
                label = f"{val:,.1f} bi".replace(",", "X").replace(".", ",").replace("X", ".")
                ax.text(
                    i, y_center, label,
                    ha="center", va="center", fontsize=8, fontweight="bold",
                    color=cor_fonte,
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor="none", alpha=0.85),
                )
        cumulative += pivot[fonte].fillna(0).values

    # total no topo de cada barra
    for i, total in enumerate(totais):
        if total > 0:
            label = f"R$ {total:,.1f} bi".replace(",", "X").replace(".", ",").replace("X", ".")
            ax.text(i, total + y_max * 0.015, label,
                    ha="center", va="bottom", fontsize=10, fontweight="bold")

    ax.set_ylim(0, y_max * 1.18)
    ax.set_ylabel("R$ bilhões")
    ax.set_xlabel("")
    ax.set_title("Composição do Investimento PMP por Fonte de Recurso", loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    plt.xticks(rotation=0)
    plt.tight_layout()
    if salvar_em:
        plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
    return fig


def grafico_evolucao_regiao(df_regioes, salvar_em=None, marcar_titulo=False):
    """Linhas: evolução do investimento por região no triênio."""
    _aplicar_estilo()
    fig, ax = plt.subplots(figsize=(10, 5.5))

    cores_regiao = {
        "Sul": "#388E3C",
        "Nordeste": "#F57C00",
        "Norte": "#7B1FA2",
        "Sudeste": "#1976D2",
        "Centro-Oeste": "#C62828",
    }

    for regiao in df_regioes["regiao"].unique():
        cor   = cores_regiao.get(regiao, "#666")
        dados = df_regioes[df_regioes["regiao"] == regiao].sort_values("ano")
        ax.plot(dados["ano"], dados["valor_bi"], "o-", label=regiao, color=cor)

    ax.set_xticks(ANOS_TRIENIO)
    ax.set_xticklabels([str(a) for a in ANOS_TRIENIO])
    ax.set_ylabel("R$ bilhões")
    ax.set_xlabel("")
    ax.set_title(_titulo_com_asterisco("Evolução do PMP por Região (2023–2025)", marcar_titulo), loc="left")
    ax.legend(loc="upper left")
    plt.tight_layout()
    if salvar_em:
        plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
    return fig


def grafico_evolucao_uf(df_ufs, n_top=10, salvar_em=None, marcar_titulo=False):
    """Top UFs por investimento acumulado no triênio (barra única com total)."""
    _aplicar_estilo()

    totais = df_ufs.groupby("uf")["valor_total"].sum()
    top = totais.nlargest(n_top).index.tolist()
    totais_bi = totais[top] / 1e9

    fig, ax = plt.subplots(figsize=(13, 6))
    bars = ax.bar(top, totais_bi.values, color="#1976D2", edgecolor="white", alpha=0.9, width=0.65)

    for b, val in zip(bars, totais_bi.values):
        ax.text(
            b.get_x() + b.get_width() / 2,
            b.get_height() * 1.01,
            f"R$ {val:,.1f} bi".replace(",", "X").replace(".", ",").replace("X", "."),
            ha="center", va="bottom", fontsize=9, fontweight="bold",
        )

    ax.set_ylabel("R$ bilhões")
    ax.set_xlabel("")
    ax.set_title(
        _titulo_com_asterisco(f"Top {n_top} UFs – Investimento PMP Acumulado (2023–2025)", marcar_titulo),
        loc="left",
    )
    plt.tight_layout()
    if salvar_em:
        plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
    return fig


def heatmap_uf_missao(df_uf_missao, salvar_em=None, n_top_por_uf=15, marcar_titulo=False):
    """Heatmap UF × Missão com escala logarítmica."""
    _aplicar_estilo()

    df_acum = df_uf_missao.groupby(["uf", "missao"])["valor_total"].sum().reset_index()
    df_acum["rank_uf"] = df_acum.groupby("uf")["valor_total"].rank(method="dense")
    df_top = df_acum[df_acum["rank_uf"] <= n_top_por_uf].copy()
    df_top["log_valor"] = np.log10(df_top["valor_total"].clip(lower=1))

    pivot = df_top.pivot_table(index="uf", columns="missao", values="log_valor", aggfunc="first")

    fig, ax = plt.subplots(figsize=(14, 9))
    sns.heatmap(pivot, ax=ax, cmap="inferno_r", cbar_kws={"label": "log₁₀(valor R$)"})

    for i, uf in enumerate(pivot.index):
        for j, missao in enumerate(pivot.columns):
            val = df_acum[(df_acum["uf"] == uf) & (df_acum["missao"] == missao)]["valor_total"]
            if pd.notna(pivot.iloc[i, j]) and len(val) > 0:
                rank = df_acum[df_acum["uf"] == uf]["rank_uf"].max()
                ax.text(j + 0.5, i + 0.5, f"#{int(rank)}",
                        ha="center", va="center", fontsize=8, color="white", fontweight="bold")

    ax.set_title(
        _titulo_com_asterisco(
            f"Top Missões por UF — Concentração do PMP (acumulado 2023–2025)", marcar_titulo
        ),
        loc="left",
    )
    ax.set_xlabel("")
    ax.set_ylabel("")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    if salvar_em:
        plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
    return fig


def grafico_share_missao(df_missoes, salvar_em=None):
    """
    Como cada missão muda sua participação relativa no total
    do PMP ao longo dos três anos.
    """
    _aplicar_estilo()
    fig, ax = plt.subplots(figsize=(10, 5.5))

    for m in df_missoes["missao"].unique():
        cor   = CORES_MISSAO.get(m, "#666")
        dados = df_missoes[df_missoes["missao"] == m].sort_values("ano")
        ax.plot(dados["ano"], dados["share_pct"], "o-", label=m, color=cor)

    ax.set_xticks(ANOS_TRIENIO)
    ax.set_xticklabels([str(a) for a in ANOS_TRIENIO])
    ax.set_ylabel("Participação no total PMP (%)")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_title("Participação de Cada Missão no Total Anual do PMP", loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    y_max = df_missoes["share_pct"].max()
    ax.set_ylim(0, y_max * 1.15)
    plt.tight_layout()
    if salvar_em:
        plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
    return fig


def grafico_variacao_missao(df_missoes, ano_referencia=2025, salvar_em=None):
    """Variação % por missão em relação ao ano anterior."""
    _aplicar_estilo()

    df = df_missoes[df_missoes["ano"] == ano_referencia].sort_values("valor_total_var_pct")

    fig, ax = plt.subplots(figsize=(10, 5.5))
    v = df["valor_total_var_pct"].fillna(0)
    cores = ["#2E7D32" if x >= 0 else "#C62828" for x in v]
    ax.barh(df["missao"], v, color=cores)

    val_max_abs = v.abs().max() or 1
    offset_label = val_max_abs * 0.02

    for i, (_, row) in enumerate(df.iterrows()):
        if pd.isna(row["valor_total_var_pct"]):
            continue
        label = _fmt_pct(row["valor_total_var_pct"])
        if row["valor_total_var_pct"] < 0:
            label = "▼ " + label + "  (queda)"
        ax.text(
            row["valor_total_var_pct"] + offset_label, i, label,
            va="center", ha="left", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFEBEE", edgecolor="black"),
        )

    ax.axvline(0, color="black", linewidth=0.8)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_xlabel("Variação % do investimento")
    ano_anterior = ano_referencia - 1
    ax.set_title(f"Variação do PMP por Missão: {ano_anterior} vs. {ano_referencia}", loc="left")
    ax.set_xlim(v.min() * 1.4, v.max() * 1.4)
    plt.tight_layout()
    if salvar_em:
        plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
    return fig


def _obter_geodataframe():
    """Baixa (ou lê do cache) o GeoJSON de estados brasileiros via IBGE."""
    try:
        import geopandas as gpd
    except ImportError:
        logger.warning("geopandas não instalado — fallback para barras")
        return None

    if _GEOJSON_CACHE.exists():
        try:
            return gpd.read_file(_GEOJSON_CACHE)
        except Exception as exc:
            logger.warning("Cache GeoJSON inválido, baixando novamente: %s", exc)

    try:
        import requests
        resp = requests.get(_GEOJSON_URL, timeout=15)
        resp.raise_for_status()
        _GEOJSON_CACHE.parent.mkdir(parents=True, exist_ok=True)
        _GEOJSON_CACHE.write_text(resp.text, encoding="utf-8")
        return gpd.read_file(io.StringIO(resp.text))
    except Exception as exc:
        logger.warning("Falha ao baixar GeoJSON IBGE: %s", exc)
        return None


def mapa_investimento_uf(df_ufs, ano=None, salvar_em=None, marcar_titulo=False):
    """
    Mapa coroplético do investimento PMP por UF.
    Fallback para barras horizontais se o GeoJSON não estiver disponível.
    """
    _aplicar_estilo()

    if ano is not None:
        df = df_ufs[df_ufs["ano"] == ano][["uf", "valor_bi"]].copy()
    else:
        df = df_ufs.groupby("uf")["valor_bi"].sum().reset_index()

    titulo_sufixo = f" — {ano}" if ano else " — Acumulado 2023–2025"
    titulo = _titulo_com_asterisco(f"Investimento PMP por UF{titulo_sufixo}", marcar_titulo)

    gdf = _obter_geodataframe()

    if gdf is None:
        fig, ax = plt.subplots(figsize=(10, 8))
        df_sorted = df.sort_values("valor_bi", ascending=True)
        vmin, vmax = df_sorted["valor_bi"].min(), df_sorted["valor_bi"].max()
        norm = plt.Normalize(vmin=vmin, vmax=vmax)
        cores = [_CMAP_PMP(norm(v)) for v in df_sorted["valor_bi"]]
        ax.barh(df_sorted["uf"], df_sorted["valor_bi"], color=cores)
        ax.set_xlabel("R$ bilhões")
        ax.set_title(titulo, loc="left")
        plt.tight_layout()
        if salvar_em:
            plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
        return fig

    gdf["uf"] = gdf["codarea"].map(_IBGE_CODIGOS_UF)
    merged = gdf.merge(df, on="uf", how="left")

    fig, ax = plt.subplots(figsize=(12, 9))
    merged.plot(
        column="valor_bi",
        ax=ax,
        legend=True,
        cmap=_CMAP_PMP,
        missing_kwds={"color": "#f0f0f0", "label": "Sem dados"},
        legend_kwds={"label": "R$ bilhões", "orientation": "vertical"},
        edgecolor="white",
        linewidth=0.5,
    )

    for _, row in merged.iterrows():
        if row.geometry is not None and pd.notna(row.get("uf")):
            centroid = row.geometry.centroid
            ax.text(centroid.x, centroid.y, row["uf"],
                    ha="center", va="center", fontsize=6,
                    color="#333333", fontweight="bold")

    ax.set_axis_off()
    ax.set_title(titulo, loc="left", pad=15)
    plt.tight_layout()
    if salvar_em:
        plt.savefig(salvar_em, dpi=150, bbox_inches="tight")
    return fig


def exibir_kpis(kpis_triplo):
    """Imprime os KPIs do triênio formatados."""
    total_bi   = kpis_triplo.iloc[0]["valor_total_bi"]
    n_projetos = int(kpis_triplo.iloc[0]["total_projetos"])
    n_empresas = int(kpis_triplo.iloc[0]["total_empresas"])
    print(f"Total acumulado triênio:   R$ {total_bi:>6.1f} bi")
    print(f"Total de projetos:         {n_projetos:>12,d}".replace(",", "."))
    print(f"Empresas beneficiadas:     {n_empresas:>12,d}".replace(",", "."))


def tabela_resumo_html(tabela_resumo):
    """Exibe a tabela-resumo de missões formatada em HTML."""
    from IPython.display import HTML, display

    def _fmt(x):
        return f"R$ {x:,.2f} bi".replace(",", "X").replace(".", ",").replace("X", ".")

    tab_fmt = tabela_resumo.copy()
    for col in tab_fmt.columns:
        if col != "missao":
            tab_fmt[col] = tab_fmt[col].apply(_fmt)

    display(HTML(f"""
<div>
  <h4>Investimento por Missão — Triênio 2023–2025</h4>
  {tab_fmt.to_html(index=False, border=0, classes="table table-striped")}
</div>
"""))


def gerar_todos_graficos(dados, dir_saida=None, nota_rodape=None):
    """Gera e salva todos os gráficos do PMP."""
    if dir_saida:
        Path(dir_saida).mkdir(parents=True, exist_ok=True)

    def _path(nome):
        return str(Path(dir_saida) / nome) if dir_saida else None

    graficos = {
        "evolucao_total": grafico_evolucao_total(dados["consolidado"], salvar_em=_path("01_evolucao_total.png")),
        "evolucao_missao": grafico_evolucao_missao(dados["missoes"], salvar_em=_path("02_evolucao_missao.png")),
        "evolucao_fonte": grafico_evolucao_fonte(dados["fontes"], salvar_em=_path("03_evolucao_fonte.png")),
        "evolucao_regiao": grafico_evolucao_regiao(dados["regioes"], salvar_em=_path("04_evolucao_regiao.png"), marcar_titulo=True),
        "evolucao_uf": grafico_evolucao_uf(dados["ufs"], salvar_em=_path("05_evolucao_uf.png"), marcar_titulo=True),
        "heatmap_uf_missao": heatmap_uf_missao(dados["uf_missao"], salvar_em=_path("06_heatmap_uf_missao.png"), marcar_titulo=True),
        "share_missao": grafico_share_missao(dados["missoes"], salvar_em=_path("07_share_missao.png")),
        "variacao_missao": grafico_variacao_missao(dados["missoes"], salvar_em=_path("08_variacao_missao.png")),
    }

    logger.info("Gráficos gerados: %d", len(graficos))
    return graficos
