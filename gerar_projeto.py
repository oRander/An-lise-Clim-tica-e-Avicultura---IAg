"""Gerador completo do projeto web de Análise Climática e Avicultura (Lago de Itaipu).

Executa usando apenas a biblioteca padrão do Python, cria a estrutura de diretórios
e grava todos os módulos, testes, configurações e documentação sem sobrescrever
arquivos de dados existentes em `data/` ou `data_app/`.
"""

from __future__ import annotations

from pathlib import Path


ARQUIVOS_TEXTO: dict[str, str] = {}

ARQUIVOS_TEXTO[".gitignore"] = """# Ambientes virtuais e cache Python
.venv/
venv/
env/
__pycache__/
*.py[cod]
*$py.class
.pytest_cache/
.mypy_cache/
.ruff_cache/

# Arquivos brutos grandes de entrada (não versionar CSVs originais > 100 MB)
data/*.csv
data/*.json

# Manter README da pasta data e toda a pasta data_app (formato compactado do app)
!data/README.md
!data_app/
!data_app/**

# Arquivos locais de SO/IDE
.DS_Store
Thumbs.db
.vscode/
.idea/
"""

ARQUIVOS_TEXTO[".streamlit/config.toml"] = """[theme]
base = "light"
primaryColor = "#164E3D"
backgroundColor = "#F4F6F8"
secondaryBackgroundColor = "#FFFFFF"
textColor = "#1F2937"
font = "sans serif"

[server]
headless = true

[browser]
gatherUsageStats = false
"""

ARQUIVOS_TEXTO["requirements.txt"] = """streamlit>=1.49.0,<2.0.0
pandas>=2.2.3,<3.0.0
numpy>=2.1.0,<3.0.0
plotly>=5.24.0,<7.0.0
pytest>=8.3.0,<10.0.0
"""

ARQUIVOS_TEXTO["src/__init__.py"] = """\"\"\"Pacote de lógica de negócio, carregamento, gráficos e exportação.\"\"\"
"""

ARQUIVOS_TEXTO["src/constantes.py"] = """\"\"\"Constantes institucionais, municípios, células ERA5 e tokens visuais.\"\"\"

from __future__ import annotations

ANO_MINIMO: int = 2019
ANO_MAXIMO: int = 2025
ANOS_DISPONIVEIS: list[int] = list(range(ANO_MINIMO, ANO_MAXIMO + 1))

LIMIAR_PADRAO_C: float = 32.0

MUNICIPIOS: tuple[str, ...] = (
    "Diamante D'Oeste",
    "Entre Rios do Oeste",
    "Foz do Iguaçu",
    "Guaíra",
    "Itaipulândia",
    "Marechal Cândido Rondon",
    "Medianeira",
    "Mercedes",
    "Missal",
    "Mundo Novo",
    "Pato Bragado",
    "Santa Helena",
    "Santa Terezinha de Itaipu",
    "São José das Palmeiras",
    "São Miguel do Iguaçu",
    "Terra Roxa",
)

CELULAS_ERA5_COMPARTILHADAS: tuple[tuple[str, ...], ...] = (
    ("Foz do Iguaçu", "Santa Terezinha de Itaipu"),
    ("Itaipulândia", "São Miguel do Iguaçu"),
    ("Entre Rios do Oeste", "Pato Bragado", "Santa Helena"),
    ("Guaíra", "Mundo Novo"),
)

COR_FUNDO_PAGINA: str = "#F4F6F8"
COR_FUNDO_CARTAO: str = "#FFFFFF"
COR_VERDE_INSTITUCIONAL: str = "#164E3D"
COR_TEXTO_ESCURO: str = "#1F2937"
COR_TEXTO_SECUNDARIO: str = "#64748B"
COR_ROTULO_CAMPO: str = "#4C5664"
COR_BORDA: str = "#E2E8F0"

COR_TEMPERATURA: str = "#D97706"
COR_UMIDADE: str = "#2563EB"
COR_THI: str = "#164E3D"
COR_CRITICO: str = "#DC2626"

INDICADORES_COMPARACAO: tuple[str, ...] = (
    "Temperatura média",
    "Umidade relativa média",
    "THI médio",
    "Horas ≥ limiar",
)

INDICADORES_ANUAIS_AVICULTURA: tuple[str, ...] = (
    "Temperatura média (°C)",
    "Temperatura máxima (°C)",
    "Umidade relativa média (%)",
    "THI médio",
    "Horas ≥ limiar (h)",
)

FORMULA_THI_TEXTO: str = (
    "THI = 0,85 × T + 0,15 × Tw, em que Tw é a temperatura de bulbo úmido "
    "estimada pela aproximação de Stull (2011). Faixas válidas: temperatura de "
    "−20 °C a 50 °C e umidade relativa de 5% a 99% (100% é tratado como Tw = T)."
)

REFERENCIAS_THI_TEXTO: str = (
    "Referências: Tao & Xin (2003), componente térmica sem velocidade do ar; "
    "Stull (2011), estimativa de bulbo úmido. Não constitui diagnóstico clínico de estresse das aves."
)
"""

