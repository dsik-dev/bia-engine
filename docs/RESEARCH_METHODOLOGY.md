# Research methodology

[English](RESEARCH_METHODOLOGY.md) | [Magyar](hu/KUTATASI_MODSZERTAN.md)

BIA Engine exists to test investment ideas honestly on a small HUF retail account. The methodology is designed to make failures visible and to prevent after-the-fact selection from looking like skill.

## Evaluation protocol

| Phase | Period | Use |
|---|---|---|
| Discovery | 2004-12 to 2018-12 | Exploration and candidate design |
| Validation | 2019-01 to 2022-12 | Candidate testing on open data |
| Holdout | 2023-01 onward | Sealed, single run on candidates frozen by SHA-256 |

The exploration engine is constructed with data ending 2022-12-31, so the holdout is not loaded during exploration. The candidate list and parameters were frozen and hashed before the holdout run. Re-running the holdout script is refused.

Frozen candidate hash: `99cc586d9745523ca4a8131efc8b6c728b88e9d6aa2da61af7d6d96e96927b24`.

Important caveat: model-assisted research can have general knowledge of past markets. The holdout is sealed in data terms, not in prior-knowledge terms. Forward paper trading is the only fully clean evidence.

## Execution and cost assumptions

- Signal at close `t`, execution at close `t+lag`, return earned from `t+lag+1`.
- Long-only, no leverage, no shorting, gross exposure at most 100%, 8% no-trade band.
- HUF base currency with FX conversion; signals use HUF-denominated series.
- Cost scenarios are explicit assumptions (low, mid, high), not broker price lists. One-way cost is `max(min_fee, bps x notional)` plus an FX spread for non-HUF instruments.
- At HUF 500,000, fixed fees dominate high-turnover designs. 2 million and 5 million HUF sensitivities are recorded in the ledger.

## Honesty and multiple testing

- Every experiment is appended to a research ledger, including errors and failures.
- Two early grids (`grid1`, `grid2`) were invalidated after a hidden-leverage bug was found in the no-trade-band logic. An invalidation event stays in the ledger; those results must not be used.
- Across the evaluated grid, only 7.9% of configurations beat a passive 60/40 portfolio in both open windows. The median strategy did not beat a passive benchmark.
- Selection favors plateaus and canonical parameters rather than the single best backtest.

## Current evidence (as recorded at the public release audit)

- 21,484 experiments recorded, 15,912 valid after excluding invalidated grids.
- **Holdout outcome (low cost, HUF 500,000 start):**
  - HUF cash returned about 8.7%/yr in the holdout window and is the hurdle.
  - No candidate showed statistically significant alpha against passive global equity. Confidence intervals in the validation period included zero.
  - C1 crypto trend: CAGR 17.7%, Sharpe 0.61, max drawdown -16% (BTC buy-and-hold drawdown was about -64%). Classified as worth paper-testing, not proven. The crypto history is short and dominated by a bull cycle.
  - C3 dual momentum: CAGR 13.7%, Sharpe 0.43, max drawdown -14.6%, close to passive global equity return with lower drawdown.
  - C4 and C5: modest results, still experimental.
  - C2, C6, C7: failed the holdout and are suspended.
  - E1, E2 and AI1 were defined after the holdout was seen. They are forward-only experiments and have no sealed test.
- **Research lab (2026-12-19):** 15 new deterministic configurations in three families (century trend, permanent portfolio with trend filter, variance-risk-premium rule). None met the pre-specified promotion rule; three were weak (L12, L14, L15) and twelve rejected. 72 runs are recorded including benchmarks and an earlier buggy diagnostic round.
- **Research lab (2026-12-20):** 12 more configurations in four families: volatility-managed SPY/60-40, ERC and HRP risk weights with Ledoit-Wolf shrinkage, per-asset trend overlays, and a walk-forward ridge SPY-timing model. The lab now reports PBO by CSCV (0.058 across 27 configurations), trial-adjusted deflated Sharpe and block-bootstrap confidence intervals against 60/40. ERC/HRP, volatility-managed and overlay variants failed the rule. The ridge timing configuration L25 passed the pre-specified rule (active discovery 0.59, validation 1.06 Sharpe / 24.4% CAGR, 2023+ diagnostic 0.25, mid-cost robust) but its validation excess-return confidence interval includes zero and it trails SPY on CAGR outside 2019-2022, so it is registered only as the experimental forward paper portfolio E3 (SPY proxy to CSPX.L, monthly confirmed month-end decisions, starts in cash).
- **Forward paper portfolios** started in mid-December 2026. The private deployment tracks 21 independent paper portfolios: 13 deterministic strategies/benchmarks (including experimental E3) and 8 AI-managed portfolios (three local models plus an equal-weight committee in prompt versions v1 and v2). Their first validated decisions were produced for the 2026-12-18 snapshot. History is days long and is not evidence.
- **Ex-ante risk analytics (2026-12-20):** current target weights are applied to trailing 252-day HUF total returns to estimate annualised volatility, historical-simulation 1-day 95% VaR and CVaR, Euler risk contributions, HHI concentration and a diversification ratio. All-cash and insufficient-history cases stay explicit. These are estimates, not forecasts, and do not validate a strategy.

## Tax hurdle

For a Hungarian retail investor, tax-free retail government bonds are a meaningful benchmark. A simplified model with 15% personal income tax on total nominal gain at exit shows that a taxable account needs about 6.25% gross CAGR over 10 years just to match a tax-free 5.5% government bond, before risk and volatility are considered. A TBSZ wrapper after 5 years is tax-free and changes the comparison. Szocho, withholding tax, inflation and FX effects are not included. This is not tax advice.

## Known limitations

- US-domiciled ETFs are long-history research proxies. EU retail investors usually use UCITS equivalents; mappings marked approximate differ in exposure.
- Yahoo adjusted close approximates total return. Dividend withholding and Hungarian taxes are not modelled in return series.
- BTC buy-and-hold figures carry hindsight and survivorship bias.
- Individual-stock strategies were not evaluated because delisting-free histories were unavailable; any result would be survivorship-biased.
- Costs are assumptions; broker fees and spreads change.
- No clean out-of-sample period remains after 2022. The lab's 2023+ diagnostic uses already-observed data.
- Forward paper evidence is the only clean confirmation and needs months, not days.
- AI paper portfolios are evaluated with the same discipline: 30, 90, 180 and 365 live day checkpoints, net return, drawdown, turnover and costs versus benchmarks, and no conclusion before 30 days. See [AI_PORTFOLIOS.md](AI_PORTFOLIOS.md).

## Reproducibility

The private repository records experiment rows, frozen hashes, benchmark JSON evidence and tests for look-ahead, leverage, cost monotonicity and paper-state integrity. The public repository includes the synthetic demonstration because the real research data and strategy implementations are not published.
