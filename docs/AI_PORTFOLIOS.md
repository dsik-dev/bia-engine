# AI paper portfolios and investment committee

[English](AI_PORTFOLIOS.md) | [Magyar](hu/AI_PORTFOLIOK.md)

BIA Engine runs three local LLM models as independent paper portfolio managers, plus an equal-weight committee portfolio built only from their validated decisions. The feature is experimental, paper-only and has no performance claim.

## Portfolios

Each portfolio has HUF 500,000 virtual capital and starts from the same frozen definition (version 1):

| Portfolio ID | Decision source | Benchmark |
|---|---|---|
| `LLM_Q3_8B_v1` | qwen3:8b (local, structured English prompt) | B_vwce |
| `LLM_Q35_9B_v1` | qwen3.5:9b (local, structured English prompt) | B_vwce |
| `LLM_GPTOSS_20B_v1` | gpt-oss:20b (local, structured English prompt) | B_vwce |
| `LLM_COMMITTEE_v1` | equal-weight average of the three validated model decisions, only when all three are valid | B_vwce |

Together with the existing 7 strategy challengers, 5 benchmarks and the experimental ML timing portfolio, the private deployment tracks 21 independent paper portfolios: 13 deterministic and 8 AI-managed (three local models plus the committee in prompt versions v1 and v2). The public demo remains a fixed 16-portfolio synthetic snapshot. Prompt v1.1 adds explicit `action` consistency rules; missing actions are derived deterministically from current holdings and proposed weights and logged in `normalization`, while explicit inconsistent actions are rejected. Any future model, prompt, universe or limit change requires a new versioned portfolio ID; existing state is never rewritten.

Allowed universe (13 instruments): VWCE.DE, CSPX.L, EIMI.L, IDTL.L, CBU7.L, IGLN.L, ICOM.L, IWDP.L, BTC-USD, ETH-USD, VRT, ETN, VST.

## Deterministic gate

Model output is untrusted. Every decision must be valid JSON matching `bia.ai_portfolio_decision/1` and pass deterministic rules:

- long-only, no shorting, no leverage: gross risky weight at most 1.0;
- targets plus cash equal 1.0 within a 0.002 tolerance;
- single stock at most 20%, total stocks at most 30%;
- single crypto at most 15%, total crypto at most 20%;
- only symbols from the allowed universe;
- non-empty rationale (max 1200 characters);
- explicit acknowledgement: paper only, no real orders, deterministic checks apply.

If only budget arithmetic or cap limits fail, a deterministic projection may scale risky weights down (never up, caps can only shrink) and the projection is logged. Unknown symbols, negative or non-numeric values and schema errors are never auto-fixed. Up to two model repair attempts are allowed before failure. Only validated decisions are archived and pushed; the Pi re-validates every decision before execution.

## Deterministic execution and accounting

- A decision with snapshot date `t` executes at the close of the first daily bar strictly after `t` whose close (16:00 America/New_York, DST-aware) is also strictly after the decision's creation and acceptance timestamps. There is no same-bar look-ahead and no backdated execution: a decision created or accepted after a close waits for the next future eligible close. If no valid decision arrives, the portfolio holds.
- Trades below a 2% weight change are skipped. Holdings drift between decisions.
- Costs use the low cost scenario assumptions on current NAV (fee, bps and FX). If cash cannot cover costs, risky holdings are reduced proportionally. Gross exposure never exceeds 100%.
- If no new valid decision exists (for example the PC is offline), the portfolio holds and only marks to market. The Pi never waits for the PC.
- State per portfolio is append-only: specification, NAV history, holdings, applied/rejected decisions and trades. Decisions live in a separate append-only directory.

## Automation

- The Pi daily job builds market features, runs the deterministic executor after the regular reports, and writes `reports/ai_portfolios.json` and `reports/ai_market.json`.
- A PC task can run the three local models through Ollama against a read-only snapshot, validate decisions, compute the committee average when all three are valid, and push only validated decision files. The daily deterministic cycle does not call any LLM.
- A read-only snapshot and decision push use validated identifiers, allowlisted paths and atomic replacement. Repeated triggers for the same snapshot reuse archived validated decisions. The pipeline status (successful run, offline PC, missing model, stale snapshot, rejected decision) is shown on the dashboard and in reports.

## Measurement and evaluation

- The dashboard section "AI portfolios" shows data date, number of AI portfolios, total paper portfolios, mode, evaluability, accounting reconciliation, per-portfolio model, days, NAV, net P&L, return, max drawdown, cash weight, total costs and cost as a share of capital, trade count, current allocation, pending decision status and blocked state, plus four benchmarks.
- Every decision row shows the last execution, the last executed decision and the pending decision, each with target weights, cash, rationale and provenance (attempts, repaired, normalized, raw output hash). The raw model output is archived separately on the PC; only deterministic-gate-validated output executes on the Pi.
- A fair common-window comparison rebases the AI portfolios and benchmarks from the first common close, so shorter histories are not compared against longer benchmark histories. Accounting reconciliation is shown as a chip (OK or explicit error).
- Short histories are labelled as warm-up: before 30 days a return is not treated as evaluable.
- Evaluation checkpoints: 30, 90, 180 and 365 live days. Compare net return, risk-adjusted return, max drawdown, turnover and costs against benchmarks. Any winning claim requires statistical evidence beyond a short window.
- The first validated decisions were produced for the 2026-12-18 snapshot (four v1 portfolios and all four v2 portfolios, including the committee). At audit time the AI portfolios stood at their starting HUF 500,000 with first execution pending. No performance claim exists.

## What is public and what is not

The public repository includes the bilingual dashboard section, a synthetic demonstration with 16 synthetic portfolios, and this methodology. The executor, shared rules, prompt code, decision archive and private paper state remain private. The synthetic demo must not be read as forward performance.
