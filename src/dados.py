"""Carregamento dos arquivos compactados em data_app/ com dtypes econômicos."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


class ErroDadosAusentes(FileNotFoundError):
    """Erro lançado quando os arquivos preparados em data_app/ não existem."""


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
    """Lê a base horária compactada mantendo precisão float64 e baixo uso de RAM."""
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
    """Carrega a tabela anual do IBGE de efetivo de galináceos."""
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
    """Carrega metadados e avisos de auditoria_integracao.json."""
    caminho = diretorio / "auditoria_integracao.json"
    if not caminho.exists():
        return {"avisos": []}
    with caminho.open("r", encoding="utf-8") as f:
        conteudo = json.load(f)
    if not isinstance(conteudo, dict):
        return {"avisos": []}
    return conteudo


def extrair_avisos_auditoria(auditoria: dict[str, Any]) -> list[str]:
    """Extrai uma lista normalizada de avisos textuais de auditoria_integracao.json."""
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
