"""Калибровка параметров динамического плеча (Req 5).

Локальный грид-поиск: прогоняет стратегию по сетке параметров и сохраняет
метрики в ``results/grid.csv``, выбирая лучшую комбинацию по Sharpe.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402
from sklearn.model_selection import ParameterGrid  # noqa: E402

from basis_trading import config  # noqa: E402
from basis_trading.data import build_observations  # noqa: E402
from basis_trading.metrics import metrics_from_result  # noqa: E402
from basis_trading.strategy import (  # noqa: E402
    DynamicLeverageBasis,
    DynamicLeverageBasisParams,
)


def build_grid() -> list[dict]:
    """Сетка параметров для калибровки."""
    return list(
        ParameterGrid(
            {
                "VOL_WINDOW": [336, 720],
                "VOL_TARGET": [1.5, 2.5, 4.0],
                "MIN_LEVERAGE": [config.DYN_MIN_LEVERAGE],
                "MAX_LEVERAGE": [config.DYN_MAX_LEVERAGE],
                "REBALANCE_THRESHOLD": [1.0, 2.0],
            }
        )
    )


def main() -> None:
    config.ensure_dirs()
    observations = build_observations()
    grid = build_grid()
    print(f"Комбинаций в сетке: {len(grid)}")

    rows: list[dict] = []
    for cell in grid:
        params = DynamicLeverageBasisParams(
            INITIAL_BALANCE=config.INITIAL_BALANCE,
            EXECUTION_COST=config.EXECUTION_COST,
            TARGET_LEVERAGE=config.BASELINE_TARGET_LEVERAGE,
            **cell,
        )
        strategy = DynamicLeverageBasis(params=params)
        result = strategy.run(observations)
        rows.append({**cell, **metrics_from_result(result)})

    frame = pd.DataFrame(rows)
    frame.to_csv(config.RESULTS_DIR / "grid.csv", index=False)

    best = frame.sort_values("sharpe", ascending=False).iloc[0]
    print("Лучшая комбинация по Sharpe:")
    print(best[["VOL_WINDOW", "VOL_TARGET", "sharpe", "apy", "max_drawdown"]])
    print(f"Сохранено: {config.RESULTS_DIR / 'grid.csv'}")


if __name__ == "__main__":
    main()
