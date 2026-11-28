# Prompt — Vacuum Ripple Charter tray paint (KAN-552) — Council + Studio + Creative

**Paste into a fresh Agent chat** after typing **`/council`** (invite Studio/Creative co-seat), or open **`/studio`** with this brief and ask Council Creative to join. **No product feature coding** in that chat.

---

## Open with

Review **KAN-552** / **KAN-553**: Charter Look 4 tray + Note sheet must match Accepted Studio gold **Vacuum Ripple (style 17)**, but Build cannot ship a faithful match without breaking the working native tray. Need Council + Studio + Creative to decide the path before Build continues.

## Gold (Accepted)

- PNG: `docs/mockups/charter_tray_look4_polish/styles/png/17-vacuum-ripple.png`
- HTML/CSS source: `docs/mockups/charter_tray_look4_polish/styles/wow.html` + `.w17` in `wow.css`
- Structure frozen: hollow ring + 48–54px east icon rail; Note expands **right of rail**; Esc collapses; verb order unchanged; theme/orb/home locked; whole-app Vacuum Ripple (**KAN-554**) parked.

## What Build tried (evidence on ticket)

1. **desk168** — GDI native paint toward Vacuum Ripple. Human: “very basic / not the same.” Live capture showed **white Win32 EDIT** (regression).
2. **desk170** — Root cause found (not blind): Win64 `WM_CTLCOLOREDIT` → `SetBkMode` **OverflowError** on pointer-sized HDC. Fixed GDI argtypes + Rich Edit dark field + AlphaBlend soft halo + owner-painted rows (**KAN-556** Done). Human: still **not the same** as gold (CSS glow / SVG fidelity gap).
3. **desk171** — Switched tray+Note to **HTML** (`charter_vacuum_tray.html`) with **exact `.w17` CSS** in a destroy-only second pywebview. Human: **tray/buttons disappeared** — broken. **Reverted** to desk170 path (`git revert` of HTML tray).

## Current product state (after revert)

- Working native GDI Look 4 tray is restored (desk170 lineage).
- Visual AC vs PNG 17 is **not** met.
- **KAN-552** / **KAN-553** stay open — **Build paused** on this paint until Council/Studio/Creative decide.

## Questions for the room

1. **Fidelity vs reliability** — Is “exact PNG 17” still mandatory for Charter-only chrome, or is a documented GDI approximation acceptable until whole-app theme (**KAN-554**)?
2. **Host surface** — If exact CSS is required, what host is safe on this PC?
   - Second pywebview (destroy-only) failed in human hands (invisible tray).
   - GDI cannot match drop-shadow / SVG.
   - Other: Edge WebView2 in existing TOOLWINDOW? Overlay inside main window? Bitmap/slice from mock? Something else?
3. **KAN-525 constraint** — Prior “no second WebView hide-reuse” zombie class. Does destroy-only HTML tray get a standing exception with a verify gate, or stay forbidden?
4. **Build sequence** — Park **KAN-552** paint and continue Assist→Cancel (**KAN-540…546**) / **KAN-510**, or block verbs until paint lands?
5. **Studio deliverable** — Do we need a new Accepted mock that is **GDI-achievable**, or keep gold 17 and change only the implementation strategy?

## Out of scope for this review chat

- Implementing the chosen path (that returns to **Build** pick-up).
- Whole-app Vacuum Ripple theme (**KAN-554**) unless Council explicitly unlocks it.
- Voice / FR-MAN-2.

## Desired output

1. Seat opinions (Council + Studio Visual/Layout/Creative + Delivery if useful).
2. One **recommended path** (and one fallback).
3. Explicit **Build next** instruction for `WORK_LOG` Active slice (stay on 552, or park 552 and set Active to **KAN-540**, etc.).
4. If Spec/AC changes: note CR text for `docs/FUNCTIONAL_SPEC.md` + KAN-552 description update (Designer confirm before Build edits Spec).

## Ticket keys

- Story/Bug paint: **KAN-552**
- Test: **KAN-553**
- Related Win64 white-edit: **KAN-556** (Done)
- Whole-app theme (parked): **KAN-554**
