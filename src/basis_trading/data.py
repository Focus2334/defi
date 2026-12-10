"""Загрузка и подготовка данных для бэктеста базисной стратегии.

Единый источник наблюдений (``Observation``) для стратегий ``fractal``:
цены ETH/USDT и funding rate, приведённые к общему временному индексу.

Поддерживаются три источника (``config.DATA_SOURCE``):

* ``"vision"``      — дампы ``data.binance.vision`` (полная история, доступны);
* ``"binance"``     — Binance public REST (может отдавать HTTP 451 по гео-ограничению);
* ``"hyperliquid"`` — Hyperliquid info API (только недавняя история).
"""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd

from fractal.core.base import Observation
from fractal.core.entities import HyperliquidGlobalState, UniswapV3SpotGlobalState
from fractal.loaders.base_loader import LoaderType
from fractal.loaders.binance import BinanceFundingLoader, BinancePriceLoader
from fractal.loaders.hyperliquid import (
    HyperliquidFundingRatesLoader,
    HyperliquidPerpsPricesLoader,
)
from fractal.loaders.structs import PriceHistory, RateHistory

from basis_trading import config
from basis_trading.binance_vision import load_funding, load_klines


def load_prices_and_funding(
    ticker: str = config.TICKER,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    fidelity: str = config.FIDELITY,
    source: str = config.DATA_SOURCE,
) -> tuple[PriceHistory, RateHistory]:
    """Загрузить цены и funding rate для инструмента.

    Args:
        ticker: базовый актив (например, ``ETH``).
        start_time: начало периода.
        end_time: конец периода.
        fidelity: частота баров (``1h`` или ``1d``).
        source: источник данных (``vision`` / ``binance`` / ``hyperliquid``).

    Returns:
        Кортеж ``(prices, rate_data)``.
    """
    symbol = f"{ticker}{config.QUOTE}"
    start_time = start_time or config.START_TIME
    end_time = end_time or config.END_TIME

    if source == "vision":
        prices: PriceHistory = load_klines(symbol, interval=fidelity,
                                           start_time=start_time, end_time=end_time)
        rate_data: RateHistory = load_funding(symbol, start_time=start_time, end_time=end_time)
    elif source == "binance":
        prices = BinancePriceLoader(
            symbol,
            interval=fidelity,
            loader_type=LoaderType.CSV,
            start_time=start_time,
            end_time=end_time,
        ).read(with_run=True)
        rate_data = BinanceFundingLoader(
            ticker=symbol,
            start_time=start_time,
            end_time=end_time,
        ).read(with_run=True)
    elif source == "hyperliquid":
        prices = HyperliquidPerpsPricesLoader(
            ticker,
            interval=fidelity,
            start_time=start_time,
            end_time=end_time,
        ).read(with_run=True)
        rate_data = HyperliquidFundingRatesLoader(
            ticker,
            start_time=start_time,
            end_time=end_time,
        ).read(with_run=True)
    else:
        raise ValueError(f"Неизвестный источник данных: {source!r}")

    if fidelity == "1d":
        rate_data = rate_data.resample(fidelity).sum()
    return prices, rate_data


def observations_from_data(
    price_data: PriceHistory,
    rate_data: RateHistory,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
) -> list[Observation]:
    """Собрать список ``Observation`` из цен и funding rate.

    Совмещает ряды, заполняет пропуски funding нулём (funding начисляется раз в 8h,
    поэтому на часовых барах между событиями ставка = 0), обрезает окно и удаляет
    строки без цены.
    """
    observations_df: pd.DataFrame = price_data.join(rate_data)
    observations_df["rate"] = observations_df["rate"].fillna(0.0)
    observations_df = observations_df.loc[start_time:end_time]
    observations_df = observations_df.dropna().sort_index()

    return [
        Observation(
            timestamp=timestamp,
            states={
                "SPOT": UniswapV3SpotGlobalState(price=float(price)),
                "HEDGE": HyperliquidGlobalState(
                    mark_price=float(price), funding_rate=float(rate)
                ),
            },
        )
        for timestamp, (price, rate) in observations_df.iterrows()
    ]


def build_observations(
    ticker: str = config.TICKER,
    start_time: datetime | None = config.START_TIME,
    end_time: datetime | None = config.END_TIME,
    fidelity: str = config.FIDELITY,
    source: str = config.DATA_SOURCE,
) -> list[Observation]:
    """Полный конвейер: загрузка данных → список наблюдений."""
    prices, rate_data = load_prices_and_funding(
        ticker=ticker,
        start_time=start_time,
        end_time=end_time,
        fidelity=fidelity,
        source=source,
    )
    return observations_from_data(prices, rate_data, start_time, end_time)


def funding_series(observations: list[Observation]) -> pd.Series:
    """Ряд funding rate из наблюдений (для анализа и графиков)."""
    return pd.Series(
        [obs.states["HEDGE"].funding_rate for obs in observations],
        index=[obs.timestamp for obs in observations],
        name="funding_rate",
    )


def risk_neutral_rate_series(
    observations: list[Observation],
    apy: float = config.RISK_FREE_APY,
) -> pd.Series:
    """Постоянная risk-neutral ставка лендинга, приведённая к одному бару."""
    per_bar = apy / config.PERIODS_PER_YEAR
    return pd.Series(
        np.full(len(observations), per_bar),
        index=[obs.timestamp for obs in observations],
        name="lending_rate",
    )
