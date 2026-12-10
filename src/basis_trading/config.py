"""Параметры и константы проекта Basis Trading.

Все значения, влияющие на бэктест, собраны здесь, чтобы обеспечить
воспроизводимость и единый источник правды.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

# --------------------------------------------------------------------------- #
# Пути проекта
# --------------------------------------------------------------------------- #
PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
RESULTS_DIR: Path = PROJECT_ROOT / "results"
FIGURES_DIR: Path = RESULTS_DIR / "figures"
PAPER_DIR: Path = PROJECT_ROOT / "paper"

# --------------------------------------------------------------------------- #
# Инструмент и период (зафиксировано в плане)
# --------------------------------------------------------------------------- #
TICKER: str = "ETH"
QUOTE: str = "USDT"
SYMBOL: str = f"{TICKER}{QUOTE}"          # ETHUSDT
FIDELITY: str = "1h"

START_TIME: datetime = datetime(2022, 1, 1, tzinfo=timezone.utc)
END_TIME: datetime = datetime(2025, 1, 1, tzinfo=timezone.utc)

#: Источник данных:
#:   "vision"      — официальные дампы data.binance.vision (полная история, доступны);
#:   "binance"     — Binance public REST (может отдавать HTTP 451 по гео-ограничению);
#:   "hyperliquid" — Hyperliquid info API (только недавняя история).
DATA_SOURCE: str = "vision"

#: Баров в году для аннуализации (1h).
PERIODS_PER_YEAR: int = 24 * 365

# --------------------------------------------------------------------------- #
# Параметры бэктеста
# --------------------------------------------------------------------------- #
INITIAL_BALANCE: float = 1_000_000.0
EXECUTION_COST: float = 0.005             # суммарные round-trip издержки (50 bps)

# --------------------------------------------------------------------------- #
# Параметры стратегии
# --------------------------------------------------------------------------- #
# Baseline: фиксированное целевое плечо.
BASELINE_MIN_LEVERAGE: float = 1.0
BASELINE_TARGET_LEVERAGE: float = 3.0
BASELINE_MAX_LEVERAGE: float = 5.0

# Улучшение: динамическое плечо (inverse-vol).
DYN_MIN_LEVERAGE: float = 1.0
DYN_MAX_LEVERAGE: float = 5.0
# Значения ниже выбраны грид-поиском (scripts/run_grid.py, Req 5).
DYN_VOL_WINDOW: int = 24 * 30            # окно волатильности: 30 дней (в барах 1h)
DYN_VOL_TARGET: float = 1.50             # масштаб inverse-vol (vol_target / realized_vol)
DYN_REBALANCE_THRESHOLD: float = 2.0     # порог отклонения плеча от динамического таргета

#: Физический лимит плеча площадки Hyperliquid (margin cap).
HYPERLIQUID_MAX_LEVERAGE: float = 25.0

# --------------------------------------------------------------------------- #
# Risk-neutral бейзлайн (ленинг)
# --------------------------------------------------------------------------- #
#: Представительная годовая ставка supply USDC (Aave V3) — риск-нейтральная доходность.
RISK_FREE_APY: float = 0.05

#: Адрес USDC (Ethereum) для загрузки ставок Aave V3.
AAVE_V3_USDC_ADDRESS: str = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"

# --------------------------------------------------------------------------- #
# Прочее
# --------------------------------------------------------------------------- #
RANDOM_SEED: int = 42


def ensure_dirs() -> None:
    """Создать директории для данных и результатов, если их нет."""
    for directory in (DATA_DIR, RAW_DATA_DIR, RESULTS_DIR, FIGURES_DIR, PAPER_DIR):
        directory.mkdir(parents=True, exist_ok=True)
