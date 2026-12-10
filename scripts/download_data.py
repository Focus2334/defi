"""Скачать и закэшировать данные для бэктеста (Req 3).

Загружает ETH/USDT цены и funding rate за заданный период, сохраняет компактный
CSV в ``data/`` для воспроизводимости.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from basis_trading import config  # noqa: E402
from basis_trading.data import build_observations  # noqa: E402


def main() -> None:
    config.ensure_dirs()
    observations = build_observations()
    if not observations:
        raise SystemExit("Не удалось получить наблюдения — проверьте сеть/тикер.")

    frame = pd.DataFrame(
        {
            "timestamp": [obs.timestamp for obs in observations],
            "price": [obs.states["SPOT"].price for obs in observations],
            "funding_rate": [obs.states["HEDGE"].funding_rate for obs in observations],
        }
    )
    out_path = config.DATA_DIR / f"{config.SYMBOL.lower()}_{config.FIDELITY}.csv"
    frame.to_csv(out_path, index=False)

    print(f"Наблюдений: {len(observations)}")
    print(f"Период: {observations[0].timestamp} - {observations[-1].timestamp}")
    print(f"Сохранено: {out_path}")


if __name__ == "__main__":
    main()
