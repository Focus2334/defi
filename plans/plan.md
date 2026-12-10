# План реализации: Basis Trading (Project. DeFi Strategy)

Проект: превратить идею DeFi-стратегии в воспроизводимый research-проект на базе библиотеки
[`fractal-defi`](https://github.com/Logarithm-Labs/fractal-defi): бэктест, сравнение с бейзлайнами,
анализ рисков и отчёт в стиле мини-whitepaper (PDF, 4–5 страниц).

## 1. Ключевые решения (зафиксированы)

| Параметр | Решение |
|---|---|
| Вариант стратегии | Спот-перпетуал базис на Hyperliquid (расширяем `examples/basis`) |
| Улучшение над baseline | Динамическое плечо `TARGET_LEVERAGE = f(реализованная волатильность)` (inverse-vol / risk-budgeting) |
| Бейзлайн 1 (Req 8a) | Исходный `HyperliquidBasis` с фиксированным плечом |
| Бейзлайн 2 (Req 8c) | Risk-neutral доходность лендинга (Aave V3 USDC) |
| Данные | ETH/USDT, 2022-01-01 → 2025-01-01, частота 1h (Binance prices + funding) |
| Extra (+1/+2/+3) | Отложено, сначала основная часть |

## 2. Baseline: что берём за основу

Существующий пример `examples/basis/` (файлы `backtest.py`, `grid.py`) и класс
[`HyperliquidBasis`](fractal/strategies/hyperliquid_basis.py) поверх базового
[`BasisTradingStrategy`](fractal/strategies/basis_trading_strategy.py).

Поведение baseline:
- Держит **фиксированное целевое плечо** между `HEDGE` (перп-шорт `HyperliquidEntity`) и `SPOT`
  (спот-лонг `UniswapV3SpotEntity`).
- Параметры: `MIN_LEVERAGE`, `TARGET_LEVERAGE`, `MAX_LEVERAGE`, `INITIAL_BALANCE`, `EXECUTION_COST`
  (в `HyperliquidBasisParams`; `EXECUTION_COST` делится поровну между ногами как `trading_fee`).
- Правила `predict()` / `_rebalance()`:
  - при старте делит капитал пропорционально `TARGET_LEVERAGE`;
  - ребалансирует обратно к `TARGET_LEVERAGE`, когда текущее плечо выходит за `[MIN, MAX]`;
  - поддерживает инвариант идеального хеджа `hedge.size ≈ -spot.amount`.
- **Ключевое ограничение:** стратегия не смотрит на уровень funding rate и волатильность — просто
  постоянно держит базис с фиксированным плечом.

## 3. Улучшение: динамическое плечо (ядро новизны)

Вместо константного `TARGET_LEVERAGE` целевое плечо пересчитывается на каждом шаге из реализованной
волатильности:

```
target_leverage_t = clip(vol_target / realized_vol_t, MIN_LEVERAGE, MAX_LEVERAGE)
```

где `realized_vol_t` — реализованная волатильность ETH за окно `vol_window` (стандартное отклонение
лог-доходностей, при необходимости — аннуализированное).

Правило ребаланса (расширение baseline):
- ребаланс запускается, когда текущее плечо отклоняется от **текущего динамического таргета**
  сверх порога `rebalance_threshold`, либо выходит за `[MIN, MAX]`;
- целевые доли капитала между `SPOT` и `HEDGE` пересчитываются из динамического таргета
  (`hedge_share = equity / (1 + target_leverage)`, `spot_share = equity - hedge_share`).

Реализация: подкласс `BasisTradingStrategy` (или новая стратегия на `BaseStrategy`), использующий
`HyperliquidEntity` + `UniswapV3SpotEntity`; логика совместима с текущими контрактами
`predict()` / `_rebalance()` и `ActionToTake`.

Параметры калибровки (грид): `vol_window`, `vol_target`, `MIN_LEVERAGE`, `MAX_LEVERAGE`,
`rebalance_threshold`, `EXECUTION_COST`.

## 4. Архитектура и поток работ

```mermaid
flowchart TD
    A[Binance ETHUSDT prices + funding 1h] --> B[Build Observations]
    C[Aave V3 USDC lending rate] --> D[Risk-neutral baseline]
    B --> E[Baseline HyperliquidBasis fixed leverage]
    B --> F[Improved strategy dynamic leverage inverse-vol]
    F --> G[Calibration grid via MLflow]
    G --> H[Backtest and metrics]
    E --> H
    D --> H
    H --> I[Metrics and plots]
    I --> J[Whitepaper PDF 4 to 5 pages]
```

## 5. Данные (Req 3)

- **Цены и funding:** `BinancePriceLoader` (ETHUSDT, 1h) + `BinanceFundingLoader` (ETHUSDT),
  период 2022-01-01 → 2025-01-01. Альтернатива — Hyperliquid loaders (короче история).
- **Лендинг-ставка для risk-neutral бейзлайна:** Aave V3 USDC через Aave V3 loader библиотеки.
- Очистка: выравнивание таймстемпов, обработка пропусков (`rate` → 0 где уместно), `dropna`,
  документирование ограничений и допущений.

## 6. Протокол бэктеста (Req 6)

- Допущения исполнения, комиссии (`EXECUTION_COST`, делится между ногами), funding-платежи,
  проскальзывание.
- Правило ребаланса (динамический таргет + порог).
- Разбиение по режимам рынка: bull/bear, high/low funding.
- Газ — пометить как нерелевантный/упрощённый для CEX/Hyperliquid-исполнения.

## 7. Бейзлайны для сравнения (Req 8)

1. `HyperliquidBasis` с фиксированным плечом (источник улучшения, Req 8a).
2. Risk-neutral доходность лендинга Aave V3 USDC (Req 8c).

## 8. Метрики и графики (Req 9)

net PnL, annualised return, Sharpe ratio, maximum drawdown, turnover / fees / transaction costs.
Графики: equity curves (improved vs baselines), drawdown, распределение funding, разбивка по режимам.

## 9. Маппинг на требования задания

| Req | Пункт | Где в плане |
|---|---|---|
| 1 | Problem statement | todo #3, docs/01_problem_statement.md |
| 2 | Formal description | todo #4, docs/02_formal_description.md |
| 3 | Data description | todo #5, docs/03_data.md |
| 4 | Strategy improvement | раздел 3, todo #6 |
| 5 | Calibration | todo #8 |
| 6 | Backtesting protocol | раздел 6, todo #7 |
| 7 | Backtest implementation | todo #6 |
| 8 | Baseline comparison | раздел 7, todo #9 |
| 9 | Metrics and plots | раздел 8, todo #10 |
| 10 | References | todo #14 |
| 19 | Whitepaper PDF | todo #12 |
| 14 | LLM transparency | todo #14 |
| 11-13 | Extra | todo #15 (отложено) |

## 10. Todo list (порядок выполнения)

- [ ] Клонировать fractal-defi, установить editable + dev extras, зафиксировать версию/commit в requirements и README
- [ ] Создать структуру репозитория проекта: src, examples, data, docs, paper, results, README, requirements
- [ ] Req 1: Постановка задачи — цель, рыночные допущения, инструменты, ограничения, источник альфы (docs/01_problem_statement.md)
- [ ] Req 2: Формальное описание — переменные, параметры, формула inverse-vol таргета, целевая функция, правила ребаланса (docs/02_formal_description.md)
- [ ] Req 3: Данные — загрузка ETH/USDT prices + funding (Binance, 2022-01-01 → 2025-01-01, 1h), очистка, пропуски, допущения; загрузка Aave V3 USDC lending rate (docs/03_data.md)
- [ ] Req 7: Реализовать улучшенную стратегию — подкласс BasisTradingStrategy с динамическим TARGET_LEVERAGE на базе HyperliquidEntity + UniswapV3SpotEntity
- [ ] Req 6: Определить протокол бэктеста — комиссии EXECUTION_COST, funding-платежи, проскальзывание, правило ребаланса, разбиение по режимам рынка
- [ ] Req 5: Калибровка — грид по vol_window, vol_target, MIN/MAX_LEVERAGE, порогу ребаланса через DefaultPipeline + MLflow
- [ ] Req 8: Реализовать бейзлайны — (a) HyperliquidBasis с фиксированным плечом; (b) risk-neutral доходность лендинга Aave V3 USDC
- [ ] Req 9: Метрики и графики — net PnL, annualised return, Sharpe, max drawdown, turnover/fees; построить графики
- [ ] Анализ устойчивости по режимам: bull/bear, high/low funding
- [ ] Req 19: Написать whitepaper-style PDF (4-5 страниц контента)
- [ ] Репозиторий: README, инструкции воспроизведения, фиксированные seed/версии данных
- [ ] Req 10 и 14: собрать references (paper/docs/blog/данные/код) и приложить транскрипт LLM-чата
- [ ] (Опционально, позже) Extra +1/+2: PR или вклад в ядро fractal-defi

## 11. Открытые вопросы (уточнить на этапе реализации)

- Форма окна волатильности: простое скользящее окно vs EWMA; аннуализация.
- Значения `vol_target`, диапазоны `MIN/MAX_LEVERAGE`, порог ребаланса (уйдут в грид-поиск).
- Нужен ли funding-фильтр входа в дополнение к динамическому плечу.
- Ограничение по размеру грида/времени прогона и необходимость Docker MLflow-стека.