ARQUIVOS_TEXTO["src/calculos.py"] = """\"\"\"Funções puras de cálculo climático, episódios, variação pecuária e formatação.\"\"\"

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
    \"\"\"Resultado da validação das entradas do simulador térmico.\"\"\"

    valido: bool
    erros: list[str]
    avisos: list[str]


def formatar_numero_br(valor: float | int | None, casas: int = 2) -> str:
    \"\"\"Formata número no padrão brasileiro (ponto de milhar, vírgula decimal).\"\"\"
    if valor is None or pd.isna(valor):
        return "—"
    num = float(valor)
    if abs(num) < 10 ** (-(casas + 1)):
        num = 0.0
    texto = f"{num:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_inteiro_br(valor: int | float | None) -> str:
    \"\"\"Formata inteiro no padrão brasileiro com ponto como separador de milhar.\"\"\"
    if valor is None or pd.isna(valor):
        return "—"
    return f"{int(round(float(valor))):,}".replace(",", ".")


def formatar_limiar_br(limiar: float) -> str:
    \"\"\"Formata o limiar de temperatura sem casas decimais quando inteiro.\"\"\"
    if abs(limiar - round(limiar)) < 1e-9:
        return formatar_inteiro_br(int(round(limiar)))
    return formatar_numero_br(limiar, casas=1)


def calcular_bulbo_umido_stull(temperatura_c: float, umidade_pct: float) -> float:
    \"\"\"Calcula a temperatura de bulbo úmido (Tw) pela equação de Stull (2011).

    Para umidade relativa igual a 100%, retorna exatamente a temperatura do ar.
    Lança ValueError se a umidade estiver fora do intervalo [0, 100].
    \"\"\"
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
    \"\"\"Calcula (Tw, THI) utilizando Stull (2011) e Tao & Xin (2003).

    THI = 0,85 * Tbs + 0,15 * Tbu (componente térmica, sem velocidade do ar).
    \"\"\"
    tw = calcular_bulbo_umido_stull(temperatura_c, umidade_pct)
    thi = 0.85 * float(temperatura_c) + 0.15 * tw
    return float(tw), float(thi)


def validar_entradas_simulador(
    temperatura_c: float,
    umidade_pct: float,
) -> ValidacaoSimulador:
    \"\"\"Valida entradas do simulador e sinaliza avisos da faixa de Stull (2011).\"\"\"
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
    \"\"\"Filtra o DataFrame horário por intervalo de anos e, opcionalmente, município.\"\"\"
    mask = (df_horario["ano"] >= int(ano_inicial)) & (df_horario["ano"] <= int(ano_final))
    if municipio is not None:
        mask = mask & (df_horario["municipio"].astype(str) == str(municipio))
    return df_horario.loc[mask]


def calcular_kpis_climaticos(df_recorte: pd.DataFrame, limiar: float) -> dict[str, float | int]:
    \"\"\"Calcula os 4 KPIs climáticos principais a partir do recorte horário.\"\"\"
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
    \"\"\"Agrega a série horária de um município em base mensal conforme o limiar.\"\"\"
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
    \"\"\"Identifica episódios de calor consecutivos (1 h) por município.

    Regras:
    - Hora crítica quando temperatura_c >= limiar (inclusivo).
    - Registros ordenados cronologicamente dentro de cada município.
    - Episódio é interrompido por hora não crítica, lacuna temporal (!= 1 h) ou troca de município.
    - Episódios que cruzam as bordas do recorte já entram cortados pelo filtro do período.
    \"\"\"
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
    \"\"\"Calcula os 4 KPIs resumo dos episódios de calor.\"\"\"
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
    \"\"\"Calcula a tabela comparativa dos 16 municípios para o período e limiar.\"\"\"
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
    \"\"\"Calcula variação percentual anual do efetivo de galináceos por município.

    Regras:
    - Ordenado por (municipio, ano).
    - Nulo (NaN) no primeiro ano de cada município, se o ano anterior estiver ausente
      (lacuna ou NaN) ou se o efetivo anterior for zero (evita divisão por zero).
    \"\"\"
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
    \"\"\"Agrega indicadores climáticos anuais para comparação visual com o efetivo avícola.\"\"\"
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
"""

