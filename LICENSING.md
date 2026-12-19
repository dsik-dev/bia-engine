# Licensing and intellectual property status

[English](LICENSING.md) | [Magyar](docs/hu/LICENCIAZAS.md)

## Current status

The public showcase layer in this repository is released under the **MIT License**. The full license text is in [LICENSE](LICENSE). Copyright (c) 2026 BIA Maintainer.

The private core is **not** part of this repository and remains proprietary, all rights reserved. It includes the deterministic engine, strategy definitions and parameters, research ledger, real paper-portfolio state, AI portfolio management implementation, private prompts, production configuration and personal financial data.

On 2026-12-19 the owner confirmed that the public showcase content is original work, that no employment or contractual intellectual-property obligation prevents its publication, that MIT applies to this public showcase layer, and that the public copyright holder and author identity is `BIA Maintainer`.

No source code from third-party repositories was copied into BIA. See [docs/THIRD_PARTY_NOTICES.md](docs/THIRD_PARTY_NOTICES.md). The MIT license grants rights only to the files in this repository; it does not grant rights to third-party model weights, market data, names or marks.

## Open-core model

- **Public showcase layer (this repository):** documentation, brand assets, synthetic demo, bilingual dashboard renderer and its tests. Licensed under MIT.
- **Private core:** deterministic engine, strategy definitions, research ledger, real paper state, AI portfolio implementation and private prompts, production configuration. Kept proprietary with all rights reserved.
- **Commercial options preserved:** support, hosted deployment, premium modules, commercial licensing and dual licensing can be added later without relicensing the private core.

## Scope and third-party considerations

1. **Third-party licenses.** Two MIT-licensed external repositories were inspected read-only. No code was copied. If code is ever copied, MIT copyright notices and the carve-out for WorldQuant formula text must be respected.
2. **Data licenses and terms.** Yahoo Finance, FRED, US Treasury and SEC EDGAR data have their own terms of use. The public demo uses synthetic data only. Do not redistribute cached third-party market data without checking those terms.
3. **Model licenses.** Ollama model families (Qwen, gpt-oss, Llama) carry their own licenses. BIA documentation does not redistribute model weights.
4. **Trademarks.** "BIA" is a crowded acronym in finance and software. This presentation uses the composite device and tagline and does not claim exclusive rights in "BIA" alone. Check trademarks in relevant markets before commercial use or filing. This document is not legal advice.

This document is not legal advice.

## Contribution licensing

Contributions to this public repository are accepted under the MIT License. By submitting a contribution you confirm that you have the right to contribute it and agree that it may be included under the MIT License. The private core is not covered by this repository's license; a separate contributor agreement may be used if dual licensing is later chosen.

## Decision record

- [x] Owner confirmed publication rights and the absence of restricting employment/contractual IP obligations (2026-12-19)
- [x] Public showcase license: MIT
- [x] Private core terms: proprietary, all rights reserved
- [x] `LICENSE` file and copyright holder name (`BIA Maintainer`) added
- [x] Third-party notices in the public file manifest
