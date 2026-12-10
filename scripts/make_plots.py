"""Построить графики по результатам бэктеста (Req 9)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from basis_trading import config  # noqa: E402
from basis_trading.backtest import run_backtest  # noqa: E402
from basis_trading.metrics import (  # noqa: E402
    plot_drawdown,
    plot_equity_comparison,
    plot_funding,
    plot_leverage,
)


def main() -> None:
    config.ensure_dirs()
    output = run_backtest(save=True)

    plot_equity_comparison(
        output.curves, config.FIGURES_DIR / "equity_curves.png"
    )
    plot_drawdown(
        output.curves["improved_dynamic"],
        config.FIGURES_DIR / "drawdown_improved.png",
        title="Drawdown — improved dynamic leverage",
    )
    if output.funding is not None:
        plot_funding(output.funding, config.FIGURES_DIR / "funding_rate.png")
    if output.target_leverage is not None:
        plot_leverage(
            output.target_leverage, config.FIGURES_DIR / "target_leverage.png"
        )

    print(f"Графики сохранены в {config.FIGURES_DIR}")


if __name__ == "__main__":
    main()