ARQUIVOS_TEXTO["src/dados.py"] = """\"\"\"Carregamento dos arquivos compactados em data_app/ com dtypes econômicos.\"\"\"

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


class ErroDadosAusentes(FileNotFoundError):
    \"\"\"Erro lançado quando os arquivos preparados em data_app/ não existem.\"\"\"


RAIZ_PROJETO = Path(__file__).resolve().parent.parent
DIRETORIO_DATA_APP = RAIZ_PROJETO / "data_app"

COLUNAS_HORARIAS_NECESSARIAS: list[str] = [
    "municipio",
    "uf",
    "data_hora",
    "temperatura_c",
    "umidade_pct",
    "ano",
    "mes",
    "thi_continuo",
]


def _localizar_arquivos_horarios(diretorio: Path) -> list[Path]:
    arquivo_unico = diretorio / "clima_horario_com_indices.csv.gz"
    if arquivo_unico.exists():
        return [arquivo_unico]

    partes = sorted(diretorio.glob("clima_horario_parte_*.csv.gz"))
    if partes:
        return partes

    raise ErroDadosAusentes(
        f"Base horária preparada não encontrada em '{diretorio}'. "
        "Coloque os CSVs originais em 'data/' e execute 'python preparar_dados.py'."
    )


def carregar_dados_horarios(diretorio: Path = DIRETORIO_DATA_APP) -> pd.DataFrame:
    \"\"\"Lê a base horária compactada mantendo precisão float64 e baixo uso de RAM.\"\"\"
    arquivos = _localizar_arquivos_horarios(diretorio)
    dtypes = {
        "municipio": "string",
        "uf": "string",
        "temperatura_c": "float64",
        "umidade_pct": "int16",
        "ano": "int16",
        "mes": "int8",
        "thi_continuo": "float64",
    }

    frames = [
        pd.read_csv(
            caminho,
            compression="gzip",
            usecols=COLUNAS_HORARIAS_NECESSARIAS,
            dtype=dtypes,
        )
        for caminho in arquivos
    ]
    df = pd.concat(frames, ignore_index=True) if len(frames) > 1 else frames[0]
    df["data_hora"] = pd.to_datetime(df["data_hora"], format="%Y-%m-%d %H:%M:%S")
    df["municipio"] = df["municipio"].astype("category")
    df["uf"] = df["uf"].astype("category")
    return df


def carregar_efetivo_avicola(diretorio: Path = DIRETORIO_DATA_APP) -> pd.DataFrame:
    \"\"\"Carrega a tabela anual do IBGE de efetivo de galináceos.\"\"\"
    caminho = diretorio / "ibge_efetivo_anual.csv.gz"
    if not caminho.exists():
        raise ErroDadosAusentes(
            f"Arquivo '{caminho}' não encontrado. Execute 'python preparar_dados.py'."
        )
    df = pd.read_csv(caminho, compression="gzip")
    df["municipio"] = df["municipio"].astype(str)
    df["uf"] = df["uf"].astype(str)
    df["ano"] = df["ano"].astype(int)
    return df


def carregar_auditoria(diretorio: Path = DIRETORIO_DATA_APP) -> dict[str, Any]:
    \"\"\"Carrega metadados e avisos de auditoria_integracao.json.\"\"\"
    caminho = diretorio / "auditoria_integracao.json"
    if not caminho.exists():
        return {"avisos": []}
    with caminho.open("r", encoding="utf-8") as f:
        conteudo = json.load(f)
    if not isinstance(conteudo, dict):
        return {"avisos": []}
    return conteudo


def extrair_avisos_auditoria(auditoria: dict[str, Any]) -> list[str]:
    \"\"\"Extrai uma lista normalizada de avisos textuais de auditoria_integracao.json.\"\"\"
    bruto = auditoria.get("avisos") or auditoria.get("warnings") or auditoria.get("notas")
    if bruto is None:
        return []
    if isinstance(bruto, str):
        texto = bruto.strip()
        return [texto] if texto else []
    if isinstance(bruto, list):
        saida: list[str] = []
        for item in bruto:
            if isinstance(item, str) and item.strip():
                saida.append(item.strip())
            elif isinstance(item, dict):
                msg = item.get("mensagem") or item.get("descricao") or item.get("aviso")
                if isinstance(msg, str) and msg.strip():
                    saida.append(msg.strip())
                else:
                    saida.append(json.dumps(item, ensure_ascii=False))
        return saida
    if isinstance(bruto, dict):
        return [f"{k}: {v}" for k, v in bruto.items()]
    return []
"""

