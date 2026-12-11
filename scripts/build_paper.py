"""Сгенерировать whitepaper (PDF) из результатов бэктеста (Req 19).

Использует fpdf2 и Unicode-шрифт DejaVu (кириллица). Тянет метрики из
``results/*.csv`` и встраивает графики из ``results/figures/``.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib  # noqa: E402
import pandas as pd  # noqa: E402
from fpdf import FPDF  # noqa: E402
from fpdf.enums import XPos, YPos  # noqa: E402

from basis_trading import config  # noqa: E402


def _font_paths() -> tuple[Path, Path]:
    base = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    return base / "DejaVuSans.ttf", base / "DejaVuSans-Bold.ttf"


class Paper(FPDF):
    def __init__(self) -> None:
        super().__init__(format="A4")
        regular, bold = _font_paths()
        self.add_font("DejaVu", "", str(regular))
        self.add_font("DejaVu", "B", str(bold))
        self.set_margins(18, 18, 18)
        self.set_auto_page_break(auto=True, margin=18)

    def h1(self, text: str) -> None:
        self.set_font("DejaVu", "B", 15)
        self.ln(3)
        self.multi_cell(0, 8, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def h2(self, text: str) -> None:
        self.set_font("DejaVu", "B", 12)
        self.ln(2)
        self.multi_cell(0, 6, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(0.5)

    def body(self, text: str) -> None:
        self.set_font("DejaVu", "", 10)
        self.multi_cell(0, 5.2, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1)

    def bullet(self, text: str) -> None:
        self.set_font("DejaVu", "", 10)
        self.multi_cell(0, 5.2, "- " + text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def table(self, header: list[str], rows: list[list[str]], widths: list[float]) -> None:
        self.set_font("DejaVu", "B", 9)
        for cell, width in zip(header, widths):
            self.cell(width, 6, cell, border=1, align="C")
        self.ln()
        self.set_font("DejaVu", "", 9)
        for row in rows:
            for cell, width in zip(row, widths):
                self.cell(width, 6, cell, border=1, align="C")
            self.ln()
        self.ln(1)

    def figure(self, path: Path, width: float = 165) -> None:
        if path.exists():
            self.image(str(path), w=width)
            self.ln(2)


def _fmt(value: float, kind: str = "num") -> str:
    if kind == "pct":
        return f"{value * 100:.2f}%"
    if kind == "ratio":
        return f"{value:.3f}"
    return f"{value:,.0f}"


def build_pdf() -> Path:
    config.ensure_dirs()
    metrics = pd.read_csv(config.RESULTS_DIR / "metrics.csv", index_col=0)
    regime = pd.read_csv(config.RESULTS_DIR / "regime_analysis.csv", index_col=0)

    imp = metrics["improved_dynamic"]
    base = metrics["baseline_fixed"]

    pdf = Paper()
    pdf.add_page()

    # ---- Титул ----
    pdf.set_font("DejaVu", "B", 18)
    pdf.multi_cell(0, 10, "Basis Trading with Dynamic Leverage",
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("DejaVu", "", 11)
    pdf.multi_cell(0, 6, "Spot-perpetual basis strategy on ETH/USDT with inverse-volatility "
                         "leverage sizing. Reproducible research on fractal-defi.",
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)
    pdf.set_font("DejaVu", "B", 11)
    pdf.multi_cell(0, 6, "Курзаев Данила, Алексей Жирнов",
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)

    # ---- Abstract ----
    pdf.h1("Abstract")
    pdf.body(
        "Мы исследуем спот-перпетуал базисную стратегию на ETH/USDT, собирающую funding rate "
        "перпетуального рынка, и улучшаем базовый вариант за счёт динамического плеча, обратно "
        "пропорционального реализованной волатильности (inverse-vol / risk-budgeting). На "
        "исторических данных Binance (2022-01-01 - 2025-01-01, 1h) улучшенная стратегия "
        f"достигает Sharpe {imp['sharpe']:.2f} против {base['sharpe']:.2f} у baseline с "
        f"фиксированным плечом, при меньшей максимальной просадке "
        f"({imp['max_drawdown']*100:.2f}% против {base['max_drawdown']*100:.2f}%). "
        "При этом базисная торговля за период отстаёт от пассивной риск-нейтральной доходности "
        "лендинга, что отражает слабый режим funding на ETH в 2022-2023 гг."
    )

    # ---- 1. Problem statement ----
    pdf.h1("1. Problem statement")
    pdf.body(
        "Цель - собрать funding-премию перпетуала, оставаясь дельта-нейтральной к цене ETH: "
        "спот-лонг хеджируется перпетуал-шортом того же размера. Источник альфы - периодические "
        "funding-платежи от лонгов к шортам на перегретых рынках. Ключевой риск - ликвидация "
        "хедж-ноги при росте волатильности."
    )
    pdf.body("Инструменты: ETH/USDT spot и ETH/USDT perpetual (Hyperliquid). Ограничения: барная "
             "модель исполнения (1h), консолидированные издержки, один актив.")

    # ---- 2. Formal description ----
    pdf.h1("2. Formal description")
    pdf.body("Инвариант дельта-нейтральности: h_t = -q_t. Плечо перп-ноги: L_t = (q_t S_t) / B_H. "
             "Капитал: E_t = q_t S_t (1 + 1/L_t).")
    pdf.body("Улучшение - динамическое целевое плечо (inverse-vol):")
    pdf.set_font("DejaVu", "B", 11)
    pdf.multi_cell(0, 6, "    L*_t = clip( vol_target / sigma_t , L_min , L_max )",
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)
    pdf.body("где sigma_t - аннуализированная реализованная волатильность лог-доходностей за окно "
             "vol_window. Ребаланс запускается при |L_t - L*_t| > rebalance_threshold либо выходе "
             "плеча за [L_min, L_max].")

    # ---- 3. Data ----
    pdf.h1("3. Data")
    pdf.bullet("ETH/USDT, период 2022-01-01 - 2025-01-01, частота 1h (26 305 баров).")
    pdf.bullet("Источник: официальные дампы data.binance.vision (klines futures UM + fundingRate); "
               "Binance REST API недоступен из региона (HTTP 451).")
    pdf.bullet("Funding начисляется раз в 8h; пропуски на часовых барах заполнены нулём.")
    pdf.bullet("Risk-neutral бейзлайн: постоянная ставка лендинга USDC 5% годовых (Aave V3).")

    # ---- 4. Strategy improvement ----
    pdf.h1("4. Strategy improvement")
    pdf.body("Baseline (HyperliquidBasis) держит фиксированное целевое плечо и игнорирует "
             "волатильность. Улучшение заменяет константу на функцию реализованной волатильности "
             "(раздел 2), что снижает риск ликвидации в неспокойные периоды и повышает "
             "эффективность капитала в спокойные.")

    # ---- 5. Calibration ----
    pdf.h1("5. Calibration")
    pdf.body("Параметры подобраны грид-поиском (vol_window, vol_target, min/max leverage, "
             "rebalance_threshold) с максимизацией Sharpe. Лучшая комбинация:")
    pdf.bullet("vol_window = 720 баров (30 дней), vol_target = 1.5, "
               "rebalance_threshold = 2.0, leverage in [1, 5].")

    # ---- 6. Backtesting protocol ----
    pdf.h1("6. Backtesting protocol")
    pdf.bullet("Исполнение: барное, по цене закрытия бара.")
    pdf.bullet("Издержки: EXECUTION_COST = 0.5% round-trip, делится поровну между ногами.")
    pdf.bullet("Funding: начисляется по ставке f_t на ноционал перп-ноги.")
    pdf.bullet("Ребаланс: по динамическому таргету и порогу; режимный сплит по годам.")

    # ---- 7. Results ----
    pdf.h1("7. Results and baseline comparison")
    pdf.table(
        ["Metric", "Improved (dynamic)", "Baseline (fixed)", "Risk-neutral"],
        [
            ["APY", _fmt(imp["apy"], "pct"), _fmt(base["apy"], "pct"), "5.00%"],
            ["Total return", _fmt(imp["accumulated_return"], "pct"),
             _fmt(base["accumulated_return"], "pct"), "15.76%"],
            ["Sharpe", _fmt(imp["sharpe"], "ratio"), _fmt(base["sharpe"], "ratio"), "n/a"],
            ["Sortino", _fmt(imp["sortino"], "ratio"), _fmt(base["sortino"], "ratio"), "n/a"],
            ["Max drawdown", _fmt(imp["max_drawdown"], "pct"),
             _fmt(base["max_drawdown"], "pct"), "0.00%"],
            ["Calmar", _fmt(imp["calmar"], "ratio"), _fmt(base["calmar"], "ratio"), "n/a"],
            ["Turnover", _fmt(imp["turnover"], "ratio"), _fmt(base["turnover"], "ratio"), "0"],
            ["Fees paid", _fmt(imp["fees_paid"]), _fmt(base["fees_paid"]), "0"],
        ],
        widths=[38, 44, 40, 35],
    )
    pdf.body("Улучшенная стратегия превосходит baseline по Sharpe, Sortino и Calmar при меньшей "
             "просадке; небольшой рост turnover (10.6 против 9.6) связан с динамическим таргетом.")
    pdf.figure(config.FIGURES_DIR / "equity_curves.png")
    pdf.figure(config.FIGURES_DIR / "target_leverage.png")

    # ---- 8. Regime analysis ----
    pdf.add_page()
    pdf.h1("8. Regime analysis")
    rows = []
    for label, row in regime.iterrows():
        rows.append([
            str(label),
            _fmt(row["improved_dynamic"], "pct"),
            _fmt(row["baseline_fixed"], "pct"),
            _fmt(row["risk_neutral"], "pct"),
        ])
    pdf.table(["Regime", "Improved", "Baseline", "Risk-neutral"], rows,
              widths=[45, 40, 40, 32])
    pdf.body("В медвежьем 2022 улучшенная стратегия теряет меньше baseline (-0.91% против -1.23%); "
             "в 2023-2024 обе стратегии собирают funding, причём в бычьем 2024 baseline чуть "
             "впереди. Риск-нейтральный лендинг превосходит базис в 2022-2023 из-за слабого funding.")
    pdf.figure(config.FIGURES_DIR / "drawdown_improved.png")
    pdf.figure(config.FIGURES_DIR / "funding_rate.png")

    # ---- 9. Limitations ----
    pdf.h1("9. Limitations")
    pdf.bullet("Один актив (ETH) и один период; результаты не обобщаются автоматически.")
    pdf.bullet("Консолидированная модель издержек без глубины стакана.")
    pdf.bullet("Risk-neutral ставка задана константой 5%; фактическая доходность Aave V3 "
               "менялась во времени.")

    # ---- 10. Conclusion ----
    pdf.h1("10. Conclusion")
    pdf.body("Динамическое inverse-vol плечо улучшает риск-профиль базисной стратегии: выше "
             "Sharpe и ниже просадка, чем у фиксированного плеча, при сопоставимой доходности. "
             "Однако на ETH в 2022-2025 базис не превзошёл пассивный лендинг, что подчёркивает "
             "зависимость стратегии от режима funding.")

    # ---- References ----
    pdf.h1("11. References")
    pdf.body("fractal-defi (Logarithm-Labs), v1.4.0. Binance public data (data.binance.vision). "
             "Uniswap V3 whitepaper. Hyperliquid docs. Aave V3 docs. "
             "Полный список - в docs/references.md.")

    out_path = config.PAPER_DIR / "whitepaper.pdf"
    pdf.output(str(out_path))
    return out_path


if __name__ == "__main__":
    path = build_pdf()
    print(f"Whitepaper saved: {path}")
