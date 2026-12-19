# Brand guidelines

[English](BRAND_GUIDELINES.md) | [Magyar](hu/BRAND_IRANYELVEK.md)

## Product identity

**BIA Engine** is a local-first quantitative research and autonomous paper-trading platform.

Tagline: **Research. Execute. Evolve.**

BIA Engine is the product name. The BIA acronym is not forced into an expansion. The public positioning is a serious modern fintech product: obsidian and graphite surfaces, refined electric blue and violet accents, crisp sans-serif typography, tabular numbers and restrained, purposeful data visualization.

## Voice

- Calm, specific and evidence-first. Plain factual sentences without hype.
- State status explicitly: implemented, tested, experimental or planned.
- Never claim profit, proven alpha or production readiness without evidence.
- English is the international default. Hungarian is a complete alternative.
- Machine-readable identifiers, numbers and enums stay language-neutral.

## Logo system

Files in `assets/brand/`:

- `logo/bia-mark.svg`: primary geometric mark on a dark rounded square.
- `logo/bia-mark-inverse.svg`: standalone mark for alternate containers.
- `logo/bia-logo-dark.svg`: horizontal lockup for dark surfaces.
- `logo/bia-logo-light.svg`: horizontal lockup for light surfaces.
- `logo/bia-wordmark.svg`: wordmark only.
- `logo/favicon.svg`: favicon mark (also inlined as a data URI in the dashboard).

The mark is an original geometric "B" core (a vertical rail with two stacked allocation chambers) paired with an electric-blue forward chevron. Together it reads as a portfolio engine in motion.

Usage rules:

- Minimum mark size: 24 px digital.
- Keep clear space around the mark equal to at least half the mark width.
- Use the dark lockup on obsidian/graphite surfaces and the light lockup on white surfaces.
- Do not stretch, rotate, add extra gradients, add drop shadows or place the mark on busy imagery without a solid backing.
- Keep the composite "BIA Engine" wordmark and mark together in public presentation.

## Color palette

| Token | Hex | Role |
|---|---|---|
| Canvas | `#080A10` | Page background |
| Secondary canvas | `#0B0E15` | Banded sections, secondary background |
| Surface | `#10141D` | Cards and panels |
| Elevated surface | `#151A25` | Hover states, secondary surfaces |
| Border | `#242B39` | Borders and dividers |
| Ink | `#F4F6FC` | Headings and primary values |
| Text | `#D5DCE8` | Body text |
| Secondary text | `#A5AEC0` | Supporting prose |
| Muted | `#788397` | Metadata and labels |
| Indigo | `#7C8CFF` | Primary accent, links, active navigation |
| Violet | `#A78BFA` | Secondary accent, AI layer |
| Emerald | `#36D399` | Positive values and healthy states |
| Red | `#F87171` | Negative values and failures |
| Amber | `#FBBF24` | Warnings and demo labeling |

Color never carries meaning alone: positive and negative values include signs; statuses use text labels. Contrast targets: 4.5:1 for body text, 3:1 for large text and UI boundaries.

## Typography

Self-contained system stacks (no external web fonts):

- Display and headings: `"Inter", "Segoe UI Variable Display", "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif`.
- Body and UI: `"Inter", "Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif`.
- Identifiers and code: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`.

Hero headings use tight tracking and weight 750-800. Numeric values use tabular numerals. Body text is at least 13 px in dense tables and 14-15 px in prose; labels use small tracked uppercase only for navigation groups, table headers and status chips.

## Layout and components

- Product/dashboard uses an app shell: shared sticky top bar with freshness and system status, an eight-view left navigation on desktop and horizontal view navigation on mobile, max content width 1600 px.
- The private terminal groups eighteen sections into eight views: Overview, Portfolio Arena, AI Arena, Market Radar, Research Lab, Risk and Costs, Reports and System. The landing page uses a centered product hero, capability strip, public/private boundary, bento showcase, six-step operating flow, research evidence and a focused final call to action.
- Cards have 12-14 px radius, a single subtle border and restrained shadows. No heavy gradients, no glassmorphic panels, no neon glow.
- Tables sit in rounded bordered scroll containers; headers are muted uppercase small labels; numeric columns are right aligned; hover is subtle.
- Chips and badges are compact rectangles or pills and never rely on color alone.
- Focus ring: 2 px solid electric blue with 2 px offset. Interactive targets are at least 44 px on touch layouts.
- Motion is minimal: short 150 ms hover/focus transitions; `prefers-reduced-motion` disables transitions.

## Dashboard identity

The dashboard implements the tokens in `assets/brand/design-tokens.css` through CSS variables. It is dark-first by design. The public demo is labeled **DEMO** in the top bar and banner; the production dashboard has no DEMO badge. The architecture diagram uses electric blue for deterministic flow, violet for the local AI layer and amber for the untrusted-to-validated boundary.

## Imagery

- Use real screenshots of the built demo, labeled as synthetic demonstration data.
- Prefer inline SVG and vector assets. Keep files lightweight.
- Do not use stock photos, generic AI imagery, robot mascots or fabricated metrics.
- Banner and social assets use a real screenshot of the synthetic demo interface, labelled as synthetic demo data. No fabricated profit charts are used.

## Asset inventory

| Asset | File | Size |
|---|---|---|
| GitHub hero banner (dark) | `banners/github-hero.png` | 1600 x 420 |
| GitHub hero banner (light) | `banners/github-hero-light.png` | 1600 x 420 |
| Social preview (dark) | `social/social-preview.png` | 1280 x 640 |
| Social preview (light) | `social/social-preview-light.png` | 1280 x 640 |
| Architecture diagram | `diagram/architecture.svg` | 1400 x 820 |
| Design tokens | `design-tokens.json`, `design-tokens.css` | |
| Screenshots | `screenshots/*.png` | 1440, 768 and 390 px captures of all main views |
