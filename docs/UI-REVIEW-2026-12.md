# HomeBase — UI review, Dec 1, 2026

Reviewed on a 390×844 and a 360px phone viewport against
`docs/frontend-system/REVIEW-CHECKLIST.md` (0 broken · 1 website-like ·
2 app-like). HomeBase was already the most app-like of the four boards. Its
problems were density and small type, not structure.

## Why the UI felt bad

| Area | Before | Why it hurt |
|---|---|---|
| Navigation | 1 | **Six** bottom tabs, above the usual 5-tab maximum. Each label was squeezed to 11px, and Coverage (a one-time audit) took a permanent slot. There were no deep links, so Back left the app. |
| First screen | 1 | The KPI strip snapped flush against the screen edge (its first label was cut to "OMES TRACKED"), and the labels were 10px monospace capitals. |
| Type | 1 | Small caps-and-mono labels everywhere: eyebrows, ring bands, chips and Book captions at 10–11px. It looked technical but read slowly on a phone. |
| App-ness | 1 | No `viewport-fit=cover` (so the safe-area padding on the tab bar did nothing on iPhone), no Apple standalone tags, and no `color-scheme`. |
| Layout | 2 | No sideways scroll. The cards, sheet and filter sheet are well built. |
| Density | 1 | Top 5 rows truncate the addresses hard ("3322 Aegean Dr, Mis…") because the Composite pill takes about 110px. The Coverage header meta was a long run-on string. |

## What changed (Dec 1, 2026)

- **5 tabs:** Coverage moved under **Areas** behind an "Area scores | Coverage audit" switch. The Areas tab stays lit for both.
- **Deep links:** `#home #explore #changes #schools #areas #coverage`, with Back between views.
- **KPI strip:** the first tile now sits at the 16px gutter, and labels are in sentence case at 12px.
- **Type floor:** every label is 11px or larger (most 12px), and tab labels are 12px.
- **Head:** `viewport-fit=cover`, `color-scheme: dark`, and Apple and Android standalone tags with a `black` status bar.
- **Touch polish:** press states, `touch-action: manipulation`, 16px inputs, and reduced motion turns everything off.
- Shorter Coverage header meta. Service worker bumped to `homebase-v3`.
- `ui-check` passes on all 6 views at 360 and 390px.

## Next steps (owner's call)

1. **Top 5 rows:** drop the Composite pill to a second line, or show only the number, so addresses get the full width.
2. **Explore cards:** the face carries a ring, a band word, Book, a $/sqft line, specs, and New/Price-cut chips. Consider moving $/sqft into the specs line.
3. Collapse the "How scoring works" link and the info button into one entry point.
