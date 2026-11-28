"""Studio Bridge: Vacuum Ripple Accepted — tray Bug + whole-app Story (later).

Designer 2026-11-28: style 17 Vacuum Ripple exact for Charter tray;
also ticket whole-app Vacuum Ripple look for later (theme unlock).
Standing: user asked to create tickets. REST fallback (Atlassian MCP down).
Never print tokens.
"""
from __future__ import annotations

import json
import ssl
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jira_kan_slice_closeout import load_creds  # type: ignore


def adf_doc(text: str) -> dict:
    content = []
    for block in text.strip().split("\n"):
        if not block.strip():
            content.append({"type": "paragraph", "content": []})
            continue
        content.append(
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": block}],
            }
        )
    return {"type": "doc", "version": 1, "content": content or [{"type": "paragraph", "content": []}]}


def link_relates(client: httpx.Client, base: str, outward: str, inward: str) -> int:
    r = client.post(
        f"{base}/rest/api/3/issueLink",
        json={
            "type": {"name": "Relates"},
            "outwardIssue": {"key": outward},
            "inwardIssue": {"key": inward},
        },
    )
    return r.status_code


def main() -> None:
    base, auth = load_creds()
    client = httpx.Client(
        timeout=60.0,
        verify=ssl.create_default_context(),
        auth=auth,
        headers={"Accept": "application/json", "Content-Type": "application/json"},
    )
    out: dict[str, object] = {}
    try:
        types = client.get(f"{base}/rest/api/3/issuetype").json()
        bug_id = next(t["id"] for t in types if t.get("name") == "Bug")
        story_id = next(t["id"] for t in types if t.get("name") == "Story")
        test_id = next(
            (t["id"] for t in types if str(t.get("name", "")).lower() == "test"),
            None,
        )

        # --- Bug: Charter tray paint to Vacuum Ripple 17 ---
        bug_body = """Symptom
Designer Studio accept (2026-11-28): live Charter tray + Note expand panel do not match Accepted visual language Vacuum Ripple (style 17). Live still reads Win32 / basic Look 4 (per-cell borders, white or flat sheet). Designer requires EXACT match to mock PNG.

Expected
Charter hollow ring + side tray + Note (and later Assist) expand panel painted exactly as docs/mockups/charter_tray_look4_polish/styles/png/17-vacuum-ripple.png — concentric bloom, outline halo active icon, seam glow on sheet, pooled black vacuum sheet, ghost Close + glowing Save. Structure unchanged (expand right of rail). Assist inherits same sheet grammar.

Actual
Stock / near-basic dark chrome; white Note panel residual class and/or cyan cell boxes vs Accepted Vacuum Ripple.

Environment
Native desktop Charter TOOLWINDOW tray; Studio mock pack charter_tray_look4_polish/styles/

Replication
1. Open docs/mockups/charter_tray_look4_polish/styles/png/17-vacuum-ripple.png
2. Start Manual charter; open Note expand
3. Compare live rail + Note sheet to PNG — mismatch = fail

Notes
Do not steal Active Build. Queue after current tray verb Active. Structure frozen. Theme/orb/home may stay until whole-app Story. Pixel-faithful to 17."""

        br = client.post(
            f"{base}/rest/api/3/issue",
            json={
                "fields": {
                    "project": {"key": "KAN"},
                    "summary": "Charter tray + Note sheet paint must match Vacuum Ripple (Studio 17)",
                    "issuetype": {"id": bug_id},
                    "description": adf_doc(bug_body),
                }
            },
        )
        br.raise_for_status()
        bug_key = br.json()["key"]
        out["bug"] = bug_key
        time.sleep(0.25)

        bug_test_key = None
        if test_id:
            tr = client.post(
                f"{base}/rest/api/3/issue",
                json={
                    "fields": {
                        "project": {"key": "KAN"},
                        "summary": f"test: {bug_key} Vacuum Ripple tray paint vs PNG 17",
                        "issuetype": {"id": test_id},
                        "description": adf_doc(
                            f"""Intro
Verifies {bug_key} — Charter tray visual matches Vacuum Ripple style 17.

Who this is for
Testers + Build agents

Test procedure
1. Open docs/mockups/charter_tray_look4_polish/styles/png/17-vacuum-ripple.png as gold.
2. Start Manual charter; expand Note beside rail.
3. Expected: outline halo on active Note; no per-cell cyan boxes; pooled black sheet; cyan seam glow; list + Save/Close hierarchy match PNG.
4. Collapse Esc; Assist (when shipped) uses same sheet grammar.
5. Screenshot live vs gold; pytest markers if paint APIs added.

Acceptance criteria
1. Live chrome matches 17-vacuum-ripple.png (Designer or CU confirm).
2. Structure (ring + rail + expand right) unchanged.

Evidence
desk cache-bust; PNG side-by-side; pytest if applicable."""
                        ),
                    }
                },
            )
            tr.raise_for_status()
            bug_test_key = tr.json()["key"]
            out["bug_test"] = bug_test_key
            link_relates(client, base, bug_test_key, bug_key)
            time.sleep(0.2)

        for rel in ("KAN-536", "KAN-537"):
            link_relates(client, base, bug_key, rel)
            if bug_test_key:
                link_relates(client, base, bug_test_key, rel)
            time.sleep(0.15)

        # --- Story: whole-app Vacuum Ripple later ---
        story_body = """Intro
Designer (Studio 2026-11-28) Accepted Vacuum Ripple (style 17) for Charter tray and asked that the SAME visual language be applied to the whole app later. This Story parks that theme unlock — do not implement until scheduled; do not steal Active Build.

Who this is for
Designer / Creative continuity; Build when prioritized; Council if theme-lock conflict needs ratify

User story
As a tester and Designer, I want the desktop app chrome (areas, shells, panels) to share Vacuum Ripple visual language so that Charter tray and the rest of the product feel like one cutting-edge OLED void system — not a one-off overlay skin.

Requirements
- Visual language: Vacuum Ripple — true black / pooled vacuum surfaces; concentric bloom / outline halo selection; cyan seam glow; light-as-chrome (not flat gray + thin border only). Gold reference: docs/mockups/charter_tray_look4_polish/styles/png/17-vacuum-ripple.png and styles/wow.html #w17.
- Scope later: App area chrome, secondary panels, dialogs/sheets that currently use Track 2 flat tokens — adapt tokens / surfaces toward Vacuum Ripple without breaking FR-UI-11 layout grammar (structure stays; skin evolves).
- Charter tray Bug (sibling) ships first as the reference implementation.
- Orb styles remain distinct product identity — Studio/Council must decide orb coexistence (do not silently restyle mystic/aether/neural shaders without Designer confirm).
- Home/chat clarify-before-act behaviour locked; visual chrome may adopt Vacuum Ripple after Spec CR.

Behaviour
Parked backlog. Before Build: Spec CR updating theme/skin notes in docs/FUNCTIONAL_SPEC.md; refresh Design Intent; optional Council if orb conflict. Then phased Stories (shell → Settings → secondary areas) as needed.

Acceptance criteria
1. Spec CR lands Vacuum Ripple as product visual language (or scoped surfaces list).
2. Implementation plan does not steal Active; Charter tray Vacuum Ripple Bug Done first as gold.
3. At least shell + one secondary area match 17 DNA (halo selection, vacuum surface, seam/glow language) with Designer accept.
4. Assist/Note tray sheets already on Vacuum Ripple remain consistent.
5. Linked test evidences screenshots vs 17 DNA.

Definition of done
Team DoD from FUNCTIONAL_SPEC §7; no secrets in tickets; mockups cited.

Out of scope
Immediate Active Build; FR-MAN-2; voice; changing hollow-ring + side-rail structure; under-ring revival.

Dependencies
Charter tray Vacuum Ripple Bug Done (gold). Designer/Council confirm theme unlock vs prior Theme tokens Locked.

Technical notes
Mock pack: docs/mockups/charter_tray_look4_polish/styles/ (wow.html w17, png/17-vacuum-ripple.png). Track 2 tokens historically locked — this Story is the unlock ticket.

Mockups
docs/mockups/charter_tray_look4_polish/styles/png/17-vacuum-ripple.png (gold)
docs/mockups/charter_tray_look4_polish/styles/wow.html#w17"""

        sr = client.post(
            f"{base}/rest/api/3/issue",
            json={
                "fields": {
                    "project": {"key": "KAN"},
                    "summary": "Vacuum Ripple visual language for whole app (later — theme unlock)",
                    "issuetype": {"id": story_id},
                    "description": adf_doc(story_body),
                }
            },
        )
        sr.raise_for_status()
        story_key = sr.json()["key"]
        out["story"] = story_key
        time.sleep(0.25)

        story_test_key = None
        if test_id:
            strr = client.post(
                f"{base}/rest/api/3/issue",
                json={
                    "fields": {
                        "project": {"key": "KAN"},
                        "summary": f"test: {story_key} whole-app Vacuum Ripple DNA",
                        "issuetype": {"id": test_id},
                        "description": adf_doc(
                            f"""Intro
Verifies {story_key} when scheduled — whole-app Vacuum Ripple vs gold 17 DNA.

Who this is for
Testers + agents

Test procedure
1. Confirm Spec CR + Design Intent list Vacuum Ripple as product skin.
2. Compare shell + sample App area to docs/mockups/charter_tray_look4_polish/styles/png/17-vacuum-ripple.png DNA (halo, vacuum, seam/glow — not pixel-clone of tray).
3. Charter tray still matches 17.
4. Designer accept screenshots.

Acceptance criteria
Match parent Story AC 1–5.

Evidence
Screenshots; desk cache-bust; Spec/Intent links."""
                        ),
                    }
                },
            )
            strr.raise_for_status()
            story_test_key = strr.json()["key"]
            out["story_test"] = story_test_key
            link_relates(client, base, story_test_key, story_key)

        link_relates(client, base, bug_key, story_key)
        if bug_test_key and story_test_key:
            link_relates(client, base, bug_test_key, story_test_key)

        # Comment on bug with Studio accept
        client.post(
            f"{base}/rest/api/3/issue/{bug_key}/comment",
            json={
                "body": adf_doc(
                    "Studio Bridge 2026-11-28: Designer Accepted Vacuum Ripple (17) — "
                    "exact PNG match for Charter tray + Note/Assist sheets. "
                    f"Whole-app later: {story_key}. "
                    "Gold: docs/mockups/charter_tray_look4_polish/styles/png/17-vacuum-ripple.png. "
                    "Do not steal Active."
                )
            },
        )
        client.post(
            f"{base}/rest/api/3/issue/{story_key}/comment",
            json={
                "body": adf_doc(
                    "Studio Bridge 2026-11-28: Designer asked whole app to look like Vacuum Ripple (17). "
                    "Parked — theme unlock later after Charter tray Bug. "
                    f"Tray gold Bug: {bug_key}. Spec CR required before Build."
                )
            },
        )

        print(json.dumps(out, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    main()
