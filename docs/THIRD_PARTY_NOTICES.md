# Third-party notices

[English](THIRD_PARTY_NOTICES.md) | [Magyar](hu/HARMADIK_FELEK.md)

No third-party source code was copied into BIA Engine. External repositories were inspected as read-only references for research ideas; ideas were implemented independently or not adopted.

## External repositories inspected

### quant-strategies

- Repository: https://github.com/Carm1ne6/quant-strategies
- Commit inspected: `0338f66b88e6244a773ae98d2e17332cb0e8c92e`
- License: MIT, Copyright (c) 2026 Carm1ne6
- Note: the WorldQuant 101 formula text in that repository is excluded from its MIT license and was not used.
- Use: read-only evaluation of long-only retail-implementable ideas. No code copied.

### day-trader-skill

- Repository: https://github.com/Jakeschincariol/day-trader-skill
- Commit inspected: `3d0f4ef6986f4984b7c6bd46f7ff4f87744c3abd`
- License: MIT, Copyright (c) 2026 Jake Schincariol
- Use: read-only evaluation of trading skill modules. No code copied. One informational watchlist enrichment idea was noted as possible future work; it is not included as copied code.

### FinceptTerminal

- Repository: https://github.com/Fincept-Corporation/FinceptTerminal
- Commit inspected: `9eb912c0a31367c04e48dff5db128154d31a4b8a`
- License: AGPL-3.0-or-later
- Use: read-only architectural and methodological review. No code copied. Ideas re-implemented independently: probability of backtest overfitting (CSCV), deflated Sharpe and block-bootstrap robustness reporting; ex-ante risk analytics (historical VaR/CVaR, Euler risk contributions, concentration, diversification).

### machine-learning-for-trading (3rd edition)

- Repository: https://github.com/stefan-jansen/machine-learning-for-trading
- Commit inspected: `626115d92de2ae25eaa1d31ea3d7483f4b731190`
- License: MIT, Copyright (c) 2024-2026 Stefan Jansen
- Use: read-only methodology review (ETF case study, walk-forward evidence boundary, portfolio construction, costs and risk chapters). No notebooks executed, no code copied.

### awesome-quant

- Repository: https://github.com/wilsonfreitas/awesome-quant
- Commit inspected: `c285428fce3da53b9a3b0c5ef3594310046a2b52`
- License: curated list (see repository metadata)
- Use: discovery resource; followed references to the two projects below.

### riskparity.py

- Repository: https://github.com/convexfi/riskparity.py
- Commit inspected: `eed1bb3ee92c06bdfa65c9536ec148f9e38c9221`
- License: MIT, Copyright (c) 2021 The Authors
- Use: read-only check of risk-parity formulations before an independent ERC implementation. No code copied.

### stochastly-calculators

- Repository: https://github.com/Stochastly/stochastly-calculators
- Commit inspected: `5b3a18f4397acd091d37190193ad2a8806bc293c`
- License: MIT, Copyright (c) 2026 Stochastly
- Use: read-only cross-check of published PSR, minimum track record length and deflated Sharpe formulas and units. No code copied.

## Research references

Independent implementations in the private research lab were informed by published research, including:

- Hurst, Ooi, Pedersen (2017), "A Century of Evidence on Trend-Following Investing".
- Moskowitz, Ooi, Pedersen (2012), "Time Series Momentum".
- Bollerslev, Tauchen, Zhou (2009), "Expected Stock Returns and Variance Risk Premia".
- Browne (1981), permanent portfolio concept.
- Faber, "A Quantitative Approach to Tactical Asset Allocation".
- Moreira, Muir (2017), "Volatility-Managed Portfolios".
- Maillard, Roncalli, Teiletche (2010), "The Properties of Equally Weighted Risk Contribution Portfolios".
- Lopez de Prado (2016), "Building Diversified Portfolios that Outperform Out of Sample".
- Ledoit, Wolf (2004), "A well-conditioned estimator for large-dimensional covariance matrices".
- Bailey, Borwein, Lopez de Prado, Zhu (2014), "The Probability of Backtest Overfitting"; Bailey, Lopez de Prado (2014), "The Deflated Sharpe Ratio".

## Data sources named in documentation

- Yahoo Finance adjusted close prices.
- Federal Reserve Economic Data (FRED), Federal Reserve Bank of St. Louis.
- US Department of the Treasury daily yield curve rates, used as a fallback source.
- US Securities and Exchange Commission EDGAR 10-K filings for watchlist fundamentals.

The public demonstration contains synthetic data and does not redistribute any of these datasets. Users of the private engine are responsible for complying with each provider's terms.

## Local model families

BIA Engine documentation mentions Ollama and local model families including Qwen and gpt-oss. Model weights are not distributed here. No affiliation or endorsement is implied.

## Fonts and assets

All visual assets are generated for BIA Engine in SVG or captured from the built demo. The dashboard uses system font stacks and loads no external fonts or scripts.
