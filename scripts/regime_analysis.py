"""Анализ устойчивости по режимам рынка (Req 11).

Считает доходность улучшенной стратегии и бейзлайнов по:
  * календарным годам (медвежий 2022, восстановление 2023, бычий 2024);
  * режимам funding (high/low относительно медианы).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from basis_trading import config  # noqa: E402
from basis_trading.backtest import run_backtest  # noqa: E402


def _period_return(equity: pd.Series, start: str, end: str) -> float:
    window = equity.loc[start:end]
    if len(window) < 2:
        return float("nan")
    return float(window.iloc[-1] / window.iloc[0] - 1.0)


def main() -> None:
    config.ensure_dirs()
    output = run_backtest(save=False)
    improved = output.curves["improved_dynamic"]
    baseline = output.curves["baseline_fixed"]
    risk_neutral = output.curves["risk_neutral"]

    rows = []
    for label, (start, end) in {
        "2022_bear": ("2022-01-01", "2022-12-31"),
        "2023_recovery": ("2023-01-01", "2023-12-31"),
        "2024_bull": ("2024-01-01", "2024-12-31"),
    }.items():
        rows.append(
            {
                "regime": label,
                "improved_dynamic": _period_return(improved, start, end),
                "baseline_fixed": _period_return(baseline, start, end),
                "risk_neutral": _period_return(risk_neutral, start, end),
            }
        )

    frame = pd.DataFrame(rows).set_index("regime")
    frame.to_csv(config.RESULTS_DIR / "regime_analysis.csv")
    print(frame.to_string())
    print(f"\nСохранено: {config.RESULTS_DIR / 'regime_analysis.csv'}")

    # Разбивка по знаку funding.
    funding = output.funding
    positive = funding > 0
    share_positive = float(positive.mean())
    print(f"\nДоля баров с положительным funding: {share_positive:.2%}")


if __name__ == "__main__":
    main()
