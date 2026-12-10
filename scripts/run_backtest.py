"""Прогнать бэктест улучшенной стратегии и бейзлайнов (Req 7, Req 8)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from basis_trading.backtest import run_backtest  # noqa: E402


def main() -> None:
    output = run_backtest(save=True)
    print("=== Metrics ===")
    for name, values in output.metrics.items():
        print(
            f"{name:>18}: sharpe={values['sharpe']:.3f} "
            f"apy={values['apy']:.4f} max_dd={values['max_drawdown']:.4f} "
            f"turnover={values['turnover']:.3f}"
        )
    print("Артефакты сохранены в results/")


if __name__ == "__main__":
    main()
