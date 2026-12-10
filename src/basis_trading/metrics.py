"""Метрики и графики для анализа бэктеста.

Использует встроенные метрики ``fractal`` (``StrategyMetrics``) и строит
сравнительные графики: кривые капитала, просадки, funding rate и плечо.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless-режим для сохранения в файл

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from fractal.core.base.strategy.result import StrategyResult  # noqa: E402

#: Поля ``StrategyMetrics``, включаемые в отчёт.
METRIC_FIELDS: list[str] = [
    "accumulated_return",
    "apy",
    "sharpe",
    "max_drawdown",
    "cagr",
    "sortino",
    "calmar",
    "var_95",
    "cvar_95",
    "omega_ratio",
    "time_in_drawdown",
    "fees_paid",
    "turnover",
    "fee_drag",
]


def metrics_from_result(result: StrategyResult) -> dict[str, float]:
    """Собрать метрики стратегии в обычный словарь."""
    metrics = result.get_default_metrics()
    return {field: float(getattr(metrics, field)) for field in METRIC_FIELDS}


def equity_curve_from_result(result: StrategyResult) -> pd.Series:
    """Кривая капитала (``net_balance``) из результата бэктеста."""
    frame = result.to_dataframe()
    index = pd.to_datetime(frame["timestamp"])
    return pd.Series(frame["net_balance"].to_numpy(), index=index, name="equity")


def _drawdown(equity: pd.Series) -> pd.Series:
    running_max = equity.cummax()
    return equity / running_max - 1.0


def plot_equity_comparison(curves: dict[str, pd.Series], path: Path) -> None:
    """Сравнение нормированных кривых капитала (все стартуют со 100)."""
    fig, ax = plt.subplots(figsize=(11, 5))
    for name, series in curves.items():
        normalized = series / series.iloc[0] * 100.0
        ax.plot(normalized.index, normalized.to_numpy(), label=name, linewidth=1.4)
    ax.set_title("Equity curves (normalized, start = 100)")
    ax.set_xlabel("Time")
    ax.set_ylabel("Normalized equity")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_drawdown(equity: pd.Series, path: Path, title: str = "Drawdown") -> None:
    """График просадки кривой капитала."""
    dd = _drawdown(equity) * 100.0
    fig, ax = plt.subplots(figsize=(11, 3.5))
    ax.fill_between(dd.index, dd.to_numpy(), 0.0, color="crimson", alpha=0.4)
    ax.plot(dd.index, dd.to_numpy(), color="crimson", linewidth=1.0)
    ax.set_title(title)
    ax.set_xlabel("Time")
    ax.set_ylabel("Drawdown (%)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_funding(funding: pd.Series, path: Path) -> None:
    """Funding rate во времени и его кумулятивная сумма."""
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(funding.index, funding.to_numpy(), color="steelblue", linewidth=0.8, label="funding rate")
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.set_title("Funding rate (per bar)")
    ax.set_xlabel("Time")
    ax.set_ylabel("Funding rate")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_leverage(targets: pd.Series, path: Path) -> None:
    """Динамическое целевое плечо во времени."""
    fig, ax = plt.subplots(figsize=(11, 3.5))
    ax.plot(targets.index, targets.to_numpy(), color="darkgreen", linewidth=1.0)
    ax.set_title("Dynamic target leverage (inverse-vol)")
    ax.set_xlabel("Time")
    ax.set_ylabel("Target leverage")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