ARQUIVOS_TEXTO["src/exportacao.py"] = """\"\"\"Geração dos arquivos CSV para download (UTF-8 BOM, ';', vírgula decimal).\"\"\"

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
        lineterminator="\\n",
    )
    return texto_csv.encode("utf-8-sig")


def exportar_serie_climatica_csv(
    df_mensal: pd.DataFrame,
    municipio: str,
    ano_inicial: int,
    ano_final: int,
    limiar: float,
) -> bytes:
    \"\"\"Prepara CSV da série climática mensal com colunas de metadados.\"\"\"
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
    \"\"\"Prepara CSV dos episódios de calor recalculados com metadados.\"\"\"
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
    \"\"\"Prepara CSV comparativo dos 16 municípios com colunas de metadados.\"\"\"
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
    \"\"\"Prepara CSV do efetivo anual de galináceos com colunas de metadados.\"\"\"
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
    \"\"\"Prepara CSV dos cenários simulados de THI com metadados do recorte.\"\"\"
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
"""

ARQUIVOS_TEXTO["src/graficos.py"] = """\"\"\"Construtores dos gráficos Plotly seguindo os tokens visuais institucionais.\"\"\"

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
    \"\"\"Cria gráfico de linha mensal com eixo X MM/AAAA e hover em pt-BR.\"\"\"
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
    \"\"\"Cria gráfico de barras vermelhas para horas mensais >= limiar.\"\"\"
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
    \"\"\"Cria gráfico comparativo mensal de dois municípios (verde vs laranja).\"\"\"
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
    \"\"\"Cria gráfico de linha verde com marcadores brancos de borda verde para efetivo.\"\"\"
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
    \"\"\"Cria gráfico de eixos duplos comparando efetivo anual e indicador climático anual.\"\"\"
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
"""

