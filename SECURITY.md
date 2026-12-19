# Security policy

[English](SECURITY.md) | [Magyar](docs/hu/BIZTONSAG.md)

## Reporting a vulnerability

Please report security issues privately through GitHub Security Advisories for this repository if available, or contact the maintainer through the GitHub profile associated with the repository. Do not include credentials, personal account data or production infrastructure details in a public issue.

Include a clear description, reproduction steps and the affected file or page. You will receive an acknowledgment when the report is reviewed.

## Scope

In scope:

- The static bilingual dashboard generator in `v9/dashboard.py` and `v9/i18n.py`.
- The demo builder `scripts/build_demo.py` and generated demo files.
- Stored or reflected cross-site scripting through report fields rendered by the dashboard.
- Leakage of untrusted model or report text without HTML escaping.

Out of scope:

- The private production deployment, private network and private research data are not part of this repository.
- Third-party services named in documentation.

## Security model

- The public demo is a static offline HTML file with no network requests, no external assets and no server-side code.
- The AI output path in the full system treats every model output as untrusted input. Output must pass a JSON schema and deterministic risk rules before it can be stored as a decision or displayed.
- Localization is integrity-checked and never alters numbers, identifiers or validation status.
- All report-sourced text displayed by the dashboard is passed through HTML escaping. Catalogue HTML is static and trusted.
- No credentials, tokens, SSH keys, `.env` files or personal account data belong in this repository.
- The system has no broker integration and no order functionality.

## Supported versions

This is a research preview. Security fixes target the latest public state of this repository.
