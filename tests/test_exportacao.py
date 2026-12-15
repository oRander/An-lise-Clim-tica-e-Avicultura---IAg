"""Testes de geração e formatação dos CSVs exportados (UTF-8 BOM, ';', ',')."""

from __future__ import annotations

import pandas as pd

from src.exportacao import (
    exportar_comparacao_municipios_csv,
    exportar_efetivo_avicola_csv,
    exportar_episodios_csv,
    exportar_serie_climatica_csv,
    exportar_simulacao_csv,
)


def test_csv_serie_climatica_bom_separador_decimal_e_metadados() -> None:
    df_mensal = pd.DataFrame(
        {
            "ano": [2024],
            "mes": [1],
            "mes_ano_label": ["01/2024"],
            "horas_observadas": [744],
            "temp_media_c": [25.432],
            "temp_max_c": [36.75],
            "umidade_media_pct": [68.12],
            "thi_medio": [24.55],
            "thi_maximo": [31.20],
            "horas_criticas": [15],
            "intensidade_c_h": [12.34],
        }
    )
    conteudo = exportar_serie_climatica_csv(
        df_mensal,
        municipio="Santa Helena",
        ano_inicial=2024,
        ano_final=2024,
        limiar=32.0,
    )
    assert conteudo.startswith(b"\xef\xbb\xbf")
    texto = conteudo.decode("utf-8-sig")
    linhas = texto.strip().splitlines()
    assert len(linhas) == 2
    cabecalho = linhas[0].split(";")
    assert {"municipio", "periodo", "limiar_c", "unidade"}.issubset(set(cabecalho))
    assert "Santa Helena;2024-2024;32;" in linhas[1]
    assert "25,43;" in linhas[1]
    assert "12,34" in linhas[1]


def test_csv_episodios_vazio_e_preenchido() -> None:
    vazio = exportar_episodios_csv(
        pd.DataFrame(),
        municipio="Mercedes",
        ano_inicial=2019,
        ano_final=2020,
        limiar=35.5,
    )
    assert vazio.startswith(b"\xef\xbb\xbf")
    assert "municipio;periodo;limiar_c;unidade" in vazio.decode("utf-8-sig")

    df_ep = pd.DataFrame(
        {
            "municipio": ["Mercedes"],
            "uf": ["PR"],
            "inicio": pd.to_datetime(["2020-01-10 13:00:00"]),
            "fim": pd.to_datetime(["2020-01-10 15:00:00"]),
            "duracao_horas": [3],
            "intensidade_c_h": [4.25],
            "ano_inicio": [2020],
        }
    )
    preenchido = exportar_episodios_csv(
        df_ep,
        municipio="Mercedes",
        ano_inicial=2019,
        ano_final=2020,
        limiar=32.5,
    ).decode("utf-8-sig")
    assert "Mercedes;2019-2020;32,5;" in preenchido
    assert ";3;4,25;2020" in preenchido


def test_demais_exportacoes_utf8_bom_e_metadados() -> None:
    df_comp = pd.DataFrame(
        {
            "municipio": ["Mundo Novo"],
            "uf": ["MS"],
            "temp_media_c": [24.1],
            "temp_max_c": [39.5],
            "umidade_media_pct": [65.4],
            "thi_medio": [23.2],
            "thi_maximo": [32.8],
            "horas_criticas": [120],
            "episodios": [18],
            "intensidade_c_h": [210.5],
        }
    )
    csv_comp = exportar_comparacao_municipios_csv(
        df_comp,
        municipio_referencia="Guaíra",
        ano_inicial=2019,
        ano_final=2025,
        limiar=32.0,
    )
    assert csv_comp.startswith(b"\xef\xbb\xbf")
    assert "Guaíra;2019-2025;32;" in csv_comp.decode("utf-8-sig")

    df_ef = pd.DataFrame(
        {
            "codigo_ibge": [4115804],
            "municipio": ["Medianeira"],
            "uf": ["PR"],
            "ano": [2020],
            "efetivo_galinaceos": [1250000],
            "variacao_pct_calculada": [5.25],
        }
    )
    csv_ef = exportar_efetivo_avicola_csv(
        df_ef,
        municipio="Medianeira",
        ano_inicial=2019,
        ano_final=2025,
        limiar=32.0,
    )
    assert csv_ef.startswith(b"\xef\xbb\xbf")
    assert "1250,0;5,25" in csv_ef.decode("utf-8-sig")

    csv_sim = exportar_simulacao_csv(
        [
            {
                "cenario": "Cenário A",
                "temperatura_c": 28.0,
                "umidade_pct": 60.0,
                "pressao_hpa": 985.0,
                "tw_c": 22.14,
                "thi": 27.12,
            }
        ],
        municipio="Medianeira",
        ano_inicial=2019,
        ano_final=2025,
        limiar=32.0,
    )
    assert csv_sim.startswith(b"\xef\xbb\xbf")
    assert "Cenário A;28,0;60,0;985,0;22,14;27,12" in csv_sim.decode("utf-8-sig")