ARQUIVOS_TEXTO["app.py"] = """\"\"\"Aplicação web Streamlit para análise de clima e efetivo avícola (Lago de Itaipu).\"\"\"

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
    \"\"\"Aplica os tokens visuais idênticos à interface de referência Low-Code.\"\"\"
    st.markdown(
        \"\"\"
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
        \"\"\",
        unsafe_allow_html=True,
    )


def render_kpi_card(rotulo: str, valor: str, rodape: str, cor: str) -> None:
    \"\"\"Renderiza um cartão de KPI com cantos retos e tokens definidos.\"\"\"
    st.markdown(
        f\"\"\"
        <div class="kpi-card">
            <div class="kpi-label">{html.escape(rotulo)}</div>
            <div class="kpi-value" style="color: {cor};">{html.escape(valor)}</div>
            <div class="kpi-footer">{html.escape(rodape)}</div>
        </div>
        \"\"\",
        unsafe_allow_html=True,
    )


def render_secao(titulo: str, descricao: str) -> None:
    \"\"\"Renderiza divisória horizontal, título 18px e frase descritiva 13px.\"\"\"
    st.markdown(
        f\"\"\"
        <hr class="section-divider" />
        <h2 class="section-title">{html.escape(titulo)}</h2>
        <p class="section-desc">{html.escape(descricao)}</p>
        \"\"\",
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
        \"\"\"
        <div class="app-header">
            <h1 class="app-title">Análise Climática e Avicultura</h1>
            <div class="app-subtitle">Municípios lindeiros ao Lago de Itaipu</div>
            <p class="app-desc">Sistema de visualização e análise de indicadores climáticos e do efetivo de galináceos entre 2019 e 2025.</p>
        </div>
        \"\"\",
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
            f\"\"\"
            <div class="info-card-marker"></div>
            <p class="discrete-note">
                <strong>Nota sobre independência espacial (grade ERA5 0,25°):</strong>
                Os 16 municípios correspondem a 11 células de grade ERA5 distintas; portanto, os dados climáticos
                não são independentes entre os seguintes municípios que compartilham a mesma célula:
                {html.escape(grupos_txt)}.
            </p>
            \"\"\",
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
        f\"\"\"
        <hr class="section-divider" />
        <div class="app-footer">
            Fontes dos dados: Open-Meteo (variáveis climáticas) e IBGE (efetivo de galináceos) ·
            Período analisado: 2019–2025 · Abrangência: 16 municípios lindeiros ao Lago de Itaipu
            {avisos_html}
        </div>
        \"\"\",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
"""

