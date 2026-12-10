"""Smoke-тест: прогон стратегий на синтетических данных (без сети).

Проверяет, что ``DynamicLeverageBasis`` и baseline корректно работают с
фреймворком ``fractal`` до загрузки реальных данных.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402

from fractal.core.base import Observation  # noqa: E402
from fractal.core.entities import (  # noqa: E402
    HyperliquidGlobalState,
    UniswapV3SpotGlobalState,
)

from basis_trading import config  # noqa: E402
from basis_trading.baselines import build_fixed_leverage_strategy  # noqa: E402
from basis_trading.strategy import (  # noqa: E402
    DynamicLeverageBasis,
    DynamicLeverageBasisParams,
)


def build_synthetic_observations(n: int = 500) -> list[Observation]:
    rng = np.random.default_rng(config.RANDOM_SEED)
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    prices = 2000.0 * np.exp(np.cumsum(rng.normal(0.0, 0.005, n)))
    return [
        Observation(
            timestamp=start + timedelta(hours=i),
            states={
                "SPOT": UniswapV3SpotGlobalState(price=float(prices[i])),
                "HEDGE": HyperliquidGlobalState(
                    mark_price=float(prices[i]), funding_rate=0.00005
                ),
            },
        )
        for i in range(n)
    ]


def main() -> None:
    observations = build_synthetic_observations()

    params = DynamicLeverageBasisParams(
        MIN_LEVERAGE=1.0,
        TARGET_LEVERAGE=3.0,
        MAX_LEVERAGE=5.0,
        INITIAL_BALANCE=1_000_000,
        EXECUTION_COST=0.005,
        VOL_WINDOW=168,
        VOL_TARGET=0.60,
        REBALANCE_THRESHOLD=0.5,
    )
    improved = DynamicLeverageBasis(params=params)
    result_improved = improved.run(observations)
    print("IMPROVED:", result_improved.get_default_metrics())
    targets = improved.target_leverage_history
    print(f"target leverage range: [{min(targets):.3f}, {max(targets):.3f}]")
    print(f"n observations: {len(observations)}")

    baseline = build_fixed_leverage_strategy()
    result_baseline = baseline.run(observations)
    print("BASELINE:", result_baseline.get_default_metrics())

    df = result_improved.to_dataframe()
    print("result dataframe columns:", list(df.columns))
    print(df.tail(3))


if __name__ == "__main__":
    main()
