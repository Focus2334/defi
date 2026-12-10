"""Улучшенная базисная стратегия с динамическим плечом.

Расширяет ``HyperliquidBasis``: целевое плечо ``TARGET_LEVERAGE`` не константа,
а функция реализованной волатильности (inverse-vol / risk-budgeting):

    target_leverage_t = clip(vol_target / realized_vol_t, MIN_LEVERAGE, MAX_LEVERAGE)
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np

from fractal.core.base import ActionToTake
from fractal.strategies.hyperliquid_basis import (
    HyperliquidBasis,
    HyperliquidBasisParams,
)

from basis_trading import config


@dataclass
class DynamicLeverageBasisParams(HyperliquidBasisParams):
    """Параметры динамического плеча.

    Наследует ``MIN_LEVERAGE``, ``TARGET_LEVERAGE``, ``MAX_LEVERAGE``,
    ``INITIAL_BALANCE`` (из ``BasisTradingStrategyHyperparams``) и
    ``EXECUTION_COST`` (из ``HyperliquidBasisParams``).

    ``TARGET_LEVERAGE`` здесь выступает fallback-значением, пока не накоплено
    достаточно истории для оценки волатильности.

    VOL_WINDOW: окно оценки реализованной волатильности (в барах).
    VOL_TARGET: целевая годовая волатильность (доля), масштаб inverse-vol.
    REBALANCE_THRESHOLD: порог отклонения текущего плеча от динамического таргета.
    """

    VOL_WINDOW: int = config.DYN_VOL_WINDOW
    VOL_TARGET: float = config.DYN_VOL_TARGET
    REBALANCE_THRESHOLD: float = config.DYN_REBALANCE_THRESHOLD


class DynamicLeverageBasis(HyperliquidBasis):
    """``HyperliquidBasis`` с целевым плечом, зависящим от волатильности.

    Ключевая идея: при высокой волатильности риск ликвидации хедж-ноги растёт,
    поэтому целевое плечо уменьшается; при спокойном рынке — увеличивается.
    """

    PARAMS_CLS = DynamicLeverageBasisParams
    MAX_LEVERAGE = config.HYPERLIQUID_MAX_LEVERAGE

    def set_up(self) -> None:
        super().set_up()
        #: Буфер цен для оценки реализованной волатильности.
        self._price_history: deque[float] = deque(maxlen=int(self._params.VOL_WINDOW) + 1)
        #: История рассчитанных целевых плеч (для анализа).
        self.target_leverage_history: list[float] = []

    # ------------------------------------------------------------------ #
    # Расчёт динамического целевого плеча
    # ------------------------------------------------------------------ #
    def _realized_vol(self) -> float | None:
        """Аннуализированная реализованная волатильность лог-доходностей."""
        if len(self._price_history) < 2:
            return None
        prices = np.asarray(self._price_history, dtype=float)
        log_returns = np.diff(np.log(prices))
        if log_returns.size < 2:
            return None
        vol = float(np.std(log_returns, ddof=1) * np.sqrt(config.PERIODS_PER_YEAR))
        return vol

    def _target_leverage(self) -> float:
        """Inverse-vol целевое плечо с клиппингом в ``[MIN, MAX]``."""
        vol = self._realized_vol()
        if vol is None or vol <= 1e-9:
            return float(self._params.TARGET_LEVERAGE)
        target = self._params.VOL_TARGET / vol
        return float(np.clip(target, self._params.MIN_LEVERAGE, self._params.MAX_LEVERAGE))

    # ------------------------------------------------------------------ #
    # Правила принятия решений
    # ------------------------------------------------------------------ #
    def predict(self) -> list[ActionToTake]:
        """Пересчитать динамическое плечо и решить о ребалансе.

        Логика:
            1. Обновить буфер цен и пересчитать целевое плечо.
            2. Записать таргет в ``self._params.TARGET_LEVERAGE``, чтобы базовые
               ``_deposit_into_strategy`` / ``_rebalance`` использовали его.
            3. Если плечо отклонилось от таргета сверх порога — ребаланс.
            4. Иначе делегировать в ``super().predict()`` (обработка
               инициализации, ликвидации и коридора ``[MIN, MAX]``).
        """
        spot = self.get_entity("SPOT")
        hedge = self.get_entity("HEDGE")

        price = float(spot.global_state.price)
        self._price_history.append(price)

        target = self._target_leverage()
        self._params.TARGET_LEVERAGE = target
        self.target_leverage_history.append(target)

        # Инициализация / ликвидация обрабатываются базовым классом.
        if hedge.balance == 0 and spot.balance == 0:
            return super().predict()
        if hedge.balance == 0 and spot.balance > 0:
            return super().predict()

        deviation = abs(hedge.leverage - target)
        if deviation > self._params.REBALANCE_THRESHOLD:
            self._debug(
                f"dynamic rebalance: leverage={hedge.leverage:.3f} "
                f"target={target:.3f} deviation={deviation:.3f}"
            )
            return self._rebalance()

        return super().predict()
