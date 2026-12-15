"""Script único de preparação dos dados de `data/` para `data_app/`.

Converte os CSVs originais em arquivos `.csv.gz` abaixo do limite de 100 MB do GitHub
(com divisão automática em partes caso algum arquivo compactado ultrapasse 90 MB),
sem usar Parquet/PyArrow e preservando todos os registros e a precisão numérica.
"""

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
