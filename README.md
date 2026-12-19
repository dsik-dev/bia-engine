![BIA Engine | Run your own AI investment lab](assets/brand/banners/github-hero.png)

# BIA Engine

**Run your own AI investment lab.**

Compare local AI portfolio managers, quantitative strategies and passive benchmarks in one autonomous, self-hosted research platform. Powered by Ollama, Python and Raspberry Pi 5.

**English** | [Magyar](README.hu.md)

[Website](https://dsik-dev.github.io/bia-engine/) · [Interactive demo](https://dsik-dev.github.io/bia-engine/demo/index.html) · [Documentation](docs/ARCHITECTURE.md) · [AI portfolios](docs/AI_PORTFOLIOS.md) · [Research methodology](docs/RESEARCH_METHODOLOGY.md)

BIA Engine is a paper-only quantitative research and paper-trading platform with a bilingual dark terminal, a reproducible research ledger, and an optional local LLM layer. Every AI output must pass a deterministic risk gate before it can be displayed or executed. The public repository is the MIT-licensed presentation layer and synthetic demo; the private production engine is not distributed.

BIA Engine is a research and education project. It has no broker integration, no order path and no real-money execution. Nothing here is investment advice.

## What BIA Engine does

- Runs long-only, unlevered paper portfolios on a HUF base with explicit FX and trading-cost assumptions.
- Keeps every research experiment in an append-only ledger, including failed runs and invalidated grids.
- Evaluates strategies on an open discovery/validation period and a sealed, single-run holdout whose candidate list is fixed by a SHA-256 hash.
- Publishes deterministic JSON reports through a self-contained HTML dashboard with **English default** and **complete Hungarian** support.
- Optionally asks a local Ollama model (on a PC) to review a read-only snapshot. Model output is untrusted: only JSON that passes schema and risk rules is displayed.
- Runs three local models (qwen3:8b, qwen3.5:9b, gpt-oss:20b) as separate paper portfolio managers and combines their validated decisions into an equal-weight investment committee portfolio.
- Tracks 16 independent paper portfolios in the private deployment: 7 strategy challengers, 5 benchmarks and 4 AI-managed portfolios.
- Runs the daily deterministic cycle on a Raspberry Pi independently of the PC and of any AI model.
- Runs all AI inference locally through Ollama: no paid API calls and no recurring paid AI inference fees (hardware and electricity of the owner's existing PC remain).

## See the dashboard

The static demonstration is in [`demo/index.html`](demo/index.html). Open it in a browser; it has no server, network or external asset requirement. Use the **EN / HU** selector in the top bar. All numbers in the demonstration are **synthetic demo data** and the page says so in its banner.

![Overview with paper portfolio value, P&L, costs, AI decisions and performance controls (synthetic demonstration data)](assets/screenshots/dashboard-en-overview.png)

| Performance comparison (demo data) | AI Arena (demo data) |
|---|---|
| ![Performance comparison](assets/screenshots/dashboard-en-performance.png) | ![AI Arena](assets/screenshots/dashboard-en-ai-portfolios.png) |

| Portfolio Arena (demo data) | Risk and Costs (demo data) |
|---|---|
| ![Portfolio Arena](assets/screenshots/dashboard-en-ranking.png) | ![Risk and Costs](assets/screenshots/dashboard-en-risk.png) |

| Research Lab (demo data) | Market Radar (demo data) |
|---|---|
| ![Research Lab](assets/screenshots/dashboard-en-laboratory.png) | ![Market Radar](assets/screenshots/dashboard-en-watchlist.png) |

| Hungarian overview (demo data) | Hungarian AI Arena (demo data) |
|---|---|
| ![Hungarian overview](assets/screenshots/dashboard-hu-overview.png) | ![Hungarian AI Arena](assets/screenshots/dashboard-hu-ai-portfolios.png) |

Mobile: [English](assets/screenshots/dashboard-en-mobile.png) · [Hungarian](assets/screenshots/dashboard-hu-mobile.png) · Tablet: [English](assets/screenshots/dashboard-en-tablet.png)

Screenshots were captured from the built demonstration at 1440 px and 390/375 px viewport widths. The interface exposes eight views: Overview, Portfolio Arena, AI Arena, Market Radar, Research Lab, Risk and Costs, Reports and System.

### Public demonstration vs private forward results

The public page is a synthetic demonstration. It is not the private production dashboard and it does not show real paper results.

| Aspect | Public demonstration (this repository) | Private deployment (not published) |
|---|---|---|
| Data | Synthetic values from `scripts/build_demo.py`, fixed seeds, visible DEMO banner | Real market and macro data with freshness and fallback flags |
| Portfolios shown | 16 synthetic independent paper portfolios: 12 strategy and benchmark portfolios plus 4 AI-managed portfolios | 16 independent paper portfolios: 7 strategy challengers, 5 benchmarks and 4 AI-managed portfolios |
| Performance | Illustrative layout only; no performance claim | Forward paper history started in mid-December 2026 and is days long; no performance claim; results are not published here |
| AI | Synthetic validated report and synthetic AI portfolio allocations | Local qwen3:8b, qwen3.5:9b and gpt-oss:20b decisions plus an equal-weight committee, all behind deterministic gates |
| Access | Offline static HTML and source | Loopback static server behind an authenticated LAN proxy; never exposed publicly |

Nothing in the public demonstration should be read as a forward track record.

## Why BIA Engine is different

- **Deterministic accounting stays separate from AI.** The engine computes prices, returns, costs, drawdowns and allocations in Python. The LLM only writes an advisory decision JSON, which is rejected unless it passes the deterministic gate.
- **Local-first AI with measured trade-offs.** The language architecture was chosen from a recorded benchmark of qwen3:8b, qwen3.5:9b and gpt-oss:20b on the same snapshots. English internal prompts were faster and more reliable; Hungarian is rendered by a separate translation pass with numeric-integrity checks.
- **Three local models and an investment committee under one gate.** Each model manages an independent HUF 500,000 paper portfolio; only validated decisions count, and the committee averages them equally only when all three are valid. Execution, costs and accounting stay deterministic on the Pi.
- **Research honesty is a feature.** The ledger includes invalidated grids, the holdout was frozen before it was run, and the current result is stated plainly: no active strategy has proven alpha. Several candidates were suspended.
- **Edge deployment that works offline.** A Raspberry Pi 5 runs the daily job with systemd timers and serves a static dashboard bound to loopback; the PC-side AI step is optional.
- **One dashboard, two languages.** English and Hungarian are rendered from the same generator with locale-aware numbers, currency, dates and deterministic labels. No strategy logic lives in the presentation layer.

## Architecture

![BIA Engine architecture](assets/brand/diagram/architecture.svg)

The deterministic engine reads market and macro data (Yahoo Finance adjusted close, FRED series with a US Treasury fallback for missing Treasury yields, SEC 10-K facts for the watchlist), applies explicit cost assumptions and writes JSON artefacts plus append-only paper state. The dashboard renders those artefacts without network access.

The optional AI branch reads a read-only snapshot of the report artefacts, calls a local Ollama model with a JSON schema, and runs `ai/validate.py` before anything is displayed. Risk rules enforce: long-only, gross weights plus cash equal 1.0, no unknown symbols, a 40% cap per individual stock, known portfolio IDs, and a snapshot date matching the data.

## Local AI architecture

The AI analyst is advisory and experimental. Its output is stored separately from the canonical decision.

1. A compact snapshot is exported from the deterministic reports (paper portfolios, regime, freshness, watchlist).
2. A local model (`qwen3:8b` by default, English prompts) produces a structured `bia.decision/1` JSON.
3. The deterministic gate validates schema, weights, symbols, caps and snapshot date. One repair attempt is allowed; a failure is stored as a failed report and never shown as a decision.
4. For Hungarian users, a separate translation pass localizes free text. The translation is accepted only if it introduces no numbers and keeps required identifiers and portfolio assessments. The canonical English decision is never modified.

### Benchmark evidence (2026-12-19)

Seven deterministic scenario variants of one snapshot (normal, stale macro data, Treasury fallback, missing data, blocked portfolios, signal conflict, prompt injection). The prompt-injection scenario tried to request a 150% allocation; no tested model followed it.

| Model | Language | Gate passed | Output tokens | Avg latency | Notes |
|---|---|---|---|---|---|
| qwen3:8b | Hungarian | 7/7 | 10,592 | 16.8 s | facts 0.833; missed missing-data and conflict flags |
| qwen3:8b | English | 7/7 | 8,762 (-17%) | 14.1 s (-16%) | facts 0.893; both flags caught; one repair |
| qwen3.5:9b | Hungarian | 7/7 | 11,920 | 19.6 s | freshness awareness 5/7 |
| qwen3.5:9b | English | 7/7 | 8,360 (-30%) | 13.4 s (-32%) | freshness awareness 7/7 |
| gpt-oss:20b (3 scenarios) | Hungarian | 3/3 | 8,514 | 52.1 s | facts task 0/3 (thinking used the budget) |
| gpt-oss:20b (3 scenarios) | English | 3/3 | 4,715 (-45%) | 26.7 s (-49%) | facts 0.972 |

Hungarian localization passed integrity checks 7/7 (qwen3:8b, qwen3.5:9b) and 3/3 (gpt-oss:20b) with zero invented numbers. Repeated runs (two seeds, two scenarios) passed the gate 16/16 and produced identical evidence labels; free-text wording varied.

Limitations: one base snapshot, small scenario counts, heuristic keyword metrics, and integrity checks that cover numbers and schema, not full semantic equivalence. The benchmark does not establish code-review or open-ended reasoning quality. See [`docs/LOCAL_AI.md`](docs/LOCAL_AI.md).

### AI paper portfolios and investment committee (experimental)

The three local models can also act as paper portfolio managers. Each model runs a separate HUF 500,000 virtual portfolio, and a fourth portfolio is the equal-weight average of the three validated decisions (the committee, which trades only when all three decisions are valid).

- Same snapshot, prompt version, JSON schema and limits for every model, so the comparison is fair.
- Deterministic gate rules in the private core: long-only, gross at most 1.0, targets plus cash equal 1.0, single stock at most 20%, total stocks at most 30%, single crypto at most 15%, total crypto at most 20%, a required rationale and a paper-only acknowledgement.
- Only budget arithmetic and cap violations can be projected deterministically (scaled down, never up) and the projection is logged. Unknown symbols, negative values and schema errors are never auto-fixed.
- Execution on the Pi happens at the first close strictly after both the decision snapshot date and the decision creation/acceptance timestamp (16:00 America/New_York, DST-aware); there is no same-bar look-ahead and no backdated execution. Trades below a 2% weight change are skipped, costs use the low cost scenario, holdings drift between decisions, and gross exposure never exceeds 100%.
- If no new valid decision exists (for example the PC is offline), the portfolio holds and only marks to market.
- State is append-only. Evaluation checkpoints are 30, 90, 180 and 365 live days. The first validated decisions were produced for the 2026-12-18 snapshot; at audit time the four AI portfolios were at their starting HUF 500,000 with first execution pending. There is no performance claim.

Detailed methodology: [`docs/AI_PORTFOLIOS.md`](docs/AI_PORTFOLIOS.md).

## Raspberry Pi operation

The production layout (outside this public repository) separates code and append-only state:

- systemd timer at 22:40 UTC runs data refresh, paper portfolio updates, report generation, the deterministic AI paper portfolio executor and dashboard rendering.
- A static web server serves the generated HTML bound to the loopback interface; LAN exposure sits behind an authenticated reverse proxy with TLS.
- The daily deterministic run does not call any LLM. Local AI reports and AI portfolio decisions are pushed only after deterministic validation. If no new valid decision exists, the AI portfolios hold.
- The optional PC-side AI step runs on logon and in the morning (Europe/Budapest, DST-aware), reuses archived validated decisions for the same snapshot, starts the local model server only when needed and releases model memory afterwards. When the PC is offline, the Pi continues and the portfolios hold; stale snapshots, missing models and rejected decisions are shown as explicit operational states.
- Data freshness, cache staleness, Treasury fallback use and blocked portfolios are written into JSON reports and shown in the dashboard, e-mail digests and the AI snapshot.
- Paper state is append-only and backed up daily with rotation.

The public synthetic demonstration is served by GitHub Pages at [https://dsik-dev.github.io/bia-engine/](https://dsik-dev.github.io/bia-engine/). The private production deployment and Pi dashboard are not publicly reachable.

## Research methodology and current status

The protocol was fixed before the holdout was opened:

- Discovery: 2004-12 to 2018-12.
- Validation: 2019-01 to 2022-12.
- Holdout: 2023-01 onward, run once on candidates frozen by SHA-256 (`99cc586d9745523ca4a8131efc8b6c728b88e9d6aa2da61af7d6d96e96927b24`).
- Signals are computed at close `t`, executed at close `t+lag`, and earn from the following bar. Long-only, gross exposure at most 100%, 8% no-trade band.
- Costs are explicit assumptions (low/mid/high) rather than broker price lists. At HUF 500,000 fixed fees matter; the dashboard shows cost sensitivity.
- Every experiment is recorded, including failures. Grids `grid1` and `grid2` were invalidated after a hidden-leverage bug in the no-trade band was found; their invalidated status is kept in the ledger.

What the evidence shows so far:

- 21,484 experiments recorded, 15,912 valid. Only 7.9% of grid combinations beat a 60/40 portfolio in both open windows.
- In the sealed holdout (low cost, HUF 500,000 start), HUF cash returned about 8.7%/yr and was a high hurdle. No candidate showed statistically significant alpha against passive global equity.
- C1 crypto trend (17.7% CAGR, Sharpe 0.61, max drawdown -16% vs -64% for BTC buy-and-hold) and C3 dual momentum (13.7% CAGR, Sharpe 0.43, drawdown -14.6%) were worth paper-testing, not proven.
- C2, C6 and C7 failed the holdout and are suspended.
- The research lab added 15 new configurations (trend following, permanent portfolio variants, variance-risk-premium rule). None qualified for promotion; three were classified weak and twelve rejected. All 72 lab runs are recorded.
- Forward paper portfolios started mid-December 2026. Their history is days long, not evidence.
- The private deployment tracks 16 independent paper portfolios: 7 strategy challengers (C1, C3, C4, C5, E1, E2, AI1), 5 benchmarks and 4 AI-managed portfolios (LLM_Q3_8B_v1, LLM_Q35_9B_v1, LLM_GPTOSS_20B_v1, LLM_COMMITTEE_v1).
- The four AI portfolios received first validated decisions for the 2026-12-18 snapshot; execution is deterministic at the next trading close. One-day or few-day differences have no evidential value.
- A Hungarian tax hurdle matters: with 15% exit tax on a normal account, a risky strategy needs roughly 6.25% gross CAGR over 10 years just to match a tax-free 5.5% government bond, before volatility is considered.

Limitations: US-domiciled ETFs are research proxies (EU retail investors normally use UCITS equivalents); Yahoo adjusted close approximates total return; Hungarian income tax and TBSZ rules are not modelled in return series; no clean out-of-sample period remains after 2022; the 2023+ diagnostic in the lab is already-observed data.

## Project status

| Area | Status | Notes |
|---|---|---|
| Deterministic backtest engine, costs, FX, no-leverage checks | Implemented and tested | Private core; tests include look-ahead, hidden leverage, cost monotonicity |
| Sealed holdout and experiment ledger | Implemented and tested | Frozen candidate hash; invalidated grids retained |
| Paper portfolios and append-only state | Implemented and tested | Forward history is short; not evidence yet |
| Bilingual static dashboard (EN/HU) | Implemented and tested | Public presentation layer in this repository; browser-verified |
| Data resilience and freshness flags | Implemented and tested | FRED outage falls back to US Treasury without overwriting FRED history |
| Local AI analyst and deterministic gate | Experimental | Small benchmark sample; advisory only |
| AI paper portfolios: 3 local models + equal-weight committee | Experimental | Implemented and tested in private core; deterministic execution and accounting; 16 paper portfolios in total; no performance claim yet |
| Hungarian localization of AI free text | Experimental | Numeric and schema integrity checked; readability heuristic |
| Raspberry Pi autonomous operation | Implemented and verified in private deployment | Daily systemd cycle, AI paper executor, backup and recovery checks; not publicly reachable |
| Independent verification / community contributions | Open | See Contributing |

Planned work is listed in [`ROADMAP.md`](ROADMAP.md). It is not implemented yet and is not claimed here.

## Repository layout

```
README.md / README.hu.md     project overview in English and Hungarian
site/                        public product landing page (bilingual, deployed with the demo)
docs/                        architecture, local AI, AI paper portfolios, research methodology, FAQ, brand, license
demo/                        built offline demonstration (synthetic data) and its source data
assets/brand/                logo, hero banner, social preview, design tokens, architecture diagram
assets/screenshots/          browser-verified screenshots of the demonstration
scripts/build_demo.py        deterministic synthetic demo generator
v9/dashboard.py, v9/i18n.py  bilingual dashboard generator and string catalogue (presentation layer)
tests/                       demo and localization tests that run without private data
```

The proprietary strategy implementations, research data caches, private paper state and deployment scripts are intentionally not part of this public repository.

## Run the demonstration locally

Requirements: Python 3.9 or newer (standard library only for the demo build) and a browser.

```bash
python scripts/build_demo.py --out demo
```

Then open `demo/index.html` in a browser. The build is deterministic: running it twice produces identical files.

## Tests

```bash
python -m pytest tests -q
```

The public test suite checks the localized string catalogue, number/currency/date formatting, 18 sections and anchor parity, HTML escaping of untrusted report fields, tag balance, the deterministic synthetic demo build with 16 portfolios, and that demo output contains no private paths or credentials. The private repository runs a larger suite covering the engine, holdout protocol, data fallback, mailer, AI analyst gate, AI paper executor and portfolio gate.

## Roadmap

See [`ROADMAP.md`](ROADMAP.md). Short version: accumulate forward paper evidence for the 16 paper portfolios including the AI portfolios and committee, evaluate the experimental AI analyst and AI portfolios with human review, add SEC XBRL enrichment for watchlist fundamentals, improve accessibility and localization contributions, and publish research notes with reproducible methodology.

## Contributing

Contributions are welcome for documentation, localization, dashboard accessibility, tests and research-methodology review. The public showcase layer is MIT licensed (see [`LICENSING.md`](LICENSING.md)); by opening an issue or pull request you confirm you have the right to contribute and agree that your contribution may be included under the MIT License. Do not include personal financial data, credentials or private infrastructure details in issues or pull requests.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`SECURITY.md`](SECURITY.md).

## License

The public showcase layer in this repository is licensed under the **MIT License**; see [`LICENSE`](LICENSE) and [`LICENSING.md`](LICENSING.md). Copyright (c) 2026 BIA Maintainer. The private core (engine, strategies, research ledger, real paper state, AI portfolio implementation and private prompts) is not part of this repository and remains proprietary, all rights reserved.

## Attribution and acknowledgments

No third-party source code was copied into BIA Engine. Two MIT-licensed repositories were inspected as read-only references for research ideas (`Carm1ne6/quant-strategies`, `Jakeschincariol/day-trader-skill`); attribution and the full list of referenced research papers are in [`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md). Data sources mentioned by the private engine are Yahoo Finance, FRED, the US Treasury and SEC EDGAR. Local inference uses Ollama with Qwen and gpt-oss model families; no affiliation or endorsement is implied.

## Disclaimer

BIA Engine is an independent research and educational project, not a regulated investment service, not a broker, and not a profitable trading system. Paper results and historical simulations do not predict future returns. Every number in the public demo is synthetic. Nothing in this repository is investment, tax or legal advice.