ARQUIVOS_TEXTO["preparar_dados.py"] = """\"\"\"Script único de preparação dos dados de `data/` para `data_app/`.

Converte os CSVs originais em arquivos `.csv.gz` abaixo do limite de 100 MB do GitHub
(com divisão automática em partes caso algum arquivo compactado ultrapasse 90 MB),
sem usar Parquet/PyArrow e preservando todos os registros e a precisão numérica.
\"\"\"

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pandas as pd

from src.calculos import identificar_episodios


RAIZ = Path(__file__).resolve().parent
DIR_ENTRADA = RAIZ / "data"
DIR_SAIDA = RAIZ / "data_app"
LIMITE_MB_ARQUIVO = 90.0

ARQUIVOS_CSVS_AUXILIARES = [
    "indicadores_climaticos_mensais.csv",
    "indicadores_climaticos_anuais.csv",
    "episodios_temperatura_exploratorios.csv",
    "ibge_efetivo_anual.csv",
    "base_anual_clima_ibge.csv",
]


def _tamanho_mb(caminho: Path) -> float:
    return caminho.stat().st_size / (1024 * 1024)


def preparar() -> int:
    DIR_SAIDA.mkdir(parents=True, exist_ok=True)

    horario_src = DIR_ENTRADA / "clima_horario_com_indices.csv"
    auditoria_src = DIR_ENTRADA / "auditoria_integracao.json"

    obrigatorios = [horario_src, auditoria_src] + [
        DIR_ENTRADA / nome for nome in ARQUIVOS_CSVS_AUXILIARES
    ]
    faltantes = [str(p) for p in obrigatorios if not p.exists()]
    if faltantes:
        print("ERRO: Arquivos obrigatórios não encontrados em data/:", file=sys.stderr)
        for item in faltantes:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print("1/4 Lendo base horária original (preservando precisão float64)...")
    df_horario = pd.read_csv(
        horario_src,
        dtype={
            "municipio": "string",
            "uf": "string",
            "data_hora": "string",
            "temperatura_c": "float64",
            "umidade_pct": "int64",
            "pressao_hpa": "float64",
            "latitude_consulta": "float64",
            "longitude_consulta": "float64",
            "latitude_grade": "float64",
            "longitude_grade": "float64",
            "modelo": "string",
            "fuso": "string",
            "ano": "int64",
            "mes": "int64",
            "hora": "int64",
            "bulbo_umido_estimado_c": "float64",
            "thi_continuo": "float64",
            "hora_quente_exploratoria": "bool",
            "intensidade_exploratoria_c_h": "float64",
        },
    )
    print(f"    Registros lidos: {len(df_horario):,}")

    # Limpar possíveis partes antigas antes de gravar
    for antigo in DIR_SAIDA.glob("clima_horario_*.csv.gz"):
        antigo.unlink()

    print("2/4 Gravando base horária compactada com gzip em data_app/...")
    destino_horario = DIR_SAIDA / "clima_horario_com_indices.csv.gz"
    df_horario.to_csv(destino_horario, index=False, compression={"method": "gzip", "compresslevel": 9})
    mb_horario = _tamanho_mb(destino_horario)
    print(f"    Arquivo gerado: {destino_horario.name} ({mb_horario:.2f} MB)")

    if mb_horario > LIMITE_MB_ARQUIVO:
        print(
            f"    Tamanho ({mb_horario:.2f} MB) acima de {LIMITE_MB_ARQUIVO:.0f} MB; "
            "dividindo em partes compatíveis com o GitHub..."
        )
        destino_horario.unlink()
        num_partes = int(mb_horario // LIMITE_MB_ARQUIVO) + 2
        tamanho_bloco = (len(df_horario) + num_partes - 1) // num_partes
        for idx in range(num_partes):
            inicio = idx * tamanho_bloco
            fim = min((idx + 1) * tamanho_bloco, len(df_horario))
            if inicio >= fim:
                continue
            parte_path = DIR_SAIDA / f"clima_horario_parte_{idx + 1:02d}.csv.gz"
            df_horario.iloc[inicio:fim].to_csv(
                parte_path,
                index=False,
                compression={"method": "gzip", "compresslevel": 9},
            )
            print(f"    Parte gerada: {parte_path.name} ({_tamanho_mb(parte_path):.2f} MB)")

    print("3/4 Compactando CSVs auxiliares e copiando auditoria_integracao.json...")
    for nome in ARQUIVOS_CSVS_AUXILIARES:
        origem = DIR_ENTRADA / nome
        destino = DIR_SAIDA / f"{nome}.gz"
        df_aux = pd.read_csv(origem)
        df_aux.to_csv(destino, index=False, compression={"method": "gzip", "compresslevel": 9})
        print(f"    {destino.name} ({_tamanho_mb(destino):.3f} MB)")

    shutil.copy2(auditoria_src, DIR_SAIDA / "auditoria_integracao.json")
    print("    auditoria_integracao.json copiado.")

    print("4/4 Validando reprodutibilidade dos episódios exploratórios (limiar 32 °C)...")
    ep_gabarito = pd.read_csv(DIR_ENTRADA / "episodios_temperatura_exploratorios.csv")
    df_calc = df_horario[["municipio", "uf", "data_hora", "temperatura_c"]].copy()
    df_calc["data_hora"] = pd.to_datetime(df_calc["data_hora"], format="%Y-%m-%d %H:%M:%S")
    ep_calc = identificar_episodios(df_calc, limiar=32.0)

    total_horas_calc = int(ep_calc["duracao_horas"].sum()) if not ep_calc.empty else 0
    total_horas_gab = int(ep_gabarito["duracao_horas"].sum()) if not ep_gabarito.empty else 0
    print(
        f"    Episódios recalculados: {len(ep_calc)} (gabarito: {len(ep_gabarito)}) | "
        f"Horas críticas: {total_horas_calc} (gabarito: {total_horas_gab})"
    )
    if len(ep_calc) != len(ep_gabarito) or total_horas_calc != total_horas_gab:
        print("    AVISO: divergência encontrada em relação ao gabarito!", file=sys.stderr)
    else:
        print("    SUCESSO: reprodução exata confirmada!")

    return 0


if __name__ == "__main__":
    raise SystemExit(preparar())
"""

