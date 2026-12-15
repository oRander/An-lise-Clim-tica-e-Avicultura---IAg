"""Constantes institucionais, municípios, células ERA5 e tokens visuais."""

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
