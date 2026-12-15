# Análise Climática e Produção Avícola — Municípios Lindeiros ao Lago de Itaipu

Aplicação web desenvolvida em **Python 3.13 + Streamlit** como artefato comparativo do estudo *"Análise Comparativa entre Low-Code e Inteligência Artificial Generativa no Desenvolvimento de Sistemas Web para Análise de Clima e Produção Avícola nos Municípios Lindeiros ao Lago de Itaipu"*.

## 1. Requisitos e instalação local

- Python 3.13
- Dependências declaradas em `requirements.txt` (`streamlit`, `pandas`, `numpy`, `plotly`, `pytest`)

```bash
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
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

- **Temperatura de bulbo úmido ($T_w$)**: aproximação de Stull (2011) a partir de temperatura do ar ($T$, °C) e umidade relativa ($UR$, %); quando $UR = 100\%$, adota-se $T_w = T$. Faixa padrão de validade: $T \in [-20, 50]\,^\circ\text{C}$ e $UR \in [5, 99]\%$. A pressão atmosférica não entra na fórmula.
- **Índice de Temperatura e Umidade (THI)**: componente térmica de Tao & Xin (2003), sem velocidade do ar: $\text{THI} = 0{,}85\,T + 0{,}15\,T_w$. Não constitui diagnóstico clínico de estresse térmico das aves.
- **Horas críticas e episódios**: hora crítica quando $T \ge \text{limiar}$ (padrão exploratório de 32 °C); intensidade acumulada igual à soma de $(T - \text{limiar})$ nas horas críticas; episódios definidos por sequências consecutivas de exatamente 1 h no mesmo município (interrompidos por lacuna, hora não crítica ou mudança de município, e cortados nas bordas do período selecionado).
- **Grade ERA5 (0,25°)**: os 16 municípios correspondem a 11 células ERA5; dados não são espacialmente independentes entre Foz do Iguaçu e Santa Terezinha de Itaipu; Itaipulândia e São Miguel do Iguaçu; Entre Rios do Oeste, Pato Bragado e Santa Helena; e Guaíra e Mundo Novo.
- **Efetivo avícola (IBGE/PPM, SIDRA tabela 3939)**: refere-se ao estoque em 31/12 (não representa abate nem produção); comparação com variáveis climáticas tem caráter exclusivamente exploratório, sem inferência causal.
