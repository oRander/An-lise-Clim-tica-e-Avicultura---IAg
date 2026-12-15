"""Testes unitários das fórmulas climáticas, episódios, variação e simulador."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from src.calculos import (
    calcular_bulbo_umido_stull,
    calcular_comparacao_municipios,
    calcular_kpis_climaticos,
    calcular_serie_mensal,
    calcular_thi,
    calcular_variacao_anual_efetivo,
    identificar_episodios,
    validar_entradas_simulador,
)


def test_stull_e_thi_valores_padrao() -> None:
    t = 30.0
    ur = 70.0
    tw_esperado = (
        t * math.atan(0.151977 * math.sqrt(ur + 8.313659))
        + math.atan(t + ur)
        - math.atan(ur - 1.676331)
        + 0.00391838 * (ur ** 1.5) * math.atan(0.023101 * ur)
        - 4.686035
    )
    tw, thi = calcular_thi(t, ur)
    assert math.isclose(tw, tw_esperado, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(thi, 0.85 * t + 0.15 * tw_esperado, rel_tol=1e-12, abs_tol=1e-12)


def test_stull_e_thi_ur_100() -> None:
    tw, thi = calcular_thi(28.4, 100.0)
    assert tw == 28.4
    assert math.isclose(thi, 28.4, rel_tol=1e-12, abs_tol=1e-12)


def test_stull_ur_invalida_lanca_erro() -> None:
    with pytest.raises(ValueError):
        calcular_bulbo_umido_stull(25.0, -0.1)
    with pytest.raises(ValueError):
        calcular_bulbo_umido_stull(25.0, 100.1)


def test_horas_criticas_inclusivo_maior_ou_igual() -> None:
    df = pd.DataFrame(
        {
            "municipio": ["Medianeira"] * 4,
            "uf": ["PR"] * 4,
            "data_hora": pd.date_range("2022-01-01 12:00", periods=4, freq="1h"),
            "ano": [2022] * 4,
            "mes": [1] * 4,
            "temperatura_c": [31.99, 32.0, 32.5, 33.0],
            "umidade_pct": [50, 50, 50, 50],
            "thi_continuo": [28.0, 28.5, 29.0, 29.5],
        }
    )
    kpis = calcular_kpis_climaticos(df, limiar=32.0)
    assert kpis["horas_criticas"] == 3
    assert math.isclose(kpis["intensidade_c_h"], 0.0 + 0.5 + 1.0, rel_tol=1e-12)

    mensal = calcular_serie_mensal(df, limiar=32.0)
    assert int(mensal.loc[0, "horas_criticas"]) == 3


def test_episodios_consecutivos_lacuna_municipios_limiar_intensidade() -> None:
    # Município A:
    # - 12:00 (32.0), 13:00 (33.5) -> episódio 1 (duração 2, intensidade 1.5)
    # - 14:00 (31.0) -> não crítica, encerra episódio 1
    # - 15:00 (34.0) -> episódio 2 (duração 1, intensidade 2.0)
    # - lacuna às 16:00 (sem registro!)
    # - 17:00 (35.0) -> episódio 3 (duração 1, intensidade 3.0; lacuna interrompe)
    # Município B:
    # - 18:00 (36.0) -> episódio 4 (município diferente, nunca une com A mesmo se 17:00->18:00)
    df = pd.DataFrame(
        {
            "municipio": ["Foz do Iguaçu"] * 5 + ["Missal"],
            "uf": ["PR"] * 6,
            "data_hora": pd.to_datetime(
                [
                    "2023-02-01 12:00:00",
                    "2023-02-01 13:00:00",
                    "2023-02-01 14:00:00",
                    "2023-02-01 15:00:00",
                    "2023-02-01 17:00:00",
                    "2023-02-01 18:00:00",
                ]
            ),
            "temperatura_c": [32.0, 33.5, 31.0, 34.0, 35.0, 36.0],
        }
    )

    ep32 = identificar_episodios(df, limiar=32.0)
    assert len(ep32) == 4
    assert list(ep32["municipio"]) == [
        "Foz do Iguaçu",
        "Foz do Iguaçu",
        "Foz do Iguaçu",
        "Missal",
    ]
    assert list(ep32["duracao_horas"]) == [2, 1, 1, 1]
    assert np.allclose(ep32["intensidade_c_h"], [1.5, 2.0, 3.0, 4.0])

    # Alterando limiar para 34.0: restam apenas 15:00 (0.0), 17:00 (1.0) e 18:00 (2.0)
    ep34 = identificar_episodios(df, limiar=34.0)
    assert len(ep34) == 3
    assert list(ep34["duracao_horas"]) == [1, 1, 1]
    assert np.allclose(ep34["intensidade_c_h"], [0.0, 1.0, 2.0])


def test_variacao_percentual_efetivo_ausente_e_zero() -> None:
    df = pd.DataFrame(
        {
            "codigo_ibge": [1, 1, 1, 1, 1, 2, 2],
            "municipio": ["Mun A"] * 5 + ["Mun B"] * 2,
            "uf": ["PR"] * 7,
            "ano": [2019, 2020, 2021, 2023, 2024, 2019, 2020],
            "efetivo_galinaceos": [100, 125, 0, 50, 75, 200, 150],
        }
    )
    res = calcular_variacao_anual_efetivo(df)
    mun_a = res[res["municipio"] == "Mun A"].reset_index(drop=True)
    mun_b = res[res["municipio"] == "Mun B"].reset_index(drop=True)

    # 2019: primeiro ano -> NaN
    assert pd.isna(mun_a.loc[0, "variacao_pct_calculada"])
    # 2020: (125/100 - 1)*100 = 25.0
    assert math.isclose(mun_a.loc[1, "variacao_pct_calculada"], 25.0)
    # 2021: (0/125 - 1)*100 = -100.0
    assert math.isclose(mun_a.loc[2, "variacao_pct_calculada"], -100.0)
    # 2023: ano anterior (2022) ausente -> NaN (além de 2021 ser 0)
    assert pd.isna(mun_a.loc[3, "variacao_pct_calculada"])
    # 2024: (75/50 - 1)*100 = 50.0
    assert math.isclose(mun_a.loc[4, "variacao_pct_calculada"], 50.0)

    # Testar explicitamente ano anterior == 0 em anos consecutivos
    df_zero = pd.DataFrame(
        {
            "codigo_ibge": [1, 1],
            "municipio": ["Mun Z", "Mun Z"],
            "uf": ["PR", "PR"],
            "ano": [2020, 2021],
            "efetivo_galinaceos": [0, 100],
        }
    )
    res_zero = calcular_variacao_anual_efetivo(df_zero)
    assert pd.isna(res_zero.loc[0, "variacao_pct_calculada"])
    assert pd.isna(res_zero.loc[1, "variacao_pct_calculada"])

    # Mun B isolado do Mun A
    assert pd.isna(mun_b.loc[0, "variacao_pct_calculada"])
    assert math.isclose(mun_b.loc[1, "variacao_pct_calculada"], -25.0)


def test_validacao_simulador() -> None:
    ok = validar_entradas_simulador(25.0, 60.0)
    assert ok.valido is True
    assert ok.erros == []
    assert ok.avisos == []

    limite_100 = validar_entradas_simulador(30.0, 100.0)
    assert limite_100.valido is True
    assert limite_100.erros == []
    assert limite_100.avisos == []

    fora_ur = validar_entradas_simulador(25.0, 105.0)
    assert fora_ur.valido is False
    assert len(fora_ur.erros) == 1

    fora_faixa_stull = validar_entradas_simulador(52.0, 3.0)
    assert fora_faixa_stull.valido is True
    assert len(fora_faixa_stull.avisos) == 2


def test_comparacao_municipios_agrega_corretamente() -> None:
    df = pd.DataFrame(
        {
            "municipio": ["Guaíra", "Guaíra", "Terra Roxa", "Terra Roxa"],
            "uf": ["PR", "PR", "PR", "PR"],
            "data_hora": pd.to_datetime(
                [
                    "2021-01-01 12:00",
                    "2021-01-01 13:00",
                    "2021-01-01 12:00",
                    "2021-01-01 13:00",
                ]
            ),
            "temperatura_c": [33.0, 34.0, 30.0, 31.0],
            "umidade_pct": [50, 60, 70, 80],
            "thi_continuo": [29.0, 30.0, 27.0, 28.0],
        }
    )
    comp = calcular_comparacao_municipios(df, limiar=32.0)
    assert len(comp) == 2
    g = comp[comp["municipio"] == "Guaíra"].iloc[0]
    t = comp[comp["municipio"] == "Terra Roxa"].iloc[0]
    assert g["horas_criticas"] == 2
    assert g["episodios"] == 1
    assert t["horas_criticas"] == 0
    assert t["episodios"] == 0
