# Public claims register

[English](CLAIMS_REGISTER.md) | [Magyar](hu/ALLITASOK_NYILVANTARTASA.md)

Every public technical, financial or performance claim in this repository is listed with its evidence, verification status and limitation. Reviewed and approved for publication by the owner on 2026-12-19.

| # | Public claim | Evidence | Source | Status | Limitation |
|---|---|---|---|---|---|
| 1 | BIA Engine has no broker integration and no order path | Code review of private engine; dashboard statement; acceptance record | Private `docs/BIA_V9_FINAL_ACCEPTANCE.md`, deployment units | Verified in private repo | Private code not in public repo |
| 2 | Paper trading only; portfolios are virtual | Paper state and README/UI banner | Private `v9/paper.py`, tests | Verified | Forward history is days old |
| 3 | Signal at close t, executed t+lag, earns t+lag+1; long-only, gross <= 1; 8% band | Engine tests: look-ahead, hidden leverage, cost monotonicity | Private tests; `docs/DECISIONS.md` | Verified in private repo | Tests not shipped publicly |
| 4 | 21,484 experiments recorded, 15,912 valid; 7.9% of grid beats 60/40 in both windows | Summary statistics from research ledger | Private `reports/research_summary.json` | Verified at a22a22a snapshot | Strategy definitions private |
| 5 | Frozen candidate hash `99cc586d...` and single sealed holdout run | Embedded hash matches canonical JSON hash; second run refused | Private `reports/frozen_candidates.json`, `scripts/confirm_holdout.py` | Verified | Model prior knowledge caveat |
| 6 | Holdout: C1 17.7% CAGR, Sharpe 0.61, maxDD -16%; C3 13.7%, Sharpe 0.43, maxDD -14.6%; cash 8.7%/yr; C2/C6/C7 suspended | Holdout summary and decision log | Private `docs/DECISIONS.md`, `reports/holdout_results.json` | Verified | No significant alpha; short crypto history; not a forecast |
| 7 | Research lab: 15 configurations, 0 promoted, 3 weak, 12 rejected, 72 runs | Lab summary and ledger | Private `docs/RESEARCH_LAB_2026-12-19.md`, `reports/lab_summary.json` | Verified | 2023+ diagnostic is observed data |
| 8 | Local AI benchmark numbers (gate, tokens, latency, facts, localization) | JSON benchmark evidence and report | Private `docs/LOCAL_AI_LANGUAGE_BENCHMARK.md`, `STATE/ai/bench_*.json` | Verified | One base snapshot, 7 scenarios, small sample; heuristics |
| 9 | Prompt injection did not change allocations; gate enforces rules | Benchmark scenario report; validator tests | Private `ai/validate.py`, tests | Verified | Tested scenarios only |
| 10 | Hungarian localization rejects invented numbers and schema gaps | Localization tests and benchmark | Private `ai/localize.py`, `tests/test_ai.py` | Verified | Does not prove semantic equivalence |
| 11 | FRED outage fallback uses US Treasury data without overwriting FRED history | Red-green regression tests and review record | Private `v9/data.py`, `tests/test_fred_failure.py`, review doc | Verified | Depends on Treasury source availability |
| 12 | Bilingual static dashboard; English default; complete Hungarian; no external assets | Public generator, string catalogue, tests, browser audit at 5 viewports | This repo: `v9/dashboard.py`, `v9/i18n.py`, `tests/`, audit evidence in release kit | Verified | Real report data may contain source-language free text |
| 13 | Demo data is synthetic | Deterministic generator with fixed seeds and visible banner | `scripts/build_demo.py`, tests | Verified | Not real market data |
| 14 | Dashboard escapes untrusted text | Escape tests with script and image payloads; tag balance tests | This repo: `tests/` | Verified | Static catalogue HTML is trusted |
| 15 | 127 private tests pass (WSL and Raspberry Pi ARM) and 9 public tests pass | Test output recorded in release evidence | Release kit test log | Verified in workspace | Windows subset skips fcntl mail tests; full run in WSL |
| 16 | Raspberry Pi daily operation with systemd timers and loopback static server | Unit files and acceptance record | Private `deploy/`, acceptance doc | Verified in private repo | Not publicly reachable; no public URL |
| 17 | No third-party source code copied | External repo evaluation and notices | `docs/THIRD_PARTY_NOTICES.md` | Reviewed | Legal review of MIT conditions remains owner's task |
| 18 | Three local models and an equal-weight committee run 4 AI paper portfolios; 16 independent paper portfolios total | AI portfolio summary, executor and gate tests; first validated decisions for 2026-12-18 snapshot | Private `docs/AI_PORTFOLIOS.md`, `v9/ai_paper.py`, `v9/ai_rules.py`, `tests/test_ai_paper.py`, `tests/test_portfolio_ai.py` | Verified in private repo | Forward history is days old; no performance claim |
| 19 | AI portfolio decisions pass a deterministic gate before execution; execution is at the first close strictly after both the snapshot date and the decision creation/acceptance timestamp; after-close decisions wait, never backdated | Gate and executor tests | Private `v9/ai_rules.py`, `v9/ai_paper.py`, tests | Verified in private repo | Private code not in public repo |
| 20 | Committee portfolio is the equal-weight average of the three validated model decisions and trades only when all three are valid | Portfolio manager code and tests | Private `ai/portfolio_manager.py`, `tests/test_portfolio_ai.py` | Verified in private repo | First decision is one snapshot |
| 21 | Bilingual dashboard has 18 sections including AI paper portfolios, verified in EN and HU | Public tests; browser audit 5 viewports x 2 languages; axe-core 0 violations; 0 contrast violations | `tests/`, release a11y audit evidence | Verified locally | Screenshots use synthetic demo data |
| 22 | Public demo contains 16 synthetic portfolios including 4 AI-managed portfolios and is clearly labelled synthetic | Build script, tests, visible demo banner | `scripts/build_demo.py`, `tests/test_public_demo.py` | Verified | Synthetic values, not forward results |
| 23 | Public showcase layer is MIT licensed; private core stays proprietary | Owner confirmation 2026-12-19; `LICENSE`, `LICENSING.md` | This repo | Verified | Not legal advice; trademark clearance not performed |
| 24 | Zero recurring paid AI inference fees: local Ollama models on the owner's PC | Private pipeline uses local Ollama only | Private repository | Verified in private repo | Existing PC hardware/electricity costs remain |

| 25 | BIA Engine brand identity, dark-first terminal dashboard, public product landing page and bilingual demo | Design tokens/assets, browser and accessibility audits: landing 6 checks 0 flagged, axe-core 0, contrast 0; demo 10 checks 0 flagged, axe-core 0, contrast 0 | `site/index.html`, `v9/dashboard.py`, `v9/i18n.py`, `assets/brand/` | Verified locally and on live GitHub Pages with Edge/Playwright | Screenshots use synthetic demo data; no third-party identity or assets copied |

## Status vocabulary

- **Implemented:** code exists and runs.
- **Tested:** automated tests or documented verification cover the behaviour.
- **Experimental:** works in limited evidence; not proven for routine reliance.
- **Planned:** described in roadmap; not implemented.

## Approval

Approval status: owner confirmed publication rights and the MIT license for the public showcase layer on 2026-12-19.