ARQUIVOS_TEXTO["tests/__init__.py"] = """\"\"\"Suíte de testes automatizados.\"\"\"
"""

ARQUIVOS_TEXTO["tests/test_calculos.py"] = """\"\"\"Testes unitários das fórmulas climáticas, episódios, variação e simulador.\"\"\"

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
"""

ARQUIVOS_TEXTO["tests/test_exportacao.py"] = """\"\"\"Testes de geração e formatação dos CSVs exportados (UTF-8 BOM, ';', ',').\"\"\"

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
    assert conteudo.startswith(b"\\xef\\xbb\\xbf")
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
    assert vazio.startswith(b"\\xef\\xbb\\xbf")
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
    assert csv_comp.startswith(b"\\xef\\xbb\\xbf")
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
    assert csv_ef.startswith(b"\\xef\\xbb\\xbf")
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
    assert csv_sim.startswith(b"\\xef\\xbb\\xbf")
    assert "Cenário A;28,0;60,0;985,0;22,14;27,12" in csv_sim.decode("utf-8-sig")
"""

ARQUIVOS_TEXTO["README.md"] = """# Análise Climática e Produção Avícola — Municípios Lindeiros ao Lago de Itaipu

Aplicação web desenvolvida em **Python 3.13 + Streamlit** como artefato comparativo do estudo *"Análise Comparativa entre Low-Code e Inteligência Artificial Generativa no Desenvolvimento de Sistemas Web para Análise de Clima e Produção Avícola nos Municípios Lindeiros ao Lago de Itaipu"*.

## 1. Requisitos e instalação local

- Python 3.13
- Dependências declaradas em `requirements.txt` (`streamlit`, `pandas`, `numpy`, `plotly`, `pytest`)

```bash
python -m venv .venv
# Windows (PowerShell):
.venv\\Scripts\\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

## 2. Preparação dos dados (execução única)

Coloque os arquivos originais em `data/`:

- `clima_horario_com_indices.csv`
- `indicadores_climaticos_mensais.csv`
- `indicadores_climaticos_anuais.csv`
- `episodios_temperatura_exploratorios.csv`
- `ibge_efetivo_anual.csv`
- `base_anual_clima_ibge.csv`
- `auditoria_integracao.json`

Em seguida, execute uma única vez o script de preparação:

```bash
python preparar_dados.py
```

O script gera a pasta `data_app/` com arquivos CSV comprimidos com `gzip` (abaixo de 100 MB, compatíveis com o GitHub e sem dependência de `pyarrow`/Parquet), preservando integralmente todos os 981.888 registros horários e a precisão em `float64`, além de validar automaticamente os episódios exploratórios (32 °C) contra o gabarito.

## 3. Execução da aplicação e testes

Executar os testes automatizados:

```bash
pytest -v
```

Iniciar o painel web localmente:

```bash
streamlit run app.py
```

## 4. Implantação no Streamlit Community Cloud

1. Execute `python preparar_dados.py` localmente para gerar `data_app/`.
2. Faça commit do código e da pasta `data_app/` no repositório GitHub (os arquivos originais grandes em `data/` são ignorados automaticamente pelo `.gitignore`).
3. No **Streamlit Community Cloud**, conecte o repositório, selecione a branch principal e defina `app.py` como arquivo principal.

## 5. Metodologia e notas técnicas

- **Temperatura de bulbo úmido ($T_w$)**: aproximação de Stull (2011) a partir de temperatura do ar ($T$, °C) e umidade relativa ($UR$, %); quando $UR = 100\\%$, adota-se $T_w = T$. Faixa padrão de validade: $T \\in [-20, 50]\\,^\\circ\\text{C}$ e $UR \\in [5, 99]\\%$. A pressão atmosférica não entra na fórmula.
- **Índice de Temperatura e Umidade (THI)**: componente térmica de Tao & Xin (2003), sem velocidade do ar: $\\text{THI} = 0{,}85\\,T + 0{,}15\\,T_w$. Não constitui diagnóstico clínico de estresse térmico das aves.
- **Horas críticas e episódios**: hora crítica quando $T \\ge \\text{limiar}$ (padrão exploratório de 32 °C); intensidade acumulada igual à soma de $(T - \\text{limiar})$ nas horas críticas; episódios definidos por sequências consecutivas de exatamente 1 h no mesmo município (interrompidos por lacuna, hora não crítica ou mudança de município, e cortados nas bordas do período selecionado).
- **Grade ERA5 (0,25°)**: os 16 municípios correspondem a 11 células ERA5; dados não são espacialmente independentes entre Foz do Iguaçu e Santa Terezinha de Itaipu; Itaipulândia e São Miguel do Iguaçu; Entre Rios do Oeste, Pato Bragado e Santa Helena; e Guaíra e Mundo Novo.
- **Efetivo avícola (IBGE/PPM, SIDRA tabela 3939)**: refere-se ao estoque em 31/12 (não representa abate nem produção); comparação com variáveis climáticas tem caráter exclusivamente exploratório, sem inferência causal.
"""

