"""Seção 07 — PMP — Plano Mais Produção."""

from .visualizacao import (
    gerar_todos_graficos,
    grafico_evolucao_total,
    grafico_evolucao_missao,
    grafico_evolucao_fonte,
    grafico_evolucao_regiao,
    grafico_evolucao_uf,
    heatmap_uf_missao,
    mapa_investimento_uf,
    grafico_share_missao,
    grafico_variacao_missao,
    adicionar_nota_rodape,
    exibir_kpis,
    tabela_resumo_html,
    NOTA_EXCLUSAO_BB,
)

try:
    from .pmp_financiamento import PMPFinanciamento, executar
    from .api_pmp import (
        APIPlanoMaisProducao,
        carregar_dados_brutos,
        carregar_xlsx_consolidado,
        UF_EXCLUIR,
    )
    from .processamento import processar_xlsx_consolidado
except ImportError:
    pass

__all__ = (
    "PMPFinanciamento",
    "executar",
    "APIPlanoMaisProducao",
    "carregar_dados_brutos",
    "carregar_xlsx_consolidado",
    "UF_EXCLUIR",
    "processar_xlsx_consolidado",
    "gerar_todos_graficos",
    "grafico_evolucao_total",
    "grafico_evolucao_missao",
    "grafico_evolucao_fonte",
    "grafico_evolucao_regiao",
    "grafico_evolucao_uf",
    "heatmap_uf_missao",
    "mapa_investimento_uf",
    "grafico_share_missao",
    "grafico_variacao_missao",
    "adicionar_nota_rodape",
    "exibir_kpis",
    "tabela_resumo_html",
    "NOTA_EXCLUSAO_BB",
)
