"""Funções puras de cálculo climático, episódios, variação pecuária e formatação."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd


COLUNAS_EPISODIOS: list[str] = [
    "municipio",
    "uf",
    "inicio",
    "fim",
    "duracao_horas",
    "intensidade_c_h",
    "ano_inicio",
]


@dataclass(frozen=True)
class ValidacaoSimulador:
    """Resultado da validação das entradas do simulador térmico."""

    valido: bool
    erros: list[str]
    avisos: list[str]


def formatar_numero_br(valor: float | int | None, casas: int = 2) -> str:
    """Formata número no padrão brasileiro (ponto de milhar, vírgula decimal)."""
    if valor is None or pd.isna(valor):
        return "—"
    num = float(valor)
    if abs(num) < 10 ** (-(casas + 1)):
        num = 0.0
    texto = f"{num:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_inteiro_br(valor: int | float | None) -> str:
    """Formata inteiro no padrão brasileiro com ponto como separador de milhar."""
    if valor is None or pd.isna(valor):
        return "—"
    return f"{int(round(float(valor))):,}".replace(",", ".")


def formatar_limiar_br(limiar: float) -> str:
    """Formata o limiar de temperatura sem casas decimais quando inteiro."""
    if abs(limiar - round(limiar)) < 1e-9:
        return formatar_inteiro_br(int(round(limiar)))
    return formatar_numero_br(limiar, casas=1)


def calcular_bulbo_umido_stull(temperatura_c: float, umidade_pct: float) -> float:
    """Calcula a temperatura de bulbo úmido (Tw) pela equação de Stull (2011).

    Para umidade relativa igual a 100%, retorna exatamente a temperatura do ar.
    Lança ValueError se a umidade estiver fora do intervalo [0, 100].
    """
    t = float(temperatura_c)
    ur = float(umidade_pct)
    if math.isnan(t) or math.isnan(ur):
        raise ValueError("Temperatura e umidade relativa devem ser números válidos.")
    if ur < 0.0 or ur > 100.0:
        raise ValueError("Umidade relativa deve estar entre 0% e 100%.")
    if math.isclose(ur, 100.0, rel_tol=0.0, abs_tol=1e-12):
        return t

    tw = (
        t * math.atan(0.151977 * math.sqrt(ur + 8.313659))
        + math.atan(t + ur)
        - math.atan(ur - 1.676331)
        + 0.00391838 * (ur ** 1.5) * math.atan(0.023101 * ur)
        - 4.686035
    )
    return float(tw)


def calcular_thi(temperatura_c: float, umidade_pct: float) -> tuple[float, float]:
    """Calcula (Tw, THI) utilizando Stull (2011) e Tao & Xin (2003).

    THI = 0,85 * Tbs + 0,15 * Tbu (componente térmica, sem velocidade do ar).
    """
    tw = calcular_bulbo_umido_stull(temperatura_c, umidade_pct)
    thi = 0.85 * float(temperatura_c) + 0.15 * tw
    return float(tw), float(thi)


def validar_entradas_simulador(
    temperatura_c: float,
    umidade_pct: float,
) -> ValidacaoSimulador:
    """Valida entradas do simulador e sinaliza avisos da faixa de Stull (2011)."""
    erros: list[str] = []
    avisos: list[str] = []

    if umidade_pct < 0.0 or umidade_pct > 100.0:
        erros.append("A umidade relativa deve estar entre 0% e 100%.")

    if temperatura_c < -20.0 or temperatura_c > 50.0:
        avisos.append(
            "Temperatura fora da faixa de validade de Stull (2011): −20 °C a 50 °C."
        )

    if 0.0 <= umidade_pct < 5.0 or (99.0 < umidade_pct < 100.0):
        avisos.append(
            "Umidade relativa fora da faixa padrão de Stull (2011): 5% a 99% "
            "(100% é tratado como caso limite Tw = T)."
        )

    return ValidacaoSimulador(
        valido=len(erros) == 0,
        erros=erros,
        avisos=avisos,
    )


def filtrar_recorte_horario(
    df_horario: pd.DataFrame,
    ano_inicial: int,
    ano_final: int,
    municipio: str | None = None,
) -> pd.DataFrame:
    """Filtra o DataFrame horário por intervalo de anos e, opcionalmente, município."""
    mask = (df_horario["ano"] >= int(ano_inicial)) & (df_horario["ano"] <= int(ano_final))
    if municipio is not None:
        mask = mask & (df_horario["municipio"].astype(str) == str(municipio))
    return df_horario.loc[mask]


def calcular_kpis_climaticos(df_recorte: pd.DataFrame, limiar: float) -> dict[str, float | int]:
    """Calcula os 4 KPIs climáticos principais a partir do recorte horário."""
    if df_recorte.empty:
        return {
            "temp_media_c": float("nan"),
            "temp_max_c": float("nan"),
            "umidade_media_pct": float("nan"),
            "thi_medio": float("nan"),
            "thi_maximo": float("nan"),
            "horas_criticas": 0,
            "intensidade_c_h": 0.0,
        }

    temps = df_recorte["temperatura_c"].to_numpy(dtype=np.float64)
    crit = temps >= float(limiar)
    intensidade = float(np.sum(np.where(crit, temps - float(limiar), 0.0)))

    return {
        "temp_media_c": float(df_recorte["temperatura_c"].mean()),
        "temp_max_c": float(df_recorte["temperatura_c"].max()),
        "umidade_media_pct": float(df_recorte["umidade_pct"].mean()),
        "thi_medio": float(df_recorte["thi_continuo"].mean()),
        "thi_maximo": float(df_recorte["thi_continuo"].max()),
        "horas_criticas": int(np.sum(crit)),
        "intensidade_c_h": intensidade,
    }


def calcular_serie_mensal(df_recorte: pd.DataFrame, limiar: float) -> pd.DataFrame:
    """Agrega a série horária de um município em base mensal conforme o limiar."""
    colunas_saida = [
        "ano",
        "mes",
        "data_mes",
        "mes_ano_label",
        "horas_observadas",
        "temp_media_c",
        "temp_max_c",
        "umidade_media_pct",
        "thi_medio",
        "thi_maximo",
        "horas_criticas",
        "intensidade_c_h",
    ]
    if df_recorte.empty:
        return pd.DataFrame(columns=colunas_saida)

    temp = df_recorte["temperatura_c"].to_numpy(dtype=np.float64)
    crit = temp >= float(limiar)
    excesso = np.where(crit, temp - float(limiar), 0.0)

    aux = pd.DataFrame(
        {
            "ano": df_recorte["ano"].to_numpy(dtype=np.int16),
            "mes": df_recorte["mes"].to_numpy(dtype=np.int8),
            "temperatura_c": temp,
            "umidade_pct": df_recorte["umidade_pct"].to_numpy(dtype=np.float64),
            "thi_continuo": df_recorte["thi_continuo"].to_numpy(dtype=np.float64),
            "hora_critica": crit.astype(np.int32),
            "intensidade": excesso,
        }
    )

    mensal = (
        aux.groupby(["ano", "mes"], as_index=False, sort=True)
        .agg(
            horas_observadas=("temperatura_c", "count"),
            temp_media_c=("temperatura_c", "mean"),
            temp_max_c=("temperatura_c", "max"),
            umidade_media_pct=("umidade_pct", "mean"),
            thi_medio=("thi_continuo", "mean"),
            thi_maximo=("thi_continuo", "max"),
            horas_criticas=("hora_critica", "sum"),
            intensidade_c_h=("intensidade", "sum"),
        )
    )
    mensal["data_mes"] = pd.to_datetime(
        mensal["ano"].astype(str) + "-" + mensal["mes"].astype(str).str.zfill(2) + "-01"
    )
    mensal["mes_ano_label"] = (
        mensal["mes"].astype(str).str.zfill(2) + "/" + mensal["ano"].astype(str)
    )
    return mensal[colunas_saida]


def identificar_episodios(df_recorte: pd.DataFrame, limiar: float) -> pd.DataFrame:
    """Identifica episódios de calor consecutivos (1 h) por município.

    Regras:
    - Hora crítica quando temperatura_c >= limiar (inclusivo).
    - Registros ordenados cronologicamente dentro de cada município.
    - Episódio é interrompido por hora não crítica, lacuna temporal (!= 1 h) ou troca de município.
    - Episódios que cruzam as bordas do recorte já entram cortados pelo filtro do período.
    """
    if df_recorte.empty:
        return pd.DataFrame(columns=COLUNAS_EPISODIOS)

    mask_crit = df_recorte["temperatura_c"] >= float(limiar)
    if not bool(mask_crit.any()):
        return pd.DataFrame(columns=COLUNAS_EPISODIOS)

    crit = df_recorte.loc[
        mask_crit, ["municipio", "uf", "data_hora", "temperatura_c"]
    ].copy()
    crit["municipio_str"] = crit["municipio"].astype(str)
    crit["uf_str"] = crit["uf"].astype(str)
    crit["data_hora"] = pd.to_datetime(crit["data_hora"])
    crit = crit.sort_values(["municipio_str", "data_hora"], kind="mergesort")

    mesmo_municipio = crit["municipio_str"] == crit["municipio_str"].shift(1)
    passo_1h = (crit["data_hora"] - crit["data_hora"].shift(1)) == pd.Timedelta(hours=1)
    novo_episodio = ~(mesmo_municipio & passo_1h)
    crit["ep_id"] = novo_episodio.cumsum()
    crit["excesso"] = crit["temperatura_c"].astype(np.float64) - float(limiar)

    episodios = (
        crit.groupby("ep_id", sort=False, as_index=False)
        .agg(
            municipio=("municipio_str", "first"),
            uf=("uf_str", "first"),
            inicio=("data_hora", "first"),
            fim=("data_hora", "last"),
            duracao_horas=("data_hora", "count"),
            intensidade_c_h=("excesso", "sum"),
        )
    )
    episodios["ano_inicio"] = episodios["inicio"].dt.year.astype(int)
    episodios["duracao_horas"] = episodios["duracao_horas"].astype(int)
    episodios["intensidade_c_h"] = episodios["intensidade_c_h"].astype(np.float64)
    episodios = episodios[COLUNAS_EPISODIOS].sort_values(
        ["municipio", "inicio"], kind="mergesort"
    ).reset_index(drop=True)
    return episodios


def resumir_episodios(df_episodios: pd.DataFrame) -> dict[str, float | int]:
    """Calcula os 4 KPIs resumo dos episódios de calor."""
    if df_episodios.empty:
        return {
            "num_episodios": 0,
            "duracao_media_h": 0.0,
            "duracao_maxima_h": 0,
            "intensidade_acumulada_c_h": 0.0,
        }
    return {
        "num_episodios": int(len(df_episodios)),
        "duracao_media_h": float(df_episodios["duracao_horas"].mean()),
        "duracao_maxima_h": int(df_episodios["duracao_horas"].max()),
        "intensidade_acumulada_c_h": float(df_episodios["intensidade_c_h"].sum()),
    }


def calcular_comparacao_municipios(
    df_recorte_todos: pd.DataFrame,
    limiar: float,
) -> pd.DataFrame:
    """Calcula a tabela comparativa dos 16 municípios para o período e limiar."""
    colunas = [
        "municipio",
        "uf",
        "temp_media_c",
        "temp_max_c",
        "umidade_media_pct",
        "thi_medio",
        "thi_maximo",
        "horas_criticas",
        "episodios",
        "intensidade_c_h",
    ]
    if df_recorte_todos.empty:
        return pd.DataFrame(columns=colunas)

    temps = df_recorte_todos["temperatura_c"].to_numpy(dtype=np.float64)
    crit = temps >= float(limiar)
    excesso = np.where(crit, temps - float(limiar), 0.0)

    aux = pd.DataFrame(
        {
            "municipio": df_recorte_todos["municipio"].astype(str),
            "uf": df_recorte_todos["uf"].astype(str),
            "temperatura_c": temps,
            "umidade_pct": df_recorte_todos["umidade_pct"].to_numpy(dtype=np.float64),
            "thi_continuo": df_recorte_todos["thi_continuo"].to_numpy(dtype=np.float64),
            "hora_critica": crit.astype(np.int32),
            "intensidade": excesso,
        }
    )

    resumo = (
        aux.groupby(["municipio", "uf"], as_index=False, sort=True)
        .agg(
            temp_media_c=("temperatura_c", "mean"),
            temp_max_c=("temperatura_c", "max"),
            umidade_media_pct=("umidade_pct", "mean"),
            thi_medio=("thi_continuo", "mean"),
            thi_maximo=("thi_continuo", "max"),
            horas_criticas=("hora_critica", "sum"),
            intensidade_c_h=("intensidade", "sum"),
        )
    )

    episodios_todos = identificar_episodios(df_recorte_todos, limiar=limiar)
    if episodios_todos.empty:
        contagem_ep = pd.DataFrame({"municipio": pd.Series(dtype=str), "episodios": pd.Series(dtype=int)})
    else:
        contagem_ep = (
            episodios_todos.groupby("municipio", as_index=False)
            .agg(episodios=("inicio", "count"))
        )

    tabela = resumo.merge(contagem_ep, on="municipio", how="left")
    tabela["episodios"] = tabela["episodios"].fillna(0).astype(int)
    tabela["horas_criticas"] = tabela["horas_criticas"].astype(int)
    return tabela[colunas].sort_values("municipio").reset_index(drop=True)


def calcular_variacao_anual_efetivo(df_efetivo: pd.DataFrame) -> pd.DataFrame:
    """Calcula variação percentual anual do efetivo de galináceos por município.

    Regras:
    - Ordenado por (municipio, ano).
    - Nulo (NaN) no primeiro ano de cada município, se o ano anterior estiver ausente
      (lacuna ou NaN) ou se o efetivo anterior for zero (evita divisão por zero).
    """
    if df_efetivo.empty:
        out = df_efetivo.copy()
        out["variacao_pct_calculada"] = pd.Series(dtype=np.float64)
        return out

    df = df_efetivo.copy()
    df["municipio"] = df["municipio"].astype(str)
    df["ano"] = df["ano"].astype(int)
    df = df.sort_values(["municipio", "ano"], kind="mergesort").reset_index(drop=True)

    ano_anterior = df.groupby("municipio")["ano"].shift(1)
    efetivo_anterior = df.groupby("municipio")["efetivo_galinaceos"].shift(1).astype(np.float64)
    efetivo_atual = df["efetivo_galinaceos"].astype(np.float64)

    condicao_valida = (
        (ano_anterior == (df["ano"] - 1))
        & efetivo_anterior.notna()
        & efetivo_atual.notna()
        & (efetivo_anterior != 0.0)
    )

    variacao = np.where(
        condicao_valida,
        (efetivo_atual / efetivo_anterior - 1.0) * 100.0,
        np.nan,
    )
    df["variacao_pct_calculada"] = variacao.astype(np.float64)
    return df


def calcular_serie_anual_clima_municipio(
    df_recorte_municipio: pd.DataFrame,
    limiar: float,
) -> pd.DataFrame:
    """Agrega indicadores climáticos anuais para comparação visual com o efetivo avícola."""
    colunas = [
        "ano",
        "temp_media_c",
        "temp_max_c",
        "umidade_media_pct",
        "thi_medio",
        "horas_criticas",
    ]
    if df_recorte_municipio.empty:
        return pd.DataFrame(columns=colunas)

    temps = df_recorte_municipio["temperatura_c"].to_numpy(dtype=np.float64)
    crit = (temps >= float(limiar)).astype(np.int32)

    aux = pd.DataFrame(
        {
            "ano": df_recorte_municipio["ano"].to_numpy(dtype=int),
            "temperatura_c": temps,
            "umidade_pct": df_recorte_municipio["umidade_pct"].to_numpy(dtype=np.float64),
            "thi_continuo": df_recorte_municipio["thi_continuo"].to_numpy(dtype=np.float64),
            "hora_critica": crit,
        }
    )
    anual = (
        aux.groupby("ano", as_index=False, sort=True)
        .agg(
            temp_media_c=("temperatura_c", "mean"),
            temp_max_c=("temperatura_c", "max"),
            umidade_media_pct=("umidade_pct", "mean"),
            thi_medio=("thi_continuo", "mean"),
            horas_criticas=("hora_critica", "sum"),
        )
    )
    anual["horas_criticas"] = anual["horas_criticas"].astype(int)
    return anual[colunas]
