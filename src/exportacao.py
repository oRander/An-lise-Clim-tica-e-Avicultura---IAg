"""Geração dos arquivos CSV para download (UTF-8 BOM, ';', vírgula decimal)."""

from __future__ import annotations

import pandas as pd

from src.calculos import formatar_limiar_br


def _periodo_texto(ano_inicial: int, ano_final: int) -> str:
    return f"{int(ano_inicial)}-{int(ano_final)}"


def _limiar_texto_decimal(limiar: float) -> str:
    return formatar_limiar_br(limiar)


def _serializar_csv_br(df: pd.DataFrame) -> bytes:
    texto_csv = df.to_csv(
        index=False,
        sep=";",
        decimal=",",
        lineterminator="\n",
    )
    return texto_csv.encode("utf-8-sig")


def exportar_serie_climatica_csv(
    df_mensal: pd.DataFrame,
    municipio: str,
    ano_inicial: int,
    ano_final: int,
    limiar: float,
) -> bytes:
    """Prepara CSV da série climática mensal com colunas de metadados."""
    df_out = pd.DataFrame(
        {
            "municipio": municipio,
            "periodo": _periodo_texto(ano_inicial, ano_final),
            "limiar_c": _limiar_texto_decimal(limiar),
            "unidade": "°C; %; adimensional; h; °C·h",
            "ano": df_mensal["ano"] if not df_mensal.empty else pd.Series(dtype=int),
            "mes": df_mensal["mes"] if not df_mensal.empty else pd.Series(dtype=int),
            "mes_ano": df_mensal["mes_ano_label"] if not df_mensal.empty else pd.Series(dtype=str),
            "horas_observadas": df_mensal["horas_observadas"] if not df_mensal.empty else pd.Series(dtype=int),
            "temp_media_c": df_mensal["temp_media_c"].round(2) if not df_mensal.empty else pd.Series(dtype=float),
            "temp_max_c": df_mensal["temp_max_c"].round(2) if not df_mensal.empty else pd.Series(dtype=float),
            "umidade_media_pct": df_mensal["umidade_media_pct"].round(2) if not df_mensal.empty else pd.Series(dtype=float),
            "thi_medio": df_mensal["thi_medio"].round(2) if not df_mensal.empty else pd.Series(dtype=float),
            "thi_maximo": df_mensal["thi_maximo"].round(2) if not df_mensal.empty else pd.Series(dtype=float),
            "horas_criticas": df_mensal["horas_criticas"] if not df_mensal.empty else pd.Series(dtype=int),
            "intensidade_c_h": df_mensal["intensidade_c_h"].round(2) if not df_mensal.empty else pd.Series(dtype=float),
        }
    )
    return _serializar_csv_br(df_out)


def exportar_episodios_csv(
    df_episodios: pd.DataFrame,
    municipio: str,
    ano_inicial: int,
    ano_final: int,
    limiar: float,
) -> bytes:
    """Prepara CSV dos episódios de calor recalculados com metadados."""
    if df_episodios.empty:
        df_out = pd.DataFrame(
            columns=[
                "municipio",
                "periodo",
                "limiar_c",
                "unidade",
                "inicio",
                "fim",
                "duracao_horas",
                "intensidade_c_h",
                "ano_inicio",
            ]
        )
    else:
        df_out = pd.DataFrame(
            {
                "municipio": df_episodios["municipio"],
                "periodo": _periodo_texto(ano_inicial, ano_final),
                "limiar_c": _limiar_texto_decimal(limiar),
                "unidade": "h; °C·h",
                "inicio": pd.to_datetime(df_episodios["inicio"]).dt.strftime("%Y-%m-%d %H:%M:%S"),
                "fim": pd.to_datetime(df_episodios["fim"]).dt.strftime("%Y-%m-%d %H:%M:%S"),
                "duracao_horas": df_episodios["duracao_horas"],
                "intensidade_c_h": df_episodios["intensidade_c_h"].round(2),
                "ano_inicio": df_episodios["ano_inicio"],
            }
        )
    return _serializar_csv_br(df_out)


