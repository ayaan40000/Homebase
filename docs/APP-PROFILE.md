# HomeBase — app profile (Pocket App System v1.0)

How HomeBase applies the shared frontend system in `docs/frontend-system/`.
Read `CLAUDE.md` (the project brief: scope, scoring, data pipeline, guards)
first, then the system's `README.md` and `MAINTAINING.md`, then this file.
`docs/DESIGN.md` and `docs/UX-REDESIGN.md` remain the detailed visual and
layout specs.

- **Live:** https://ayaan40000.github.io/Homebase/ (case-sensitive, base path `/Homebase/`).
- **Stack:** Vite + React 19 + TypeScript. Build with `npm run build` (runs `tools/make-icons.mjs`, then `tsc -b`, then `vite build`, output in `dist/`). GitHub Actions builds the Rust scorer, scores the listings, builds and deploys. The service worker is `public/sw.js`. **Bump `CACHE` (currently `homebase-v4`) when the shell changes.**
- **Identity, "Meridian Dark":** dark only (`color-scheme: dark`, status bar `black`). Brass and teal on a blue-black base, with Space Grotesk for titles, Inter for text and JetBrains Mono for numbers and codes. The one memorable element is the meridian score ring and the brass-to-teal meridian line.

## Zones

| Zone | Files | Who edits |
|---|---|---|
| SHELL | `index.html`, `src/index.css` (tokens in `:root`; the "Pocket App layer" block at the end), `src/App.tsx` (TABS, router, views), `src/main.tsx`, `public/sw.js`, `public/manifest.webmanifest` | UI work only |
| DATA | `data/listings.json` (via `tools/sync_data.py`), `data/delta*.json`, `data/coverage.json`, `src/data/*.json`, `src/data/charter.ts` cycle data, `scorer/weights.json`. `scored.json` is **generated** and never hand-edited | the Sunday and Wednesday runs |
| VIEW | `src/components/*.tsx` | adding or reshaping a page or part |

## Tokens (role → HomeBase variable, `src/index.css :root`)

bg `--bg` · surface `--panel` · surface-2 `--panel-2` · raised `--bg-raised` · line `--line` / `--line-soft` · ink `--text` · ink-2 `--text-2` · ink-3 `--text-3` · accent `--teal` (actions `--teal-deep`) · second brand (marks and stamps only) `--brass` · title colour `--cream`. Score-band and area colours are in `docs/DESIGN.md` §2.

## Views and navigation (5 tabs, which is the maximum)

| Tab | `View` | Deep link |
|---|---|---|
| Home (pulse + Top 5) | `home` | `#home` |
| Explore (cards or table, search, filters, sorts) | `explore` | `#explore` |
| Changes (run delta) | `changes` | `#changes` |
| Schools (charter panel) | `schools` | `#schools` |
| Areas → **Area scores** | `areas` | `#areas` |
| Areas → **Coverage audit** ("Beyond the watch") | `coverage` | `#coverage` |

Coverage left the tab bar on Dec 1, 2026 and is now the second section of
Areas, behind the `.seg-switch`. The Areas tab stays highlighted while it is
open. The router is in `App.tsx`: `VIEWS`, `switchView()` (pushes
`#view`), and a `popstate` listener for Back.

## Adding things

- **A new view:** add it to the `View` type and `VIEWS` in `App.tsx`. If it is a peer of an existing tab, make it a section of that tab (like Coverage under Areas). Only replace a tab if the owner agrees, because the bar is full. Add a `scrollMem` key, a `{view === 'x' && …}` block using `.view` with a `.view-header` (title plus a short mono meta line), and bump the cache.
- **A field on every home:** add it to `data/listings.json` through the canonical pipeline (never by hand), to `src/lib/types.ts`, and then to the detail view first. The card face (`HomeCard.tsx`) only gets it if it changes a decision, and missing values render "Not listed".
- **A filter or sort:** extend `Filters` and `QUICK_LABELS` / `SORT_LABELS` in `App.tsx` and the filter sheet in `ControlDeck.tsx`. The active-filter chips and the count update automatically.

## Layout rules learned the hard way

- **A value beside a title must be able to wrap or drop a line.** `.change-detail` used `flex: none`, so long price-change text crushed the address (fixed Dec 1, 2026). Rows like this use `flex-wrap: wrap`, with a `flex-basis` on the title side.
- KPI tiles on phones are `flex: none` (natural width), so a longer label never spills.

## Checks before push

```bash
python3 tools/check_consistency.py            # data guard — must PASS (CLAUDE.md)
npm run build                                 # needs src/data/scored.json (CI generates it; locally run the scorer)
node docs/frontend-system/ui-check.cjs        # serves dist/ at /Homebase/; must end "ui-check: all passed"
```
To produce `src/data/scored.json` locally: `cargo build --release --manifest-path scorer/Cargo.toml && ./scorer/target/release/homebase-scorer --in data/listings.json --out src/data/scored.json --weights scorer/weights.json`. Do not commit that local copy, because CI writes `data/scored.json`.

## Never

No scope changes (ZIPs, band, exclusions) without the owner. No hand-edited
scores or Book notes. Estimates are never presented as Book figures.
Everything else in `CLAUDE.md` → Boundaries applies.
