# Brand guidelines

[English](BRAND_GUIDELINES.md) | [Magyar](hu/BRAND_IRANYELVEK.md)

## Positioning

**BIA: Beyond Investment Algorithms.**

BIA is a premium quantitative research platform for a careful, evidence-first investor. It is not a crypto marketing site, not a signal service and not an AI hype product. The visual system should feel like a research journal rendered in software: calm paper, dark ink, precise rules, restrained brass accents and tabular numbers.

The original name "Bitcoin Investment Assistant" is retired from public-facing use because BIA now covers multi-asset research and local AI analysis, not only Bitcoin. The acronym BIA is retained. Alternative positioning phrases considered: "Autonomous Investment Intelligence" and "Local-first Investment Intelligence". The first is a good descriptor, but "Beyond Investment Algorithms" is more memorable and signals the project's core stance: deterministic evidence first, algorithms second.

## Voice

- Calm, specific, evidence-first.
- Plain factual sentences. No em-dashes in public prose. No hype words.
- State status explicitly: implemented, tested, experimental or planned.
- Never claim profit, alpha or production readiness without evidence and approval.
- English is the default international language. Hungarian is a complete alternative, not a smaller mirror.
- Machine-readable identifiers, numbers and enums stay language-neutral.

## Logo system

Files in `assets/brand/`:

- `logo/bia-mark.svg`: primary mark on ink rounded square.
- `logo/bia-mark-inverse.svg`: inverse mark for light or photographic backgrounds.
- `logo/bia-logo-light.svg`: horizontal lockup for light backgrounds.
- `logo/bia-logo-dark.svg`: horizontal lockup for dark backgrounds.
- `logo/bia-wordmark.svg`: text lockup only.
- `logo/favicon.svg`: favicon mark.

The mark is a geometric "B" built from a vertical allocation rail and three horizontal bands. The top band is brass, the others paper, echoing layered portfolio weights rather than a price chart.

Usage rules:

- Minimum mark size: 24 px digital, 8 mm print.
- Keep clear space around the mark equal to at least half the mark width.
- Use the light lockup on paper or white, the dark lockup on ink or dark photography.
- Do not rotate, stretch, recolor outside the palette, add gradients, add shadows or place the mark on busy imagery without a solid backing.
- Do not add taglines inside the mark.

## Color palette

| Token | Hex | Role | Notes |
|---|---|---|---|
| Ink | `#0F1B2D` | Primary dark, headings, dark backgrounds | High contrast with paper |
| Paper | `#F5F2EC` | Page background, light text on ink | Warm neutral, easy on the eye |
| White | `#FFFFFF` | Cards and tables | |
| Panel | `#F1EEE7` | Secondary surfaces, notes | |
| Petrol | `#0B4F6C` | Primary accent, links, focus ring | Accessible on light surfaces |
| Brass | `#B5851B` | Decorative rules, highlights, brand accent | Large text and graphics only on dark |
| Teal | `#0C6B58` | Positive numbers, success states | Always paired with sign or label |
| Rust | `#B23A2B` | Negative numbers, risk warnings | Always paired with sign or label |
| Slate | `#55636E` | Muted text | Meets contrast on paper and white |
| Line | `#DDD8CE` | Borders and dividers | |
| Warning background | `#FBF4E2` | Notice banners | Border `#D9B25F`, text `#5C4500` |

Color never carries meaning alone: positive and negative values include a plus or minus sign; statuses use text labels and icons.

## Typography

The system is self-contained and uses no web fonts:

- Display and headings: `"Iowan Old Style", "Palatino Linotype", "Book Antiqua", Palatino, Georgia, serif`. Gives a research-journal tone.
- Body and UI: `system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif`.
- Identifiers and code: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`.

Numbers use tabular numerals. Body text is at least 14 px in tables and 15 px in prose. Mobile headings stay at or above 20 px. Avoid all-caps for sentences; small tracked uppercase is limited to labels and navigation chips.

## Layout and components

- Maximum content width 1440 px; generous vertical rhythm between sections.
- Sections use a serif heading and a thin top hairline, matching a printed report.
- Tables sit in rounded bordered scroll containers; headers are muted, uppercase, small tracked labels. The first column is left aligned; numeric columns are right aligned.
- Cards have a single subtle border and small radius (8 to 10 px). No heavy shadows, no glassmorphism, no gradient text.
- Chips and badges are pill shaped and never rely on color alone.
- Focus ring: 2 px solid petrol with 2 px offset. Touch targets are at least 44 px where interactive.
- Motion is minimal; `prefers-reduced-motion` disables transitions.

## Dashboard identity

The dashboard implements the tokens in `assets/brand/design-tokens.css` directly through CSS variables. It is a light research surface by design; banners, social previews and logos have dark variants for dark contexts. The architecture diagram uses the same palette with petrol for deterministic flow and brass for the untrusted AI boundary.

## Imagery

- Use real screenshots of the built demo, always labelled as synthetic demonstration data.
- Prefer inline SVG and vector assets. Keep files lightweight.
- Do not use stock photos, generic AI imagery, glowing brains, robot mascots, fake charts or fabricated metrics.
- Decorative allocation bands are abstract shapes, not performance charts.

## Assets inventory

| Asset | File | Size |
|---|---|---|
| GitHub hero banner (dark) | `banners/github-hero.svg`, `.png` | 1600 x 420 |
| GitHub hero banner (light) | `banners/github-hero-light.svg`, `.png` | 1600 x 420 |
| Social preview (dark) | `social/social-preview.svg`, `.png` | 1280 x 640 |
| Social preview (light) | `social/social-preview-light.svg`, `.png` | 1280 x 640 |
| Architecture diagram | `diagram/architecture.svg` | 1400 x 790 |
| Design tokens | `design-tokens.json`, `design-tokens.css` | |
| Screenshots | `screenshots/*.png` | 1440, 768 and 375 px captures |
