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

## Research references

Independent implementations in the private research lab were informed by published research, including:

- Hurst, Ooi, Pedersen (2017), "A Century of Evidence on Trend-Following Investing".
- Moskowitz, Ooi, Pedersen (2012), "Time Series Momentum".
- Bollerslev, Tauchen, Zhou (2009), "Expected Stock Returns and Variance Risk Premia".
- Browne (1981), permanent portfolio concept.
- Faber, "A Quantitative Approach to Tactical Asset Allocation".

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
