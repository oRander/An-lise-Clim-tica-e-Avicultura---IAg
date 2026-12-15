"""Aplicação web Streamlit para análise de clima e efetivo avícola (Lago de Itaipu)."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import streamlit as st

from src.calculos import (
    calcular_comparacao_municipios,
    calcular_kpis_climaticos,
    calcular_serie_anual_clima_municipio,
    calcular_serie_mensal,
    calcular_thi,
    calcular_variacao_anual_efetivo,
    filtrar_recorte_horario,
    formatar_inteiro_br,
    formatar_limiar_br,
    formatar_numero_br,
    identificar_episodios,
    resumir_episodios,
    validar_entradas_simulador,
)
from src.constantes import (
    ANOS_DISPONIVEIS,
    CELULAS_ERA5_COMPARTILHADAS,
    COR_CRITICO,
    COR_TEMPERATURA,
    COR_THI,
    COR_UMIDADE,
    COR_VERDE_INSTITUCIONAL,
    FORMULA_THI_TEXTO,
    INDICADORES_ANUAIS_AVICULTURA,
    INDICADORES_COMPARACAO,
    LIMIAR_PADRAO_C,
    MUNICIPIOS,
    REFERENCIAS_THI_TEXTO,
)
from src.dados import (
    ErroDadosAusentes,
    carregar_auditoria,
    carregar_dados_horarios,
    carregar_efetivo_avicola,
    extrair_avisos_auditoria,
)
from src.exportacao import (
    exportar_comparacao_municipios_csv,
    exportar_efetivo_avicola_csv,
    exportar_episodios_csv,
    exportar_serie_climatica_csv,
    exportar_simulacao_csv,
)
from src.graficos import (
    grafico_barras_horas_mensais,
    grafico_comparacao_efetivo_clima,
    grafico_comparacao_mensal,
    grafico_efetivo_avicola,
    grafico_linha_mensal,
)


st.set_page_config(
    page_title="Análise Climática e Avicultura · Lago de Itaipu",
    page_icon="🌡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def injetar_css() -> None:
    """Aplica os tokens visuais idênticos à interface de referência Low-Code."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        #MainMenu, header, footer,
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        [data-testid="stSidebarCollapsedControl"],
        section[data-testid="stSidebar"] {
            display: none !important;
            visibility: hidden !important;
        }

        html, body, [class*="css"], .stApp {
            font-family: 'Inter', sans-serif !important;
            background-color: #F4F6F8 !important;
            color: #1F2937 !important;
        }

        .block-container {
            max-width: 1280px !important;
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
        }

        div[data-testid="stWidgetLabel"] label,
        div[data-testid="stWidgetLabel"] p {
            color: #4C5664 !important;
            font-size: 14px !important;
            font-weight: 500 !important;
        }

        div[data-testid="stVerticalBlockBorderWrapper"]:has(.filter-card-marker) {
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 8px !important;
            padding: 1.25rem 1.25rem 1rem 1.25rem !important;
            margin-bottom: 1rem !important;
        }

        div[data-testid="stVerticalBlockBorderWrapper"]:has(.chart-card-marker) {
            background-color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 1rem 1rem 0.5rem 1rem !important;
            margin-bottom: 0.75rem !important;
        }

        div[data-testid="stVerticalBlockBorderWrapper"]:has(.info-card-marker) {
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 8px !important;
            padding: 0.9rem 1.15rem !important;
            margin-top: 0.75rem !important;
        }

        .app-header {
            border-left: 4px solid #164E3D;
            padding-left: 14px;
            margin-bottom: 18px;
        }
        .app-title {
            font-size: 24px;
            font-weight: 700;
            color: #164E3D;
            line-height: 1.2;
            margin: 0 0 4px 0;
        }
        .app-subtitle {
            font-size: 15px;
            font-weight: 600;
            color: #1F2937;
            margin: 0 0 4px 0;
        }
        .app-desc {
            font-size: 13px;
            color: #64748B;
            margin: 0;
        }

        .kpi-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 0px;
            padding: 10px 14px;
            height: 100%;
            box-sizing: border-box;
        }
        .kpi-label {
            font-size: 12px;
            font-weight: 600;
            color: #64748B;
            letter-spacing: 0.48px;
            text-transform: uppercase;
            margin-bottom: 4px;
        }
        .kpi-value {
            font-size: 26px;
            font-weight: 700;
            line-height: 1.2;
            margin-bottom: 4px;
        }
        .kpi-footer {
            font-size: 12px;
            color: #64748B;
            line-height: 1.3;
        }

        .section-divider {
            border: none;
            border-top: 1px solid #E2E8F0;
            margin: 24px 0 16px 0;
        }
        .section-title {
            font-size: 18px !important;
            font-weight: 700 !important;
            color: #1F2937 !important;
            margin: 0 0 4px 0 !important;
            padding: 0 !important;
        }
        .section-desc {
            font-size: 13px !important;
            color: #64748B !important;
            margin: 0 0 14px 0 !important;
            line-height: 1.45;
        }

        .chart-card-title {
            font-size: 13px;
            font-weight: 700;
            color: #1F2937;
            margin-bottom: 6px;
        }

        .discrete-note {
            font-size: 13px;
            color: #64748B;
            line-height: 1.45;
            margin: 0;
        }

        .scenario-label {
            font-size: 14px;
            font-weight: 700;
            color: #1F2937;
            margin-bottom: 6px;
            margin-top: 6px;
        }

        div[data-testid="stDownloadButton"] > button {
            background-color: #164E3D !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 8px !important;
            font-size: 14px !important;
            font-weight: 500 !important;
            padding: 0.55rem 0.85rem !important;
        }
        div[data-testid="stDownloadButton"] > button:hover {
            background-color: #113D30 !important;
            color: #FFFFFF !important;
        }
        div[data-testid="stDownloadButton"] > button p,
        div[data-testid="stDownloadButton"] > button span,
        div[data-testid="stDownloadButton"] > button svg {
            color: #FFFFFF !important;
            fill: #FFFFFF !important;
        }

        .app-footer {
            text-align: center;
            font-size: 12px;
            color: #64748B;
            line-height: 1.55;
            margin-top: 8px;
        }

        @media (max-width: 768px) {
            .block-container {
                padding-left: 1rem !important;
                padding-right: 1rem !important;
            }
            .kpi-card {
                margin-bottom: 8px;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(rotulo: str, valor: str, rodape: str, cor: str) -> None:
    """Renderiza um cartão de KPI com cantos retos e tokens definidos."""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{html.escape(rotulo)}</div>
            <div class="kpi-value" style="color: {cor};">{html.escape(valor)}</div>
            <div class="kpi-footer">{html.escape(rodape)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_secao(titulo: str, descricao: str) -> None:
    """Renderiza divisória horizontal, título 18px e frase descritiva 13px."""
    st.markdown(
        f"""
        <hr class="section-divider" />
        <h2 class="section-title">{html.escape(titulo)}</h2>
        <p class="section-desc">{html.escape(descricao)}</p>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner="Carregando base climática horária...")
def obter_dados_horarios() -> pd.DataFrame:
    return carregar_dados_horarios()


@st.cache_data(show_spinner="Carregando efetivo avícola...")
def obter_efetivo_avicola() -> pd.DataFrame:
    df = carregar_efetivo_avicola()
    return calcular_variacao_anual_efetivo(df)


@st.cache_data
def obter_auditoria() -> dict[str, Any]:
    return carregar_auditoria()


@st.cache_data
def obter_recorte_municipio(
    _df_horario: pd.DataFrame,
    municipio: str,
    ano_inicial: int,
    ano_final: int,
    limiar: float,
) -> tuple[dict[str, float | int], pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    recorte = filtrar_recorte_horario(
        _df_horario,
        ano_inicial=ano_inicial,
        ano_final=ano_final,
        municipio=municipio,
    )
    kpis = calcular_kpis_climaticos(recorte, limiar=limiar)
    mensal = calcular_serie_mensal(recorte, limiar=limiar)
    episodios = identificar_episodios(recorte, limiar=limiar)
    anual_clima = calcular_serie_anual_clima_municipio(recorte, limiar=limiar)
    return kpis, mensal, episodios, anual_clima


@st.cache_data
def obter_comparacao_todos(
    _df_horario: pd.DataFrame,
    ano_inicial: int,
    ano_final: int,
    limiar: float,
) -> pd.DataFrame:
    recorte_todos = filtrar_recorte_horario(
        _df_horario,
        ano_inicial=ano_inicial,
        ano_final=ano_final,
        municipio=None,
    )
    return calcular_comparacao_municipios(recorte_todos, limiar=limiar)


def _formatar_tabela_mensal(df_mensal: pd.DataFrame, limiar_texto: str) -> pd.DataFrame:
    if df_mensal.empty:
        return pd.DataFrame()
    return pd.DataFrame(
        {
            "Mês/ano": df_mensal["mes_ano_label"],
            "Horas obs.": df_mensal["horas_observadas"].map(formatar_inteiro_br),
            "Temp. média (°C)": df_mensal["temp_media_c"].map(lambda v: formatar_numero_br(v, 2)),
            "Temp. máx. (°C)": df_mensal["temp_max_c"].map(lambda v: formatar_numero_br(v, 2)),
            "Umidade média (%)": df_mensal["umidade_media_pct"].map(lambda v: formatar_numero_br(v, 2)),
            "THI médio": df_mensal["thi_medio"].map(lambda v: formatar_numero_br(v, 2)),
            "THI máximo": df_mensal["thi_maximo"].map(lambda v: formatar_numero_br(v, 2)),
            f"Horas ≥ {limiar_texto} °C": df_mensal["horas_criticas"].map(formatar_inteiro_br),
            "Intensidade (°C·h)": df_mensal["intensidade_c_h"].map(lambda v: formatar_numero_br(v, 2)),
        }
    )


def _formatar_tabela_episodios(df_episodios: pd.DataFrame) -> pd.DataFrame:
    if df_episodios.empty:
        return pd.DataFrame()
    return pd.DataFrame(
        {
            "Início": pd.to_datetime(df_episodios["inicio"]).dt.strftime("%d/%m/%Y %H:%M"),
            "Fim": pd.to_datetime(df_episodios["fim"]).dt.strftime("%d/%m/%Y %H:%M"),
            "Duração (h)": df_episodios["duracao_horas"].map(formatar_inteiro_br),
            "Intensidade (°C·h)": df_episodios["intensidade_c_h"].map(lambda v: formatar_numero_br(v, 2)),
        }
    )


def _formatar_tabela_comparacao(df_comp: pd.DataFrame, limiar_texto: str) -> pd.DataFrame:
    if df_comp.empty:
        return pd.DataFrame()
    return pd.DataFrame(
        {
            "Município": df_comp["municipio"],
            "UF": df_comp["uf"],
            "Temp. média (°C)": df_comp["temp_media_c"].map(lambda v: formatar_numero_br(v, 2)),
            "Temp. máx. (°C)": df_comp["temp_max_c"].map(lambda v: formatar_numero_br(v, 2)),
            "Umidade média (%)": df_comp["umidade_media_pct"].map(lambda v: formatar_numero_br(v, 2)),
            "THI médio": df_comp["thi_medio"].map(lambda v: formatar_numero_br(v, 2)),
            "THI máximo": df_comp["thi_maximo"].map(lambda v: formatar_numero_br(v, 2)),
            f"Horas ≥ {limiar_texto} °C": df_comp["horas_criticas"].map(formatar_inteiro_br),
            "Episódios": df_comp["episodios"].map(formatar_inteiro_br),
        }
    )


def _formatar_tabela_efetivo(df_efetivo: pd.DataFrame) -> pd.DataFrame:
    if df_efetivo.empty:
        return pd.DataFrame()
    return pd.DataFrame(
        {
            "Ano": df_efetivo["ano"].astype(str),
            "Efetivo (cabeças)": df_efetivo["efetivo_galinaceos"].map(formatar_inteiro_br),
            "Efetivo (mil cabeças)": (df_efetivo["efetivo_galinaceos"] / 1000.0).map(
                lambda v: formatar_numero_br(v, 2)
            ),
            "Variação anual (%)": df_efetivo["variacao_pct_calculada"].map(
                lambda v: f"{formatar_numero_br(v, 2)} %" if pd.notna(v) else "—"
            ),
        }
    )


def _render_cenario_simulador(
    chave: str,
    titulo_cenario: str,
    temp_padrao: float,
    umid_padrao: float,
    pressao_padrao: float,
) -> dict[str, float | str | None]:
    st.markdown(f'<div class="scenario-label">{html.escape(titulo_cenario)}</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns([1.15, 1.15, 1.15, 1.55])
    with c1:
        temp_val = st.number_input(
            "Temperatura do ar (°C)",
            value=float(temp_padrao),
            step=0.5,
            format="%.1f",
            key=f"sim_temp_{chave}",
        )
    with c2:
        umid_val = st.number_input(
            "Umidade relativa (%)",
            min_value=0.0,
            max_value=100.0,
            value=float(umid_padrao),
            step=1.0,
            format="%.1f",
            key=f"sim_umid_{chave}",
        )
    with c3:
        pressao_val = st.number_input(
            "Pressão (hPa, opcional)",
            min_value=800.0,
            max_value=1100.0,
            value=float(pressao_padrao),
            step=1.0,
            format="%.1f",
            key=f"sim_press_{chave}",
            help="Campo informativo; a equação de Stull (2011) e o THI não utilizam a pressão atmosférica.",
        )

    validacao = validar_entradas_simulador(temp_val, umid_val)
    tw_val: float | None = None
    thi_val: float | None = None

    with c4:
        if validacao.valido:
            tw_val, thi_val = calcular_thi(temp_val, umid_val)
            render_kpi_card(
                rotulo="THI SIMULADO",
                valor=formatar_numero_br(thi_val, 2),
                rodape=f"Índice adimensional; Tw = {formatar_numero_br(tw_val, 2)} °C",
                cor=COR_THI,
            )
        else:
            render_kpi_card(
                rotulo="THI SIMULADO",
                valor="—",
                rodape="Entradas fora do domínio válido (UR 0% a 100%)",
                cor=COR_CRITICO,
            )

    for erro in validacao.erros:
        st.error(f"{titulo_cenario}: {erro}")
    for aviso in validacao.avisos:
        st.warning(f"{titulo_cenario}: {aviso}")

    return {
        "cenario": titulo_cenario,
        "temperatura_c": float(temp_val),
        "umidade_pct": float(umid_val),
        "pressao_hpa": float(pressao_val),
        "tw_c": tw_val,
        "thi": thi_val,
    }


def main() -> None:
    injetar_css()

    # 1. Cabeçalho (topo, sem cartão)
    st.markdown(
        """
        <div class="app-header">
            <h1 class="app-title">Análise Climática e Avicultura</h1>
            <div class="app-subtitle">Municípios lindeiros ao Lago de Itaipu</div>
            <p class="app-desc">Sistema de visualização e análise de indicadores climáticos e do efetivo de galináceos entre 2019 e 2025.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        df_horario = obter_dados_horarios()
        df_efetivo_todos = obter_efetivo_avicola()
        auditoria = obter_auditoria()
    except ErroDadosAusentes as exc:
        st.error(str(exc))
        st.info(
            "Instrução: coloque os arquivos CSV e JSON originais na pasta `data/` e "
            "execute `python preparar_dados.py` na raiz do projeto."
        )
        st.stop()
    except Exception as exc:
        st.error(f"Erro inesperado ao carregar os dados: {exc}")
        st.stop()

    municipios_disponiveis = sorted(
        {str(m) for m in df_horario["municipio"].unique()}.union(set(MUNICIPIOS))
    )

    # 2. Cartão de filtros
    with st.container(border=True):
        st.markdown('<div class="filter-card-marker"></div>', unsafe_allow_html=True)
        col_mun, col_ini, col_fim, col_lim = st.columns([2.2, 1.0, 1.0, 1.3])
        with col_mun:
            municipio_sel = st.selectbox(
                "Município",
                options=municipios_disponiveis,
                index=0,
                key="filtro_municipio",
            )
        with col_ini:
            ano_inicial = st.selectbox(
                "Ano inicial",
                options=ANOS_DISPONIVEIS,
                index=0,
                key="filtro_ano_inicial",
            )
        with col_fim:
            ano_final = st.selectbox(
                "Ano final",
                options=ANOS_DISPONIVEIS,
                index=len(ANOS_DISPONIVEIS) - 1,
                key="filtro_ano_final",
            )
        with col_lim:
            limiar = st.number_input(
                "Limiar de temperatura (°C)",
                min_value=-20.0,
                max_value=50.0,
                value=LIMIAR_PADRAO_C,
                step=0.5,
                format="%.1f",
                key="filtro_limiar",
            )

    if ano_inicial > ano_final:
        st.error(
            f"Intervalo de período inválido: o ano inicial ({ano_inicial}) deve ser "
            f"menor ou igual ao ano final ({ano_final}). Ajuste os filtros para continuar."
        )
        st.stop()

    limiar_texto = formatar_limiar_br(limiar)
    kpis, df_mensal, df_episodios, df_anual_clima = obter_recorte_municipio(
        df_horario,
        municipio=municipio_sel,
        ano_inicial=ano_inicial,
        ano_final=ano_final,
        limiar=limiar,
    )

    # 3. Linha de 4 cartões de KPI principais
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            rotulo="TEMPERATURA MÉDIA",
            valor=f"{formatar_numero_br(kpis['temp_media_c'], 2)} °C",
            rodape=f"Média no período · Máx: {formatar_numero_br(kpis['temp_max_c'], 2)} °C",
            cor=COR_TEMPERATURA,
        )
    with k2:
        render_kpi_card(
            rotulo="UMIDADE RELATIVA MÉDIA",
            valor=f"{formatar_numero_br(kpis['umidade_media_pct'], 2)} %",
            rodape="Média no período",
            cor=COR_UMIDADE,
        )
    with k3:
        render_kpi_card(
            rotulo="THI MÉDIO",
            valor=formatar_numero_br(kpis["thi_medio"], 2),
            rodape=f"Média no período · Máx: {formatar_numero_br(kpis['thi_maximo'], 2)}",
            cor=COR_THI,
        )
    with k4:
        render_kpi_card(
            rotulo=f"HORAS ≥ {limiar_texto} °C",
            valor=f"{formatar_inteiro_br(kpis['horas_criticas'])} h",
            rodape="Total no período (limiar exploratório)",
            cor=COR_CRITICO,
        )

    # 4a) Análise climática histórica
    render_secao(
        "Análise climática histórica",
        f"Séries mensais de {municipio_sel} entre {ano_inicial} e {ano_final} (agregação mensal a partir dos dados horários; fonte Open-Meteo/ERA5). "
        f"{FORMULA_THI_TEXTO} {REFERENCIAS_THI_TEXTO}",
    )

    g1, g2 = st.columns(2)
    with g1:
        with st.container(border=True):
            st.markdown(
                '<div class="chart-card-marker"></div><div class="chart-card-title">Temperatura média mensal</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                grafico_linha_mensal(
                    df_mensal,
                    coluna_y="temp_media_c",
                    titulo_y="Temperatura (°C)",
                    cor=COR_TEMPERATURA,
                    unidade="°C",
                ),
                width="stretch",
                config={"displayModeBar": "hover", "displaylogo": False},
            )
    with g2:
        with st.container(border=True):
            st.markdown(
                '<div class="chart-card-marker"></div><div class="chart-card-title">Umidade relativa média mensal</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                grafico_linha_mensal(
                    df_mensal,
                    coluna_y="umidade_media_pct",
                    titulo_y="Umidade relativa (%)",
                    cor=COR_UMIDADE,
                    unidade="%",
                ),
                width="stretch",
                config={"displayModeBar": "hover", "displaylogo": False},
            )

    g3, g4 = st.columns(2)
    with g3:
        with st.container(border=True):
            st.markdown(
                '<div class="chart-card-marker"></div><div class="chart-card-title">Índice de temperatura e umidade (THI) médio mensal</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                grafico_linha_mensal(
                    df_mensal,
                    coluna_y="thi_medio",
                    titulo_y="THI médio",
                    cor=COR_THI,
                    unidade="",
                    com_marcadores=True,
                ),
                width="stretch",
                config={"displayModeBar": "hover", "displaylogo": False},
            )
    with g4:
        with st.container(border=True):
            st.markdown(
                f'<div class="chart-card-marker"></div><div class="chart-card-title">Horas mensais com temperatura ≥ {html.escape(limiar_texto)} °C</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                grafico_barras_horas_mensais(df_mensal, limiar_texto=limiar_texto),
                width="stretch",
                config={"displayModeBar": "hover", "displaylogo": False},
            )

    df_mensal_tabela = _formatar_tabela_mensal(df_mensal, limiar_texto=limiar_texto)
    st.dataframe(df_mensal_tabela, width="stretch", hide_index=True, height=280)

    # 4b) Episódios de calor
    render_secao(
        "Episódios de calor",
        f"Sequências de horas consecutivas (espaçamento exato de 1 h) com temperatura ≥ {limiar_texto} °C em {municipio_sel} "
        f"({ano_inicial}–{ano_final}). Episódios que cruzam as bordas do período selecionado são cortados no recorte. "
        "Limiar de caráter exclusivamente exploratório.",
    )

    resumo_ep = resumir_episodios(df_episodios)
    ek1, ek2, ek3, ek4 = st.columns(4)
    with ek1:
        render_kpi_card(
            rotulo="NÚMERO DE EPISÓDIOS",
            valor=formatar_inteiro_br(resumo_ep["num_episodios"]),
            rodape="Sequências consecutivas no recorte",
            cor=COR_CRITICO,
        )
    with ek2:
        render_kpi_card(
            rotulo="DURAÇÃO MÉDIA (h)",
            valor=f"{formatar_numero_br(resumo_ep['duracao_media_h'], 2)} h",
            rodape="Média por episódio",
            cor=COR_CRITICO,
        )
    with ek3:
        render_kpi_card(
            rotulo="DURAÇÃO MÁXIMA (h)",
            valor=f"{formatar_inteiro_br(resumo_ep['duracao_maxima_h'])} h",
            rodape="Maior sequência consecutiva",
            cor=COR_CRITICO,
        )
    with ek4:
        render_kpi_card(
            rotulo="INTENSIDADE TÉRMICA ACUMULADA (°C·h)",
            valor=f"{formatar_numero_br(resumo_ep['intensidade_acumulada_c_h'], 2)} °C·h",
            rodape=f"Soma de (T − {limiar_texto}) nas horas críticas",
            cor=COR_CRITICO,
        )

    if df_episodios.empty:
        st.info(
            f"Nenhum episódio registrado para {municipio_sel} entre {ano_inicial} e {ano_final} "
            f"com limiar ≥ {limiar_texto} °C."
        )
    else:
        st.dataframe(
            _formatar_tabela_episodios(df_episodios),
            width="stretch",
            hide_index=True,
            height=280,
        )

    # 4c) Comparação entre municípios
    render_secao(
        "Comparação entre municípios",
        f"Comparativo mensal e agregado entre os 16 municípios lindeiros ao Lago de Itaipu no recorte {ano_inicial}–{ano_final} (limiar ≥ {limiar_texto} °C).",
    )

    opcoes_comp = [m for m in municipios_disponiveis if m != municipio_sel]
    if not opcoes_comp:
        opcoes_comp = municipios_disponiveis

    cc1, cc2 = st.columns(2)
    with cc1:
        municipio_comp = st.selectbox(
            "Município de comparação",
            options=opcoes_comp,
            index=0,
            key="comp_municipio",
        )
    with cc2:
        indicador_comp = st.selectbox(
            "Indicador",
            options=list(INDICADORES_COMPARACAO),
            index=0,
            key="comp_indicador",
        )

    _, df_mensal_comp, _, _ = obter_recorte_municipio(
        df_horario,
        municipio=municipio_comp,
        ano_inicial=ano_inicial,
        ano_final=ano_final,
        limiar=limiar,
    )

    with st.container(border=True):
        st.markdown(
            f'<div class="chart-card-marker"></div><div class="chart-card-title">Comparação: {html.escape(indicador_comp)} mensal</div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            grafico_comparacao_mensal(
                df_principal=df_mensal,
                df_comparacao=df_mensal_comp,
                nome_principal=municipio_sel,
                nome_comparacao=municipio_comp,
                indicador=indicador_comp,
                limiar_texto=limiar_texto,
            ),
            width="stretch",
            config={"displayModeBar": "hover", "displaylogo": False},
        )

    df_comp_todos = obter_comparacao_todos(
        df_horario,
        ano_inicial=ano_inicial,
        ano_final=ano_final,
        limiar=limiar,
    )
    st.dataframe(
        _formatar_tabela_comparacao(df_comp_todos, limiar_texto=limiar_texto),
        width="stretch",
        hide_index=True,
        height=380,
    )

    grupos_txt = "; ".join(" e ".join(grupo) for grupo in CELULAS_ERA5_COMPARTILHADAS)
    with st.container(border=True):
        st.markdown(
            f"""
            <div class="info-card-marker"></div>
            <p class="discrete-note">
                <strong>Nota sobre independência espacial (grade ERA5 0,25°):</strong>
                Os 16 municípios correspondem a 11 células de grade ERA5 distintas; portanto, os dados climáticos
                não são independentes entre os seguintes municípios que compartilham a mesma célula:
                {html.escape(grupos_txt)}.
            </p>
            """,
            unsafe_allow_html=True,
        )

    # 4d) Evolução do efetivo avícola
    render_secao(
        "Evolução do efetivo avícola",
        f"Efetivo anual de galináceos em milhares de cabeças para {municipio_sel} ({ano_inicial}–{ano_final}), fonte IBGE (PPM, SIDRA tabela 3939, posição em 31/12). "
        "Aviso metodológico: o efetivo refere-se ao estoque existente em 31/12 e não representa abate nem volume de produção; a associação visual com indicadores climáticos é estritamente exploratória, sem inferência de causalidade.",
    )

    df_efetivo_recorte = df_efetivo_todos[
        (df_efetivo_todos["municipio"] == municipio_sel)
        & (df_efetivo_todos["ano"] >= ano_inicial)
        & (df_efetivo_todos["ano"] <= ano_final)
    ].sort_values("ano")

    if df_efetivo_recorte.empty:
        st.info(f"Sem registros de efetivo avícola para {municipio_sel} no período {ano_inicial}–{ano_final}.")
    else:
        with st.container(border=True):
            st.markdown(
                '<div class="chart-card-marker"></div><div class="chart-card-title">Efetivo de galináceos por ano</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                grafico_efetivo_avicola(df_efetivo_recorte),
                width="stretch",
                config={"displayModeBar": "hover", "displaylogo": False},
            )

        st.dataframe(
            _formatar_tabela_efetivo(df_efetivo_recorte),
            width="stretch",
            hide_index=True,
        )

        indicador_anual_sel = st.selectbox(
            "Indicador climático anual para comparação visual",
            options=list(INDICADORES_ANUAIS_AVICULTURA),
            index=0,
            key="avicultura_indicador_anual",
        )

        with st.container(border=True):
            st.markdown(
                f'<div class="chart-card-marker"></div><div class="chart-card-title">Comparação visual: Efetivo avícola × {html.escape(indicador_anual_sel)}</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                grafico_comparacao_efetivo_clima(
                    df_efetivo=df_efetivo_recorte,
                    df_clima_anual=df_anual_clima,
                    indicador_anual=indicador_anual_sel,
                    limiar_texto=limiar_texto,
                ),
                width="stretch",
                config={"displayModeBar": "hover", "displaylogo": False},
            )

    # 4e) Simulador de índice térmico (THI)
    render_secao(
        "Simulador de índice térmico (THI)",
        f"{FORMULA_THI_TEXTO} {REFERENCIAS_THI_TEXTO} "
        "Simulador estritamente exploratório; não fornece recomendações de manejo.",
    )

    cenario_a = _render_cenario_simulador(
        chave="a",
        titulo_cenario="Cenário A",
        temp_padrao=28.0,
        umid_padrao=60.0,
        pressao_padrao=985.0,
    )
    cenario_b = _render_cenario_simulador(
        chave="b",
        titulo_cenario="Cenário B",
        temp_padrao=34.0,
        umid_padrao=75.0,
        pressao_padrao=985.0,
    )

    # 4f) Exportação de dados
    render_secao(
        "Exportação de dados",
        "Os arquivos CSV respeitam os filtros selecionados; codificação UTF-8 com BOM, separador ponto e vírgula (;) e vírgula como separador decimal, incluindo colunas de metadados (município, período, limiar e unidade).",
    )

    sufixo = f"{municipio_sel.lower().replace(' ', '_')}_{ano_inicial}_{ano_final}"
    b1, b2, b3, b4, b5 = st.columns(5)
    with b1:
        st.download_button(
            label="Série climática",
            data=exportar_serie_climatica_csv(df_mensal, municipio_sel, ano_inicial, ano_final, limiar),
            file_name=f"serie_climatica_{sufixo}.csv",
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
            key="dl_serie_climatica",
        )
    with b2:
        st.download_button(
            label="Episódios de calor",
            data=exportar_episodios_csv(df_episodios, municipio_sel, ano_inicial, ano_final, limiar),
            file_name=f"episodios_calor_{sufixo}.csv",
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
            key="dl_episodios",
        )
    with b3:
        st.download_button(
            label="Comparação municípios",
            data=exportar_comparacao_municipios_csv(df_comp_todos, municipio_sel, ano_inicial, ano_final, limiar),
            file_name=f"comparacao_municipios_{ano_inicial}_{ano_final}.csv",
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
            key="dl_comparacao",
        )
    with b4:
        st.download_button(
            label="Efetivo avícola",
            data=exportar_efetivo_avicola_csv(df_efetivo_recorte, municipio_sel, ano_inicial, ano_final, limiar),
            file_name=f"efetivo_avicola_{sufixo}.csv",
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
            key="dl_efetivo",
        )
    with b5:
        st.download_button(
            label="Simulação THI",
            data=exportar_simulacao_csv([cenario_a, cenario_b], municipio_sel, ano_inicial, ano_final, limiar),
            file_name=f"simulacao_thi_{sufixo}.csv",
            mime="text/csv",
            icon=":material/download:",
            width="stretch",
            key="dl_simulacao",
        )

    # 5. Rodapé centralizado
    avisos = extrair_avisos_auditoria(auditoria)
    avisos_html = ""
    if avisos:
        itens = "<br />".join(html.escape(a) for a in avisos)
        avisos_html = f"<br /><br /><strong>Avisos de integração:</strong><br />{itens}"

    st.markdown(
        f"""
        <hr class="section-divider" />
        <div class="app-footer">
            Fontes dos dados: Open-Meteo (variáveis climáticas) e IBGE (efetivo de galináceos) ·
            Período analisado: 2019–2025 · Abrangência: 16 municípios lindeiros ao Lago de Itaipu
            {avisos_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
