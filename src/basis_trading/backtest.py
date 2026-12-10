"""Оркестрация бэктеста: улучшенная стратегия против бейзлайнов.

Запускает улучшенную стратегию с динамическим плечом, baseline с фиксированным
плечом и risk-neutral бейзлайн лендинга, считает метрики и сохраняет артефакты.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from basis_trading import config
from basis_trading.baselines import (
    build_fixed_leverage_strategy,
    risk_neutral_equity_curve,
)
from basis_trading.data import build_observations, funding_series
from basis_trading.metrics import (
    equity_curve_from_result,
    metrics_from_result,
)
from basis_trading.strategy import DynamicLeverageBasis, DynamicLeverageBasisParams


@dataclass
class BacktestOutput:
    """Результаты бэктеста: метрики и кривые капитала."""

    metrics: dict[str, dict[str, float]] = field(default_factory=dict)
    curves: dict[str, pd.Series] = field(default_factory=dict)
    target_leverage: pd.Series | None = None
    funding: pd.Series | None = None


def run_backtest(save: bool = True) -> BacktestOutput:
    """Прогнать бэктест улучшенной стратегии и бейзлайнов.

    Args:
        save: сохранять ли артефакты (метрики, csv, графики) в ``results/``.

    Returns:
        :class:`BacktestOutput` с метриками и кривыми.
    """
    config.ensure_dirs()

    observations = build_observations()
    if not observations:
        raise RuntimeError("Не удалось получить наблюдения — проверьте загрузку данных.")

    # --- Улучшенная стратегия: динамическое плечо ---
    improved_params = DynamicLeverageBasisParams(
        MIN_LEVERAGE=config.DYN_MIN_LEVERAGE,
        TARGET_LEVERAGE=config.BASELINE_TARGET_LEVERAGE,
        MAX_LEVERAGE=config.DYN_MAX_LEVERAGE,
        INITIAL_BALANCE=config.INITIAL_BALANCE,
        EXECUTION_COST=config.EXECUTION_COST,
        VOL_WINDOW=config.DYN_VOL_WINDOW,
        VOL_TARGET=config.DYN_VOL_TARGET,
        REBALANCE_THRESHOLD=config.DYN_REBALANCE_THRESHOLD,
    )
    improved = DynamicLeverageBasis(params=improved_params)
    result_improved = improved.run(observations)

    # --- Baseline: фиксированное плечо ---
    baseline = build_fixed_leverage_strategy()
    result_baseline = baseline.run(observations)

    # --- Risk-neutral baseline: лендинг ---
    risk_neutral = risk_neutral_equity_curve(observations)

    curves = {
        "improved_dynamic": equity_curve_from_result(result_improved),
        "baseline_fixed": equity_curve_from_result(result_baseline),
        "risk_neutral": risk_neutral,
    }
    metrics = {
        "improved_dynamic": metrics_from_result(result_improved),
        "baseline_fixed": metrics_from_result(result_baseline),
    }

    target_series = pd.Series(
        improved.target_leverage_history,
        index=curves["improved_dynamic"].index,
        name="target_leverage",
    )
    funding = funding_series(observations)

    output = BacktestOutput(
        metrics=metrics,
        curves=curves,
        target_leverage=target_series,
        funding=funding,
    )

    if save:
        _save_outputs(output)
    return output


def _save_outputs(output: BacktestOutput) -> None:
    """Сохранить метрики и кривые в ``results/``."""
    metrics_df = pd.DataFrame(output.metrics)
    metrics_df.to_csv(config.RESULTS_DIR / "metrics.csv")

    curves_df = pd.DataFrame(output.curves)
    curves_df.to_csv(config.RESULTS_DIR / "equity_curves.csv")

    if output.target_leverage is not None:
        output.target_leverage.to_csv(config.RESULTS_DIR / "target_leverage.csv")
    if output.funding is not None:
        output.funding.to_csv(config.RESULTS_DIR / "funding_rate.csv")


if __name__ == "__main__":
    result = run_backtest()
    print("Metrics:")
    for name, values in result.metrics.items():
        print(f"  {name}: sharpe={values['sharpe']:.3f} "
              f"apy={values['apy']:.4f} max_dd={values['max_drawdown']:.4f}")
