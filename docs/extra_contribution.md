# Extra: кандидат на вклад в `fractal-defi` (Req 11–13)

## Extra +1 — новый data loader: `BinanceVisionLoader`

### Проблема

Прямые REST-эндпоинты Binance (`fapi.binance.com`, `api.binance.com`) недоступны из ряда
регионов и возвращают **HTTP 451** («restricted location»). При этом официальные публичные
дампы **`data.binance.vision`** остаются доступными и содержат те же данные (klines и
fundingRate) в виде месячных ZIP-файлов. В библиотеке `fractal-defi` загрузчика для дампов нет.

### Решение 

В проекте реализован загрузчик
[`src/basis_trading/binance_vision.py`](../src/basis_trading/binance_vision.py):

- `load_klines(symbol, interval, start, end) -> PriceHistory` — из `futures/um/monthly/klines`;
- `load_funding(symbol, start, end) -> RateHistory` — из `futures/um/monthly/fundingRate`;
- кэширование скачанных ZIP в `data/raw/vision/`;
- повторы при транзиентных сетевых сбоях с линейным backoff;
- корректная обработка строки-заголовка и отсутствующих месяцев (HTTP 404).

### Предлагаемый PR в `fractal-defi`

Добавить модуль `fractal/loaders/binance/binance_vision.py` с классами
`BinanceVisionKlinesLoader` и `BinanceVisionFundingLoader`, наследующими `Loader`:

```python
class BinanceVisionKlinesLoader(Loader):
    """Loader for Binance public data dumps (data.binance.vision), futures UM klines."""
    # base_url, symbol, interval, start_time, end_time
    def extract(self) -> pd.DataFrame: ...
    def transform(self) -> PriceHistory: ...
```

Что включить в PR:

1. Реализацию загрузчика (klines + fundingRate) с кэшем и ретраями.
2. Юнит-тесты на парсинг (офлайн, на маленьком фикстуре ZIP).
3. Тест на реальный API (по образцу `tests/loaders/`), помеченный как сетевой.
4. Обновление `docs` и `CHANGELOG.md`.

### Почему это полезно библиотеке

- Даёт пользователям из регионов с блокировкой Binance REST рабочий путь к историческим данным.
- Полная история (с 2019+) в отличие от Hyperliquid info API (только последние месяцы).
- Данные идентичны REST API Binance, поэтому совместимы с существующими стратегиями.

## Extra +2 (опционально) — переиспользуемая абстракция динамического плеча

Логика `DynamicLeverageBasis` (inverse-vol целевое плечо) может быть выделена в
переиспользуемый миксин/абстракцию `VolatilityTargetingMixin` в ядре `fractal`, применимый
к любым стратегиям с ребалансом (LP, leveraged PT, basis).

## Extra +3 (опционально)

Собственная DeFi-стратегия — вне рамок текущего этапа; требует согласования с владельцами проекта.
