# Architecture

[English](ARCHITECTURE.md) | [Magyar](hu/ARCHITEKTURA.md)

BIA Engine separates deterministic accounting, research evidence, presentation and optional AI advice into layers with explicit trust boundaries. The public repository contains the presentation layer, documentation, brand assets and a synthetic demonstration. The core engine, strategy definitions, research caches, private paper state and deployment scripts stay in a private repository.

## Layers

| Layer | Responsibility | Public here? |
|---|---|---|
| Data | Yahoo Finance adjusted close, FRED macro series, US Treasury fallback yield curve, SEC 10-K watchlist facts | Interface described; code private |
| Data status | Freshness, cache age, stale/fallback/blocked flags written to reports | Interface described |
| Deterministic engine | Market model, signals, costs, FX, no-trade band, paper accounting, metrics | Private |
| Research protocol | Experiment ledger, frozen candidate hash, single-run sealed holdout | Private |
| Reports | JSON artefacts consumed by dashboard, digest, mailer and AI snapshot | Schemas described |
| AI paper portfolios | Deterministic execution and accounting of validated local-LLM decisions; 3 model portfolios plus equal-weight committee | Interface and methodology described; code private |
| Dashboard | Static self-contained bilingual HTML, deterministic labels and formatting | Public (`v9/dashboard.py`, `v9/i18n.py`) |
| AI analyst (optional) | Snapshot export, local Ollama call, deterministic gate, Hungarian localization | Interfaces described; package private |
| Operations | Raspberry Pi systemd timers, loopback static server, LAN reverse proxy | Private |

## Deterministic core rules

These invariants keep the paper results honest and are enforced by tests in the private repository:

- **No look-ahead.** A signal computed at close `t` is executed at close `t+lag` and earns from the following bar.
- **No hidden leverage.** Long-only, no shorting, gross exposure at most 100%. Position sizing inside the 8% no-trade band is renormalized. A bug that let band trading exceed 100% gross was fixed and the affected grids remain marked invalid in the ledger.
- **HUF base.** Prices and FX are converted to HUF. Signals are computed on HUF-denominated total-return series.
- **Explicit costs.** Trading costs are scenario assumptions (low, mid, high), not broker quotes. The model includes bps, a minimum fee and an FX spread for non-HUF instruments.
- **Append-only forward state.** Paper portfolio NAV and signals are written once per day and never rewritten.

## Reports and contracts

The dashboard reads JSON report files; it never changes them. Missing or malformed files render a localized "no data" state instead of crashing.

| File | Content |
|---|---|
| `reports/paper_summary.json` | Portfolio NAV, returns, drawdown, cost drag, turnover, targets, execution mapping, suspended list |
| `reports/regime.json` | Market regime label, rule, VIX, yield curve, trend and FX indicators |
| `reports/research_summary.json` | Experiment counts, invalidated grids, frozen hash, sealed holdout results |
| `reports/alternatives.json` | Asset-class histories in HUF |
| `reports/watchlist.json` | Watchlist prices, status tags, SEC fundamentals and valuation |
| `reports/lab_summary.json` | Deterministic research lab configurations, benchmarks and tax hurdle |
| `reports/ai_analyst.json` | Validated local AI report; shown only when schema, `ok` and `validation.ok` are true |
| `reports/ai_portfolios.json` | Forward AI paper portfolios: NAV, weights, cash, costs, trades, pending/blocked status, benchmarks |
| `reports/ai_market.json` | Read-only market snapshot used by the PC-side local models (features, regime, macro, constraints) |
| `reports/macro_data_status.json` | Per-series source, cache age, last observation, stale and fallback flags |
| `reports/last_run.json` | Daily job status |
| `state/<id>/nav.csv`, `state/<id>/signals.jsonl` | Append-only paper portfolio evidence |
| `ledger/experiments.jsonl` | Frozen research ledger |

## Dashboard rendering

`v9/dashboard.py` builds one static HTML document with inline CSS, inline SVG and no external requests. `v9/i18n.py` holds every UI string as an English/Hungarian pair with matching format placeholders.

- `render(root, lang="hu")` produces a single-language document. Hungarian remains the default for the existing private Pi deployment.
- `render_bilingual(root, default_lang="en")` produces one document with an English pane and a Hungarian pane, rendered by the same generator, plus an EN/HU selector. English is visible by default. The choice is stored in `?lang=` and `localStorage`.
- Each pane has prefixed element IDs and its own sticky navigation so anchors never collide.
- Numbers, currency and dates use locale-aware formatters: `1,234,567.89` / `HUF 976,237` / `Dec 18, 2026` in English; `1 234 567,89` / `976 237 Ft` / `2026. 12. 18.` in Hungarian.
- Report data may provide optional `<field>_en` and `<field>_hu` variants; a deterministic catalogue maps known report labels. Free-form report text is escaped with `html.escape`.
- The demonstration build adds a prominent synthetic-data banner and badge in both languages.

The language split is deliberate: the same generator and the same report values feed both languages. Localization never changes numbers, identifiers, allocations or validation status.

## Local AI pipeline

The optional analyst is a separate package on a PC. It reads a read-only snapshot, calls a local Ollama model, validates the JSON with a deterministic gate, and optionally writes a validated report. A failed validation is archived as a failed report and is never displayed as a decision. Three local models can also manage separate paper portfolios behind a deterministic portfolio gate; the Pi executes only validated decisions at the first close strictly after the snapshot date and the decision creation/acceptance timestamp. Details are in [LOCAL_AI.md](LOCAL_AI.md) and [AI_PORTFOLIOS.md](AI_PORTFOLIOS.md).

## Trust boundaries

| Boundary | Untrusted input | Control |
|---|---|---|
| Market data | Third-party price and macro series | Explicit source/status flags; FRED history is never overwritten by fallback data |
| LLM output | Model-generated JSON and free text | JSON schema, risk rules, snapshot-date check, one repair attempt, fail-closed storage |
| Localization | Translated free text | Schema and numeric-integrity checks; canonical decision unchanged |
| Report to HTML | Report fields, including model text | HTML escaping for every data value; catalog HTML is static |
| SSH sync helpers | Remote paths, report fields | Regex allowlists, size cap, validation before any subprocess |
| Public demo | None | Fully static offline file; synthetic data only |

## Language policy

- Internal prompts, structured decisions, machine-readable keys, logs and technical documentation: English.
- User-facing dashboard, investment explanations, e-mail reports and final summaries: Hungarian, rendered deterministically from validated structured decisions.
- English is the default for international demonstrations; Hungarian is a complete alternative, not a partial translation.

## Deployment concept

The private deployment runs the daily deterministic job by systemd timer after the US close. The generated site is served by a static server bound to loopback and exposed only on the LAN behind an authenticated TLS reverse proxy. The Raspberry Pi runs independently of the PC and of the AI step. The deployment contains no broker integration and no order path.
