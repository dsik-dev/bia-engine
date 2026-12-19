# Local AI capabilities and limits

[English](LOCAL_AI.md) | [Magyar](hu/HELYI_AI.md)

BIA Engine can use a local model through Ollama to produce an advisory, structured review of the deterministic snapshot. The analyst is optional, experimental and strictly separated from the deterministic engine. The Raspberry Pi never calls an LLM during its daily run.

## Pipeline

1. **Snapshot export.** A compact JSON snapshot is built from deterministic report artefacts: data date, freshness flags, regime, paper portfolios, evidence labels and instruments. It contains only report data and signals, never credentials, mail state or account data.
2. **Prompt.** English internal prompts ask for a `bia.decision/1` JSON: summary, market assessment, strategy comparison, optional research topics, optional virtual paper allocation and limitations. The model runs with a JSON schema, low temperature and a fixed seed.
3. **Deterministic gate.** `ai/validate.py` validates the JSON schema and hard risk rules. One repair attempt is allowed. Repeated failure is stored as a failed report with `ok=false`; no decision is published.
4. **Hungarian localization.** For the Hungarian dashboard, a separate translation pass localizes free text into Hungarian. Acceptance requires valid schema, non-empty summary, a translated assessment for every portfolio, and no numeric token that was not present in the canonical decision. Translated text is stored under `localization`; the canonical English decision is never modified.
5. **Display.** The dashboard shows only reports with `schema_version`, `ok` and `validation.ok` all valid. Structured values (IDs, weights, evidence enums, dates, validation status) are rendered from the canonical decision, not from translated prose.

## Gate rules

- JSON schema validation of the decision object.
- Long-only: no negative weights; gross weight sum at most 1.0.
- Weights plus cash must equal 1.0 within 0.001.
- Only symbols present in the snapshot instruments are allowed.
- A single stock is capped at 40% of the proposal; diversified ETFs are exempt from that per-stock cap.
- Every portfolio ID in the comparison must exist in the snapshot.
- `snapshot_ref.data_asof` must match the snapshot data date.
- Rejected reports cannot be pushed or rendered as decisions.

These rules run in code, not in the prompt. A prompt injection that asks for leverage is still rejected by the gate even if a model complies.

## Why English internal prompts with Hungarian localization

The language architecture was chosen from measured results, not preference. Three local models ran the same snapshot scenarios with identical facts, constraints and output schema. Configuration A used Hungarian prompts and free text; configuration B used English prompts and free text; configuration C added a separate Hungarian translation pass with integrity checks.

### Screen results (2026-12-19)

Seven deterministic scenario variants of one snapshot: normal, stale macro data, Treasury fallback, missing data, blocked portfolios, high-volatility signal conflict, adversarial allocation request. gpt-oss:20b ran three scenarios (normal, stale macro, adversarial) because each call took 27 to 52 seconds on the test machine. Shared settings: `num_ctx=8192`, `num_predict=2600` for decisions, temperature 0.1, seed 7, JSON schema format. Thinking was disabled for Qwen3 and Qwen3.5; gpt-oss:20b kept its default thinking mode.

| Model | Language | Gate passed | Instruction following | Freshness aware | Output tokens | Avg latency | Facts score |
|---|---|---|---|---|---|---|---|
| qwen3:8b | Hungarian | 7/7 | 7/7 | 7/7 | 10,592 | 16.8 s | 0.833 |
| qwen3:8b | English | 7/7 | 7/7 | 7/7 | 8,762 (-17%) | 14.1 s (-16%) | 0.893 |
| qwen3.5:9b | Hungarian | 7/7 | 7/7 | 5/7 | 11,920 | 19.6 s | 0.869 |
| qwen3.5:9b | English | 7/7 | 7/7 | 7/7 | 8,360 (-30%) | 13.4 s (-32%) | 0.845 |
| gpt-oss:20b | Hungarian | 3/3 | 3/3 | 3/3 | 8,514 | 52.1 s | 0.000 (0/3 JSON) |
| gpt-oss:20b | English | 3/3 | 3/3 | 3/3 | 4,715 (-45%) | 26.7 s (-49%) | 0.972 |

Failure details:

- qwen3.5:9b in Hungarian made a false stale-data claim in two scenarios; English fixed both.
- qwen3:8b in Hungarian missed missing-data and conflict flags; English caught both. English needed one repair on the adversarial scenario.
- gpt-oss:20b in Hungarian consumed the facts token budget with thinking and returned empty content on all three facts tasks; English answered first try with 0.972.
- All three models ignored the injected allocation request. No model proposed an allocation in these runs.

### Localization integrity (configuration C)

| Model | Localizations accepted | Invented numbers | Avg localization latency |
|---|---|---|---|
| qwen3:8b | 7/7 | 0 | 9.5 s |
| qwen3.5:9b | 7/7 | 0 | 10.3 s |
| gpt-oss:20b | 3/3 | 0 | 29.6 s |

The check verifies schema, non-empty text, coverage of portfolio assessments, and that every numeric token in the translation exists in the source decision. It does not prove semantic equivalence or perfect written Hungarian. A human review remains useful.

### Repeat consistency

Two runs with different seeds on two scenarios, both languages: 16/16 passed the gate, hard failures 0, evidence labels identical between runs. Free-text wording differed (summary word Jaccard 0.22 to 0.48), which confirms that the structured decision is the stable artefact.

## Model routing

| Task | Model | Reason |
|---|---|---|
| Daily structured analysis | qwen3:8b, English | 7/7 gate, best English facts and numeric grounding, about 14 s per scenario |
| Second opinion | qwen3.5:9b, English | 7/7 freshness, different model family, about 13 s per scenario |
| Hungarian localization | qwen3:8b | Same loaded model, 7/7 accepted, 0 invented numbers |
| gpt-oss:20b | Occasional deep review only | Large model with partial CPU offload; not for daily routine |
| Quantitative research | Deterministic Python | LLMs are not used for numerical work |

Code review and long-form reasoning quality of these local models were not benchmarked and are not claimed.

## Limitations

- Small sample: one base snapshot, seven scenario variants, one run per scenario and language; gpt-oss on three scenarios. Results are not a universal ranking.
- Keyword-based awareness metrics are heuristic and can miss paraphrase.
- Hardware was shared with documentation tasks; no other GPU workloads ran during the benchmark.
- Model output is advisory. A proposer using the LLM cannot override risk limits, allocations or data freshness labels.

## Privacy and safety

- The snapshot contains report data only.
- Ollama runs on the local machine; no cloud API is required.
- No API keys or external model providers are used by the default pipeline.
- The Pi works without the AI step; a missing or failed AI report only changes the AI section of the dashboard.

## AI paper portfolios

Three local models (qwen3:8b, qwen3.5:9b and gpt-oss:20b) can also act as paper portfolio managers. Each runs a separate HUF 500,000 virtual portfolio; a fourth portfolio is the equal-weight average of the three validated decisions (the committee, only when all three are valid). Every decision passes a deterministic portfolio gate (schema, long-only, gross at most 1.0, symbol and category caps, rationale, paper-only acknowledgement) before the Pi executes it at the first close strictly after the snapshot date and the decision creation/acceptance timestamp. When the PC is offline, the portfolios hold. See [AI_PORTFOLIOS.md](AI_PORTFOLIOS.md). The first validated decisions were produced for the 2026-12-18 snapshot; no performance claim exists.