DATA_README_CONTEUDO = """# Pasta `data/` (dados brutos de entrada)

Coloque nesta pasta os 7 arquivos originais antes de executar `python preparar_dados.py`:

1. `clima_horario_com_indices.csv`
2. `indicadores_climaticos_mensais.csv`
3. `indicadores_climaticos_anuais.csv`
4. `episodios_temperatura_exploratorios.csv`
5. `ibge_efetivo_anual.csv`
6. `base_anual_clima_ibge.csv`
7. `auditoria_integracao.json`

Estes arquivos brutos não são versionados no Git (regra configurada em `.gitignore`).
"""


def main() -> None:
    raiz = Path.cwd()
    (raiz / "data").mkdir(parents=True, exist_ok=True)
    (raiz / "data_app").mkdir(parents=True, exist_ok=True)

    for rel_path, conteudo in ARQUIVOS_TEXTO.items():
        destino = raiz / rel_path
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(conteudo, encoding="utf-8")
        print(f"[OK] {rel_path}")

    data_readme = raiz / "data" / "README.md"
    if not data_readme.exists():
        data_readme.write_text(DATA_README_CONTEUDO, encoding="utf-8")
        print("[OK] data/README.md")
    else:
        print("[MANTIDO] data/README.md (já existia)")

    print("\nProjeto gerado com sucesso na raiz:", raiz)


if __name__ == "__main__":
    main()
