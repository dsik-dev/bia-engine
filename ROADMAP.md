# Roadmap

[English](ROADMAP.md) | [Magyar](docs/hu/UTITERVEZET.md)

This roadmap separates shipped work from planned work. Planned items are not implemented and are not claimed as features.

## Now (in progress)

- **Forward paper evidence.** Let the 16 independent paper portfolios (including the 4 AI-managed portfolios and the committee) and forward-only experiments accumulate history. Checkpoints at 30, 90, 180 and 365 days. Demotion rules are fixed in advance. Current history is days old and is not evidence.
- **Public presentation quality.** Keep the bilingual dashboard accessible, responsive and dependency-free; fix issues found by browser and contrast audits.
- **Documentation accuracy.** Keep the claim register traceable to evidence files and tests.

## Next (planned, not started)

- **Human review of the local AI analyst and AI portfolios.** Add a review loop for generated free text and AI portfolio decisions, including a Hungarian readability check, before any wider use. The benchmark sample and forward histories are too small for broader claims.
- **Watchlist enrichment.** Quarterly SEC XBRL facts with offline fixtures for the informational watchlist.
- **Broker cost verification.** Update cost assumptions from published, dated fee schedules where they can be verified. Costs stay assumptions, never promises.
- **Accessibility and localization contributions.** Extend keyboard, contrast and screen-reader testing; invite native-speaker review of Hungarian terminology.

## Later (exploratory)

- **Community edition packaging**, with the public showcase layer MIT licensed and the private core proprietary. The presentation layer, demo and docs are the public layer; strategy implementations and research data stay private.
- **Additional reproducible research notes** explaining rejected hypotheses as clearly as accepted ones.
- **Model benchmark expansion** with more snapshots and repeated runs, including code-review tasks only after a dedicated benchmark exists.

## Non-goals

- Real broker execution, live orders or money movement.
- Leverage, short selling or derivatives.
- Profit promises, performance advertising or investment advice.
- Publishing private research results, personal account data or production infrastructure details without explicit owner approval.
