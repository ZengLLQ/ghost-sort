# GhostSort — Design System Audit

## 1. Inventory of Design Files and Assets Found

| File / Directory | Description | Integrity / Status |
|------------------|-------------|--------------------|
| `DESIGN.md` | Origin-inspired visual philosophy, component guides, tokens summary, elevation, layout, and Do's/Don'ts | Complete. Documented dark gallery aesthetic, 3-voice typography, and color tokens. |
| `tokens.json` | Design Tokens specification (Colors, Typography steps, Font Families, Spacing, Radii, Shadows) | Valid JSON. All color codes well-formed (`#2e2e2e` for graphite). |
| `variables.css` | CSS Custom properties defining root theme | Syntax issue detected on line 99: `--surface-graphite-card: #2e2e2;` (missing 6th hex digit). Normalized to `#2e2e2e`. |
| `theme.css` | Tailwind v4 @theme configuration | Valid CSS. Same core color, font, spacing, and radius tokens. |
| `Roboto_Mono/` | Google Fonts repository of Roboto Mono (.ttf variable and static weights) | 14 static TTF weights available (Regular, Medium, Bold, Light, Thin, SemiBold, Italic variants) plus VariableFont files. Available for local bundle loading into Qt QFontDatabase. |
| `assets/` | Target application asset directory | Created for GhostSort SVG icons and brand assets. |

## 2. Core Color System & Normalization

All design files point to a coherent palette:
- **Obsidian (`#0f1011`)**: Primary application canvas and window background.
- **Abyss (`#090a0b`)**: Recessed dark container, sidebar, and selected section background.
- **Graphite (`#2e2e2e`)**: Elevated card surface, tables, and inspection panels.
  - *Normalization*: In `variables.css` (line 99) and `DESIGN.md` (line 181, 217), `--surface-graphite-card` is listed as `#2e2e2` (5 hex characters). In `tokens.json` line 45, it is correctly defined as `#2e2e2e`. In application theme and Qt stylesheets, this is normalized strictly to `#2e2e2e`.
- **Steel (`#3f4041`)**: Hover, pressed states, borders, and input outlines.
- **Silver (`#cacaca`)**: Inverted high-contrast stat blocks and summary badges.
- **Fog (`#6a6b6b`)**: Muted metadata, disabled states, subtle borders.
- **Ash (`#9f9fa0`)**: Secondary body copy, file descriptions, path breadcrumbs.
- **Cloud (`#f5f5f7`)**: Primary readable text and high-contrast labels.
- **Pure (`#ffffff`)**: Primary CTA fill and pure white highlights.
- **Void (`#000000`)**: Text on white buttons, deep contrast inputs.
- **Iris Gleam (`#847dff`)**: Signature brand accent for intelligence badges, rule markers, and primary highlight cards.
- **Cyan Signal (`#00b3dd`)**: Technical data signal, progress bars, chart and scan rate indicators.
- **Pale Iris (`#d1c9ff`)**: Subtle tinted tags and soft category washes.
- **Deep Iris (`#4b49aa`)**: Dark violet category badges and accent backgrounds.
- **Orchid Bloom (`#dd90d8`)**: Distinct category tint (e.g., media/images/creative).
- **Periwinkle (`#90b8f0`)**: Auxiliary category tint (e.g., system/archives/installers).

## 3. Typography Architecture

The design system specifies three distinct typographic voices:
1. **Editorial Display Voice**: Lyon Display (weight 300, light). For desktop translation, desktop displays use system high-end serifs with fallback to Georgia / Cambria / Times New Roman when Lyon Display is not installed locally on Windows.
2. **Interface Voice**: Suisse Int'l / Suisse Int'l Trial (weights 300, 400, 500). Primary desktop fallback to "Segoe UI Variable", "Segoe UI", Inter, or system sans-serif.
3. **Technical / Monospace Voice**: Roboto Mono (weights 400, 500). Bundled directly from `Roboto_Mono/static/RobotoMono-Regular.ttf` and `RobotoMono-Medium.ttf` via Qt's `QFontDatabase.addApplicationFont`. Used for file sizes, timestamps, hashes, confidence scores, and path strings.

## 4. Desktop Translation Principles

Origin is a web-first financial experience; GhostSort translates this visual poetry into an ultra-responsive native Windows desktop tool:
- **No decorative web sprawl**: Generous whitespace is tuned for 1200x800 desktop canvas without requiring excessive vertical scrolling.
- **QTableView / QAbstractTableModel**: Dense, high-performance file lists styled with graphite rows, steel separators, and cloud text.
- **No drop shadows**: Pure surface stepping (`#0f1011` → `#090a0b` → `#2e2e2e` → `#3f4041`) preserves crisp, modern Windows rendering.
- **Primary Action**: White fill (`#ffffff`) with black text (`#000000`), radius 8px, crisp hover opacity.
