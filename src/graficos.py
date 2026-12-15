"""Construtores dos gráficos Plotly seguindo os tokens visuais institucionais."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.calculos import formatar_inteiro_br, formatar_numero_br
from src.constantes import (
    COR_BORDA,
    COR_CRITICO,
    COR_FUNDO_CARTAO,
    COR_TEMPERATURA,
    COR_TEXTO_ESCURO,
    COR_TEXTO_SECUNDARIO,
    COR_THI,
    COR_UMIDADE,
    COR_VERDE_INSTITUCIONAL,
)


def _aplicar_layout_base(
    fig: go.Figure,
    titulo_x: str,
    titulo_y: str,
    mostrar_legenda: bool = False,
    altura: int = 290,
) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        font={"family": "Inter, sans-serif", "color": COR_TEXTO_ESCURO, "size": 12},
        plot_bgcolor=COR_FUNDO_CARTAO,
        paper_bgcolor=COR_FUNDO_CARTAO,
        margin={"l": 48, "r": 18, "t": 14, "b": 44},
        height=altura,
        showlegend=mostrar_legenda,
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0.0,
            "font": {"size": 12, "color": COR_TEXTO_ESCURO},
        },
        hovermode="x unified",
    )
    fig.update_xaxes(
        title_text=titulo_x,
        title_font={"size": 12, "color": COR_TEXTO_SECUNDARIO},
        tickfont={"size": 11, "color": COR_TEXTO_SECUNDARIO},
        showgrid=False,
        linecolor=COR_BORDA,
    )
    fig.update_yaxes(
        title_text=titulo_y,
        title_font={"size": 12, "color": COR_TEXTO_SECUNDARIO},
        tickfont={"size": 11, "color": COR_TEXTO_SECUNDARIO},
        showgrid=True,
        gridcolor=COR_BORDA,
        gridwidth=1,
        zeroline=False,
    )
    return fig


def grafico_linha_mensal(
    df_mensal: pd.DataFrame,
    coluna_y: str,
    titulo_y: str,
    cor: str,
    unidade: str,
    com_marcadores: bool = False,
) -> go.Figure:
    """Cria gráfico de linha mensal com eixo X MM/AAAA e hover em pt-BR."""
    fig = go.Figure()
    if not df_mensal.empty:
        valores_texto = [
            f"{formatar_numero_br(v, 2)} {unidade}".strip()
            for v in df_mensal[coluna_y]
        ]
        modo = "lines+markers" if com_marcadores else "lines"
        fig.add_trace(
            go.Scatter(
                x=df_mensal["data_mes"],
                y=df_mensal[coluna_y],
                mode=modo,
                line={"color": cor, "width": 2.2},
                marker={"color": cor, "size": 5} if com_marcadores else None,
                customdata=list(zip(df_mensal["mes_ano_label"], valores_texto)),
                hovertemplate="<b>%{customdata[0]}</b><br>" + f"{titulo_y}: " + "%{customdata[1]}<extra></extra>",
            )
        )
    _aplicar_layout_base(fig, titulo_x="Mês/ano", titulo_y=titulo_y, mostrar_legenda=False)
    fig.update_xaxes(tickformat="%m/%Y")
    return fig


def grafico_barras_horas_mensais(
    df_mensal: pd.DataFrame,
    limiar_texto: str,
) -> go.Figure:
    """Cria gráfico de barras vermelhas para horas mensais >= limiar."""
    fig = go.Figure()
    titulo_y = f"Horas ≥ {limiar_texto} °C (h)"
    if not df_mensal.empty:
        valores_texto = [f"{formatar_inteiro_br(v)} h" for v in df_mensal["horas_criticas"]]
        fig.add_trace(
            go.Bar(
                x=df_mensal["data_mes"],
                y=df_mensal["horas_criticas"],
                marker_color=COR_CRITICO,
                customdata=list(zip(df_mensal["mes_ano_label"], valores_texto)),
                hovertemplate="<b>%{customdata[0]}</b><br>" + f"{titulo_y}: " + "%{customdata[1]}<extra></extra>",
            )
        )
    _aplicar_layout_base(fig, titulo_x="Mês/ano", titulo_y=titulo_y, mostrar_legenda=False)
    fig.update_xaxes(tickformat="%m/%Y")
    return fig


def grafico_comparacao_mensal(
    df_principal: pd.DataFrame,
    df_comparacao: pd.DataFrame,
    nome_principal: str,
    nome_comparacao: str,
    indicador: str,
    limiar_texto: str,
) -> go.Figure:
    """Cria gráfico comparativo mensal de dois municípios (verde vs laranja)."""
    mapa = {
        "Temperatura média": ("temp_media_c", "Temperatura média (°C)", "°C", False),
        "Umidade relativa média": ("umidade_media_pct", "Umidade relativa média (%)", "%", False),
        "THI médio": ("thi_medio", "THI médio", "", False),
        "Horas ≥ limiar": ("horas_criticas", f"Horas ≥ {limiar_texto} °C (h)", "h", True),
    }
    coluna, titulo_y, unidade, inteiro = mapa[indicador]

    fig = go.Figure()
    for df_m, nome, cor in [
        (df_principal, nome_principal, COR_VERDE_INSTITUCIONAL),
        (df_comparacao, nome_comparacao, COR_TEMPERATURA),
    ]:
        if df_m.empty:
            continue
        if inteiro:
            textos = [f"{formatar_inteiro_br(v)} {unidade}".strip() for v in df_m[coluna]]
        else:
            textos = [f"{formatar_numero_br(v, 2)} {unidade}".strip() for v in df_m[coluna]]
        fig.add_trace(
            go.Scatter(
                x=df_m["data_mes"],
                y=df_m[coluna],
                name=nome,
                mode="lines",
                line={"color": cor, "width": 2.3},
                customdata=list(zip(df_m["mes_ano_label"], textos)),
                hovertemplate=f"<b>{nome}</b> (%{{customdata[0]}}): %{{customdata[1]}}<extra></extra>",
            )
        )

    _aplicar_layout_base(
        fig,
        titulo_x="Mês/ano",
        titulo_y=titulo_y,
        mostrar_legenda=True,
        altura=320,
    )
    fig.update_xaxes(tickformat="%m/%Y")
    return fig


def grafico_efetivo_avicola(df_efetivo: pd.DataFrame) -> go.Figure:
    """Cria gráfico de linha verde com marcadores brancos de borda verde para efetivo."""
    fig = go.Figure()
    if not df_efetivo.empty:
        mil_cabecas = df_efetivo["efetivo_galinaceos"] / 1000.0
        textos = [f"{formatar_numero_br(v, 2)} mil cabeças" for v in mil_cabecas]
        fig.add_trace(
            go.Scatter(
                x=df_efetivo["ano"],
                y=mil_cabecas,
                mode="lines+markers",
                line={"color": COR_VERDE_INSTITUCIONAL, "width": 2.5},
                marker={
                    "color": COR_FUNDO_CARTAO,
                    "size": 9,
                    "line": {"color": COR_VERDE_INSTITUCIONAL, "width": 2.5},
                },
                customdata=textos,
                hovertemplate="<b>Ano %{x}</b><br>Efetivo: %{customdata}<extra></extra>",
            )
        )
    _aplicar_layout_base(
        fig,
        titulo_x="Ano",
        titulo_y="Efetivo (mil cabeças)",
        mostrar_legenda=False,
        altura=300,
    )
    fig.update_xaxes(dtick=1, tickformat="d")
    return fig


def grafico_comparacao_efetivo_clima(
    df_efetivo: pd.DataFrame,
    df_clima_anual: pd.DataFrame,
    indicador_anual: str,
    limiar_texto: str,
) -> go.Figure:
    """Cria gráfico de eixos duplos comparando efetivo anual e indicador climático anual."""
    mapa = {
        "Temperatura média (°C)": ("temp_media_c", "Temperatura média (°C)", COR_TEMPERATURA, "°C", False),
        "Temperatura máxima (°C)": ("temp_max_c", "Temperatura máxima (°C)", COR_TEMPERATURA, "°C", False),
        "Umidade relativa média (%)": ("umidade_media_pct", "Umidade relativa média (%)", COR_UMIDADE, "%", False),
        "THI médio": ("thi_medio", "THI médio", COR_THI, "", False),
        "Horas ≥ limiar (h)": ("horas_criticas", f"Horas ≥ {limiar_texto} °C (h)", COR_CRITICO, "h", True),
    }
    col_clima, label_clima, cor_clima, unidade, inteiro = mapa[indicador_anual]

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    combinado = df_efetivo.merge(df_clima_anual, on="ano", how="inner").sort_values("ano")

    if not combinado.empty:
        mil = combinado["efetivo_galinaceos"] / 1000.0
        txt_efetivo = [f"{formatar_numero_br(v, 2)} mil cabeças" for v in mil]
        fig.add_trace(
            go.Bar(
                x=combinado["ano"],
                y=mil,
                name="Efetivo (mil cabeças)",
                marker_color="rgba(22, 78, 61, 0.25)",
                marker_line={"color": COR_VERDE_INSTITUCIONAL, "width": 1.2},
                customdata=txt_efetivo,
                hovertemplate="<b>Ano %{x}</b><br>Efetivo: %{customdata}<extra></extra>",
            ),
            secondary_y=False,
        )

        if inteiro:
            txt_clima = [f"{formatar_inteiro_br(v)} {unidade}".strip() for v in combinado[col_clima]]
        else:
            txt_clima = [f"{formatar_numero_br(v, 2)} {unidade}".strip() for v in combinado[col_clima]]

        cor_linha = COR_TEMPERATURA if cor_clima == COR_THI else cor_clima
        fig.add_trace(
            go.Scatter(
                x=combinado["ano"],
                y=combinado[col_clima],
                name=label_clima,
                mode="lines+markers",
                line={"color": cor_linha, "width": 2.5},
                marker={"color": cor_linha, "size": 7},
                customdata=txt_clima,
                hovertemplate=f"<b>Ano %{{x}}</b><br>{label_clima}: %{{customdata}}<extra></extra>",
            ),
            secondary_y=True,
        )

    _aplicar_layout_base(
        fig,
        titulo_x="Ano",
        titulo_y="Efetivo (mil cabeças)",
        mostrar_legenda=True,
        altura=310,
    )
    fig.update_xaxes(dtick=1, tickformat="d")
    fig.update_yaxes(
        title_text="Efetivo (mil cabeças)",
        title_font={"size": 12, "color": COR_TEXTO_SECUNDARIO},
        tickfont={"size": 11, "color": COR_TEXTO_SECUNDARIO},
        showgrid=True,
        gridcolor=COR_BORDA,
        secondary_y=False,
    )
    fig.update_yaxes(
        title_text=label_clima,
        title_font={"size": 12, "color": COR_TEXTO_SECUNDARIO},
        tickfont={"size": 11, "color": COR_TEXTO_SECUNDARIO},
        showgrid=False,
        secondary_y=True,
    )
    return fig
