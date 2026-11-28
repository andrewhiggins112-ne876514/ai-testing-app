# Charter Look 4 tray — Void Sheet Continuation (polish pack)

**Accepted gold (Designer 2026-11-28):** `styles/png/17-vacuum-ripple.png` — Vacuum Ripple (exact tray + Note sheet). Assist inherits same DNA.

**Earlier polish pack PNGs:** `png/01-before-live-drift.png` · `png/02-after-void-sheet.png` (superseded for paint by 17).

HTML sources (browser): Shared styles `polish.css`.

| File | Purpose |
|------|---------|
| `01-before-live-drift.html` + `png/…` | **Before** — live visual drift (white Note panel, cyan per-cell rail boxes, Win32 Save/Close). |
| `02-after-void-sheet.html` + `png/…` | **After** — preferred Look 4 polish: dark sheet glued to rail, borderless icons, session notes list, ghost Close + primary Save. |

## Assist inherit rule

When **Assist** expands the tray, reuse the same **sheet grammar** as Note:

- **Header** — mode title + `Esc` collapses (label text changes to “Assist”).
- **Surface** — `#161b22` continuation from the rail; no inner white card.
- **Actions** — bottom `sheet-actions`: ghost dismiss + primary commit (labels per mode).
- **Body only** differs — Assist renders controls/suggestions; Note renders textarea + notes list.

Annotate on the After mock: dashed **Assist ghost frame** beside the rail.

## Frozen (not in this pack)

- Hollow ring + hole resize handles  
- 48px vertical east icon rail (Pause = own icon; verb order unchanged)  
- Note (and later Assist) expands **240px to the right** of the rail  
- Esc collapses expanded sheet back to rail-only  
- Theme / orb / home / App nav  
- Pause / Mist / End verb behaviour (paint only) 

Parent references: `docs/mockups/charter_outside_window/looks/look4.css`, `g_tray.css` (`.g-sheet`), `g-tray-04-note-expanded.html`.

Synthetic fixture data only — no credentials.