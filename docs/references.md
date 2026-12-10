# 10. References

## Papers / Research

- S. Angeris, G. Chitra, T. Diamandis, A. Evans, T. Kao, E. W. Kao, F. Papaioannou, «The
  Economics of Automated Market Makers» — arXiv:2106.12033. https://arxiv.org/html/2106.12033v5
- Uniswap V3 whitepaper / documentation. https://app.uniswap.org/whitepaper-v3.pdf
- «Funding Rate Arbitrage» / basis trading literature — arXiv:2505.15338.
  https://arxiv.org/abs/2505.15338
- arXiv:2605.05089. https://arxiv.org/abs/2605.05089
- yield-basis, «Leveraged Liquidity» paper.
  https://github.com/yield-basis/yb-paper/blob/master/leveraged-liquidity-paper.pdf

## Protocol & Venue Documentation

- Hyperliquid docs (perps, funding, margin). https://hyperliquid.gitbook.io/hyperliquid-docs
- Aave V3 documentation (lending rates). https://docs.aave.com/
- Binance Futures API (prices, funding history).
  https://developers.binance.com/docs/derivatives
- Uniswap V3 core (concentrated liquidity, fee growth).

## Code

- `fractal-defi` — open-source research library for DeFi strategies.
  https://github.com/Logarithm-Labs/fractal-defi (v1.4.0)
  - `fractal/strategies/basis_trading_strategy.py` — базовый класс базисной стратегии.
  - `fractal/strategies/hyperliquid_basis.py` — связка Hyperliquid + UniV3 spot.
  - `examples/basis/` — референсный пример бэктеста и грид-поиска.

## Data Sources

- Binance public REST: prices (`BinancePriceLoader`), funding (`BinanceFundingLoader`).
- Aave V3 GraphQL: lending rates.
- Hyperliquid info API: perp prices и funding (альтернатива, короткая история).

## Библиотеки

- pandas, numpy, scipy — обработка данных и численные методы.
- scikit-learn — `ParameterGrid` для калибровки.
- MLflow — трекинг экспериментов и грид-поиска.
- matplotlib — графики.
