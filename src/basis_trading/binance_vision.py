"""Загрузчик данных из публичных дампов ``data.binance.vision``.

Binance REST API недоступен из ряда регионов (HTTP 451 «restricted location»),
однако официальные месячные дампы ``data.binance.vision`` остаются доступными.
Этот модуль скачивает и парсит:

* **klines** (futures UM, например ``1h``) → :class:`PriceHistory` (колонка ``price``);
* **fundingRate** (futures UM, интервал 8h) → :class:`RateHistory` (колонка ``rate``).

Файлы кэшируются в ``data/raw/vision/``, чтобы повторные прогоны не били по сети.

Этот загрузчик — кандидат на отдельный PR в ``fractal-defi`` (Extra +1).
"""

from __future__ import annotations

import io
import time
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Iterator

import numpy as np
import pandas as pd
import requests

from fractal.loaders.structs import PriceHistory, RateHistory

from basis_trading import config

BASE_URL: str = "https://data.binance.vision/data/futures/um/monthly"

#: Колонки в CSV-файлах klines (без заголовка / с заголовком).
_KLINES_COLUMNS: list[str] = [
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time",
    "quote_volume",
    "count",
    "taker_buy_volume",
    "taker_buy_quote_volume",
    "ignore",
]

_CACHE_DIR: Path = config.RAW_DATA_DIR / "vision"


def _month_iter(start: datetime, end: datetime) -> Iterator[tuple[int, int]]:
    """Итератор ``(year, month)`` от ``start`` до ``end`` включительно."""
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        yield year, month
        month += 1
        if month > 12:
            month, year = 1, year + 1


def _download(
    url: str,
    cache_dir: Path = _CACHE_DIR,
    max_retries: int = 5,
    backoff: float = 3.0,
) -> zipfile.ZipFile:
    """Скачать ZIP с кэшированием на диск и повторами при сетевых сбоях.

    Сеть до ``data.binance.vision`` может быть нестабильной, поэтому
    транзиентные ошибки соединения повторяются с линейным backoff.
    Отсутствующий файл (HTTP 404) поднимает ``HTTPError`` сразу, чтобы
    вызывающий код мог пропустить отсутствующий месяц.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached = cache_dir / url.rsplit("/", 1)[-1]
    if cached.exists():
        return zipfile.ZipFile(cached)

    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=60)
        except requests.RequestException as exc:  # транзиентная сетевая ошибка
            last_exc = exc
            time.sleep(backoff * (attempt + 1))
            continue

        if response.status_code == 404:
            raise requests.HTTPError(f"404 Not Found: {url}")
        response.raise_for_status()
        cached.write_bytes(response.content)
        return zipfile.ZipFile(cached)

    raise last_exc if last_exc is not None else RuntimeError(f"Не удалось скачать {url}")


def _read_klines_month(symbol: str, interval: str, year: int, month: int) -> pd.Series:
    """Прочитать один месячный файл klines → ряд цен закрытия."""
    url = f"{BASE_URL}/klines/{symbol}/{interval}/{symbol}-{interval}-{year:04d}-{month:02d}.zip"
    archive = _download(url)
    with archive.open(archive.namelist()[0]) as handle:
        frame = pd.read_csv(handle, header=None)

    # В части файлов есть строка-заголовок: отбрасываем строки, где open_time не число.
    frame = frame[pd.to_numeric(frame[0], errors="coerce").notna()].copy()
    frame.columns = _KLINES_COLUMNS

    timestamps = pd.to_datetime(frame["open_time"].astype("int64"), unit="ms", utc=True)
    close = frame["close"].astype(float)
    return pd.Series(close.to_numpy(), index=timestamps)


def _read_funding_month(symbol: str, year: int, month: int) -> pd.Series:
    """Прочитать один месячный файл fundingRate → ряд ставок."""
    url = f"{BASE_URL}/fundingRate/{symbol}/{symbol}-fundingRate-{year:04d}-{month:02d}.zip"
    archive = _download(url)
    with archive.open(archive.namelist()[0]) as handle:
        frame = pd.read_csv(handle)

    timestamps = pd.to_datetime(frame["calc_time"].astype("int64"), unit="ms", utc=True)
    rate = frame["last_funding_rate"].astype(float)
    return pd.Series(rate.to_numpy(), index=timestamps)


def _combine(parts: list[pd.Series], start: datetime, end: datetime) -> pd.Series:
    if not parts:
        raise RuntimeError(
            "Не удалось загрузить данные из data.binance.vision — "
            "проверьте тикер, интервал и период."
        )
    series = pd.concat(parts).sort_index()
    series = series[~series.index.duplicated(keep="first")]
    return series.loc[start:end]


def load_klines(
    symbol: str,
    interval: str = "1h",
    start_time: datetime | None = None,
    end_time: datetime | None = None,
) -> PriceHistory:
    """Загрузить цены закрытия из дампов klines."""
    start_time = start_time or config.START_TIME
    end_time = end_time or config.END_TIME
    parts = []
    for year, month in _month_iter(start_time, end_time):
        try:
            parts.append(_read_klines_month(symbol, interval, year, month))
        except requests.HTTPError:
            # Пропускаем отсутствующие месяцы (например, ещё не опубликован).
            continue
    series = _combine(parts, start_time, end_time)
    return PriceHistory(series.to_numpy(), series.index.to_numpy())


def load_funding(
    symbol: str,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
) -> RateHistory:
    """Загрузить funding rate из дампов fundingRate."""
    start_time = start_time or config.START_TIME
    end_time = end_time or config.END_TIME
    parts = []
    for year, month in _month_iter(start_time, end_time):
        try:
            parts.append(_read_funding_month(symbol, year, month))
        except requests.HTTPError:
            continue
    series = _combine(parts, start_time, end_time)
    return RateHistory(series.to_numpy(), series.index.to_numpy())
