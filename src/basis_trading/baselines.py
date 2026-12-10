"""Бейзлайны для сравнения с улучшенной стратегией.

1. ``HyperliquidBasis`` с фиксированным плечом — источник улучшения (Req 8a).
2. Risk-neutral доходность лендинга (Aave V3 USDC) — Req 8c.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from fractal.core.base import Observation
from fractal.strategies.hyperliquid_basis import (
    HyperliquidBasis,
    HyperliquidBasisParams,
)

from basis_trading import config


def build_fixed_leverage_strategy(
    min_leverage: float = config.BASELINE_MIN_LEVERAGE,
    target_leverage: float = config.BASELINE_TARGET_LEVERAGE,
    max_leverage: float = config.BASELINE_MAX_LEVERAGE,
    initial_balance: float = config.INITIAL_BALANCE,
    execution_cost: float = config.EXECUTION_COST,
) -> HyperliquidBasis:
    """Собрать baseline-стратегию с фиксированным целевым плечом."""
    HyperliquidBasis.MAX_LEVERAGE = config.HYPERLIQUID_MAX_LEVERAGE
    params = HyperliquidBasisParams(
        MIN_LEVERAGE=min_leverage,
        TARGET_LEVERAGE=target_leverage,
        MAX_LEVERAGE=max_leverage,
        INITIAL_BALANCE=initial_balance,
        EXECUTION_COST=execution_cost,
    )
    return HyperliquidBasis(params=params)


def risk_neutral_equity_curve(
    observations: list[Observation],
    apy: float = config.RISK_FREE_APY,
    initial_balance: float = config.INITIAL_BALANCE,
) -> pd.Series:
    """Кривая капитала риск-нейтрального лендинга под постоянную ставку ``apy``.

    Капитал наращивается по баровой ставке ``apy / PERIODS_PER_YEAR``.
    """
    per_bar = apy / config.PERIODS_PER_YEAR
    index = [obs.timestamp for obs in observations]
    equity = initial_balance * np.power(1.0 + per_bar, np.arange(len(index)))
    return pd.Series(equity, index=index, name="risk_neutral_equity")