def exportar_comparacao_municipios_csv(
    df_comparacao: pd.DataFrame,
    municipio_referencia: str,
    ano_inicial: int,
    ano_final: int,
    limiar: float,
) -> bytes:
    """Prepara CSV comparativo dos 16 municípios com colunas de metadados."""
    df_out = pd.DataFrame(
        {
            "municipio_referencia": municipio_referencia,
            "periodo": _periodo_texto(ano_inicial, ano_final),
            "limiar_c": _limiar_texto_decimal(limiar),
            "unidade": "°C; %; adimensional; h; episódios; °C·h",
            "municipio": df_comparacao["municipio"],
            "uf": df_comparacao["uf"],
            "temp_media_c": df_comparacao["temp_media_c"].round(2),
            "temp_max_c": df_comparacao["temp_max_c"].round(2),
            "umidade_media_pct": df_comparacao["umidade_media_pct"].round(2),
            "thi_medio": df_comparacao["thi_medio"].round(2),
            "thi_maximo": df_comparacao["thi_maximo"].round(2),
            "horas_criticas": df_comparacao["horas_criticas"],
            "episodios": df_comparacao["episodios"],
            "intensidade_c_h": df_comparacao["intensidade_c_h"].round(2),
        }
    )
    return _serializar_csv_br(df_out)


def exportar_efetivo_avicola_csv(
    df_efetivo_recorte: pd.DataFrame,
    municipio: str,
    ano_inicial: int,
    ano_final: int,
    limiar: float,
) -> bytes:
    """Prepara CSV do efetivo anual de galináceos com colunas de metadados."""
    if df_efetivo_recorte.empty:
        df_out = pd.DataFrame(
            columns=[
                "municipio",
                "periodo",
                "limiar_c",
                "unidade",
                "codigo_ibge",
                "uf",
                "ano",
                "efetivo_galinaceos",
                "efetivo_mil_cabecas",
                "variacao_pct_ano",
            ]
        )
    else:
        df_out = pd.DataFrame(
            {
                "municipio": df_efetivo_recorte["municipio"],
                "periodo": _periodo_texto(ano_inicial, ano_final),
                "limiar_c": _limiar_texto_decimal(limiar),
                "unidade": "cabeças; mil cabeças; %",
                "codigo_ibge": df_efetivo_recorte["codigo_ibge"],
                "uf": df_efetivo_recorte["uf"],
                "ano": df_efetivo_recorte["ano"],
                "efetivo_galinaceos": df_efetivo_recorte["efetivo_galinaceos"],
                "efetivo_mil_cabecas": (df_efetivo_recorte["efetivo_galinaceos"] / 1000.0).round(3),
                "variacao_pct_ano": df_efetivo_recorte["variacao_pct_calculada"].round(2),
            }
        )
    return _serializar_csv_br(df_out)


def exportar_simulacao_csv(
    cenarios: list[dict[str, float | str | None]],
    municipio: str,
    ano_inicial: int,
    ano_final: int,
    limiar: float,
) -> bytes:
    """Prepara CSV dos cenários simulados de THI com metadados do recorte."""
    linhas = []
    for item in cenarios:
        linhas.append(
            {
                "municipio": municipio,
                "periodo": _periodo_texto(ano_inicial, ano_final),
                "limiar_c": _limiar_texto_decimal(limiar),
                "unidade": "°C; %; hPa; adimensional",
                "cenario": item["cenario"],
                "temperatura_c": round(float(item["temperatura_c"]), 2),
                "umidade_pct": round(float(item["umidade_pct"]), 2),
                "pressao_hpa": round(float(item["pressao_hpa"]), 2)
                if item.get("pressao_hpa") is not None
                else None,
                "tw_stull_c": round(float(item["tw_c"]), 2)
                if item.get("tw_c") is not None
                else None,
                "thi_simulado": round(float(item["thi"]), 2)
                if item.get("thi") is not None
                else None,
            }
        )
    return _serializar_csv_br(pd.DataFrame(linhas))
