# Basis Trading — DeFi Strategy Research Project

Воспроизводимый research-проект по спот-перпетуал базисной торговле (spot-perpetual basis
arbitrage) с **динамическим плечом** на базе библиотеки
[`fractal-defi`](https://github.com/Logarithm-Labs/fractal-defi).

Итог проекта — мини-whitepaper (PDF, 4–5 страниц) и этот репозиторий с полностью
воспроизводимым бэктестом.

## Идея

Базисная торговля: спот-лонг хеджируется перпетуал-шортом. Позиция нейтральна к цене актива,
а доходность формируется из **funding rate** (платежей между лонгами и шортами на перпетуале).

**Baseline** ([`HyperliquidBasis`](https://github.com/Logarithm-Labs/fractal-defi/blob/main/fractal/strategies/hyperliquid_basis.py))
держит фиксированное целевое плечо и игнорирует волатильность рынка.

**Улучшение:** целевое плечо делаем динамическим и обратно пропорциональным реализованной
волатильности (inverse-vol / risk-budgeting):

```
target_leverage_t = clip(vol_target / realized_vol_t, MIN_LEVERAGE, MAX_LEVERAGE)
```

Идея: при высокой волатильности риск ликвидации хедж-ноги растёт, поэтому уменьшаем плечо;
при спокойном рынке — увеличиваем, чтобы собирать больше funding на единицу капитала.

## Ключевые решения

| Параметр | Решение |
|---|---|
| Стратегия | Спот-перпетуал базис на Hyperliquid |
| Улучшение | Динамическое плечо от реализованной волатильности |
| Бейзлайн 1 | `HyperliquidBasis` с фиксированным плечом (Req 8a) |
| Бейзлайн 2 | Risk-neutral доходность лендинга Aave V3 USDC (Req 8c) |
| Данные | ETH/USDT, 2022-01-01 → 2025-01-01, 1h (`data.binance.vision` klines + fundingRate) |
| Частота | 1h |

> **Источник данных.** REST-эндпоинты Binance недоступны из региона (HTTP 451), поэтому данные
> берутся из официальных публичных дампов `data.binance.vision` (см.
> [`src/basis_trading/binance_vision.py`](src/basis_trading/binance_vision.py)).

Полный план: [`plans/plan.md`](plans/plan.md).

## Результаты (ETH/USDT, 2022-01-01 → 2025-01-01, 1h)

| Метрика | Improved (dynamic) | Baseline (fixed) | Risk-neutral |
|---|---|---|---|
| APY | **3.40%** | 3.38% | 5.00% |
| Total return | **10.20%** | 10.15% | 15.76% |
| Sharpe | **9.01** | 8.81 | — |
| Sortino | **12.88** | 12.30 | — |
| Max drawdown | **-1.01%** | -1.41% | 0% |
| Calmar | **3.37** | 2.39 | — |
| Turnover | 10.60 | 9.56 | — |

Динамическое плечо улучшает риск-профиль: выше Sharpe/Sortino/Calmar и меньше просадка, чем у
фиксированного плеча. Однако на ETH в 2022–2025 базисная стратегия отстаёт от пассивного
риск-нейтрального лендинга — следствие слабого режима funding. Подробнее — в
[`paper/whitepaper.pdf`](paper/whitepaper.pdf).

## Структура репозитория

```
.
├── README.md
├── requirements.txt
├── plans/plan.md              # план реализации
├── docs/                      # документы по требованиям задания
│   ├── 01_problem_statement.md
│   ├── 02_formal_description.md
│   └── 03_data.md
├── src/basis_trading/         # исходный код стратегии
│   ├── config.py              # параметры и константы проекта
│   ├── binance_vision.py      # загрузчик дампов data.binance.vision
│   ├── data.py                # загрузка и подготовка данных
│   ├── strategy.py            # улучшенная стратегия (динамическое плечо)
│   ├── baselines.py           # бейзлайны
│   ├── backtest.py            # прогон бэктеста
│   └── metrics.py             # метрики и графики
├── scripts/                   # исполняемые точки входа
│   ├── download_data.py       # загрузка данных
│   ├── run_backtest.py        # бэктест
│   ├── make_plots.py          # графики
│   ├── run_grid.py            # калибровка параметров
│   ├── regime_analysis.py     # анализ по режимам
│   ├── build_paper.py         # генерация whitepaper PDF
│   └── smoke_test.py          # офлайн-проверка на синтетике
├── data/                      # данные (не коммитятся)
├── results/                   # результаты бэктеста (графики, csv)
└── paper/                     # whitepaper
```

## Установка

Требуется Python 3.10–3.13.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
```

## Воспроизведение

```bash
# 1. скачать и подготовить данные
python scripts/download_data.py

# 2. прогнать бэктест улучшенной стратегии и бейзлайнов
python scripts/run_backtest.py

# 3. построить графики и метрики
python scripts/make_plots.py
```

## Соответствие требованиям задания

| Req | Пункт | Файл |
|---|---|---|
| 1 | Problem statement | [`docs/01_problem_statement.md`](docs/01_problem_statement.md) |
| 2 | Formal description | [`docs/02_formal_description.md`](docs/02_formal_description.md) |
| 3 | Data description | [`docs/03_data.md`](docs/03_data.md) |
| 4 | Strategy improvement | [`src/basis_trading/strategy.py`](src/basis_trading/strategy.py) |
| 5 | Calibration | [`scripts/run_grid.py`](scripts/run_grid.py) |
| 6 | Backtesting protocol | [`docs/03_data.md`](docs/03_data.md) |
| 7 | Backtest implementation | [`src/basis_trading/backtest.py`](src/basis_trading/backtest.py) |
| 8 | Baseline comparison | [`src/basis_trading/baselines.py`](src/basis_trading/baselines.py) |
| 9 | Metrics and plots | [`src/basis_trading/metrics.py`](src/basis_trading/metrics.py) |
| 10 | References | [`docs/references.md`](docs/references.md) |
| 19 | Whitepaper | [`paper/`](paper/) |
| 14 | LLM transparency | [`docs/llm_transcript.md`](docs/llm_transcript.md) |

## Лицензия и цитирование

Проект использует `fractal-defi` (BSD-3-Clause). Если вы ссылаетесь на библиотеку в академической
работе, используйте её `CITATION.cff`.
