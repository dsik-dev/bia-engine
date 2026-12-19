# Contributing

[English](CONTRIBUTING.md) | [Magyar](docs/hu/HOZZAJARULAS.md)

Thank you for considering a contribution. This project values evidence, clarity and restraint over volume.

## Ways to contribute

- Report documentation errors, unclear wording or broken links.
- Improve Hungarian or English terminology and translations without changing numbers, identifiers or meaning.
- Improve dashboard accessibility, keyboard navigation, contrast and responsive layout.
- Add tests for the public demo generator, localization catalogue and escaping rules.
- Review the research methodology and point out reproducibility gaps.

## Ground rules

- No real-money trading features, broker integrations, order paths, leverage or short selling.
- Do not add personal financial data, credentials, private IP addresses, hostnames or internal paths to code, demos, screenshots or issues.
- Every technical or financial claim in documentation must be traceable to evidence. Do not describe planned work as implemented.
- Do not describe BIA as profitable, as a regulated investment service or as a production-ready commercial product.
- Keep the demonstration synthetic and clearly labelled.
- The public showcase layer is MIT licensed; see [LICENSING.md](LICENSING.md). By submitting a contribution you confirm you have the right to contribute it and agree that it may be included under the MIT License. The private core is not covered.

## Development workflow

1. Fork the repository and create a focused branch.
2. Keep changes small and reviewable.
3. Run the tests before opening a pull request:

   ```bash
   python -m pytest tests -q
   ```

4. If you change the dashboard generator, rebuild the demo and verify both languages in a browser at 375, 768, 1024, 1440 and 1920 pixel widths:

   ```bash
   python scripts/build_demo.py --out demo
   ```

5. Describe what changed, why, and how it was verified. Include before and after notes for visual changes.

## Style

- Standard library first. Do not add a dependency for something a few lines can do.
- Keep the dashboard self-contained: no external fonts, scripts, images or network requests.
- Escape every untrusted value before inserting it into HTML. Report data and model output are untrusted.
- Keep machine-readable keys, enums and JSON keys language-neutral.
- English and Hungarian strings live side by side in `v9/i18n.py` and must keep identical format placeholders.
- Commit messages should be imperative and specific. Explain why in the body.

## Security

Do not open a public issue for a vulnerability. Follow [SECURITY.md](SECURITY.md).
