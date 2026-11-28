"""Native desktop window for the AI Testing Agent (pywebview + local FastAPI).

Run:
    .\\venv\\Scripts\\python.exe desktop_app.py

KAN-525: Manual snip = native hollow ring. Never SetWindowRgn on WebView2.
KAN-528: native ring drag + corner resize; KAN-530 tray stays glued to the hole.
KAN-552: Look 4 tray + Note sheet = HTML Vacuum Ripple (exact Studio 17 CSS)
via a *destroy-only* second pywebview window (never hide-reuse — that was the
KAN-525 zombie class). GDI icon rail is no longer shown for Look 4 paint.
"""
from __future__ import annotations

import json
import sys
import time
import threading
from typing import Any, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import uvicorn
import webview

from plugins.playwright_env import sanitize_playwright_browsers_path
from plans.charter_float import is_float_available_payload
from plans import charter_ring_native as ring
from plans.charter_snap import list_snap_targets, virtual_desktop_from_monitors

HOST = "127.0.0.1"
PORT = 8765
DESK_V = "desk171"
URL = f"http://{HOST}:{PORT}/ui/desktop/index.html?v={DESK_V}"
VACUUM_TRAY_URL = (
    f"http://{HOST}:{PORT}/ui/desktop/charter_vacuum_tray.html?v={DESK_V}"
)
HEALTH = f"http://{HOST}:{PORT}/health"
API = f"http://{HOST}:{PORT}/api"

# Studio 17 Vacuum Ripple geometry (wow.css .w17).
VACUUM_RAIL_W = 54
VACUUM_SHEET_W = 248
VACUUM_H = 388

_main_window: Any = None
_vacuum_win: Any = None
_float_visible = False
_float_session_id = ""
_tray_side = "east"
_tray_collapsed = False
_paused = False
_assist_on = False
_mist_on = False
_vacuum_note_open = False
_vacuum_notes: list[Any] = []
_vacuum_api: Any = None


def _serve() -> None:
    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        log_level="warning",
        reload=False,
    )


def _wait_ready(timeout: float = 20.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urlopen(HEALTH, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except (URLError, OSError):
            time.sleep(0.2)
    return False


def _snap_context() -> tuple[dict[str, int], list[dict[str, Any]]]:
    try:
        targets = list_snap_targets()
        monitors = list(targets.get("monitors") or [])
        return virtual_desktop_from_monitors(monitors), monitors
    except Exception:  # noqa: BLE001
        from plans.charter_float import _screen_work_fallback

        return _screen_work_fallback(), []


def _vacuum_notes_for_js(notes: list[Any] | None) -> list[dict[str, str]]:
    """Newest-first rows with time/text for Vacuum Ripple sheet."""
    items: list[dict[str, str]] = []
    for raw in notes or []:
        if isinstance(raw, dict):
            text = str(raw.get("text") or "").strip()
            at = str(raw.get("at") or "").strip()
            if not text:
                continue
            # Prefer HH:MM when ISO-ish.
            time_s = at[11:16] if len(at) >= 16 and at[10:11] == "T" else at[:8]
            items.append({"time": time_s, "text": text, "at": at})
        else:
            s = str(raw or "").strip()
            if s:
                items.append({"time": "", "text": s, "at": ""})
    items.reverse()
    return items


def _vacuum_geom(bbox: list[int]) -> dict[str, int | str | bool]:
    virtual, monitors = _snap_context()
    base = ring.dock_geom_for_bbox(
        list(bbox),
        virtual=virtual,
        monitors=monitors,
        side=_tray_side,
        collapsed=_tray_collapsed,
        note_open=_vacuum_note_open,
    )
    width = 44 if _tray_collapsed else VACUUM_RAIL_W
    if _vacuum_note_open and not _tray_collapsed:
        width = VACUUM_RAIL_W + VACUUM_SHEET_W
    height = max(int(base.get("height") or VACUUM_H), VACUUM_H if _vacuum_note_open else 320)
    return {
        "x": int(base["x"]),
        "y": int(base["y"]),
        "width": int(width),
        "height": int(height),
        "side": str(base.get("side") or _tray_side),
        "note_open": bool(_vacuum_note_open),
        "host": "vacuum_webview",
        "placement": "side",
    }


def _vacuum_push_state(*, focus: bool = False) -> None:
    win = _vacuum_win
    if win is None:
        return
    payload = {
        "note_open": bool(_vacuum_note_open),
        "pause": bool(_paused),
        "assist": bool(_assist_on),
        "mist": bool(_mist_on),
        "notes": _vacuum_notes,
        "focus": bool(focus),
    }
    try:
        win.evaluate_js(
            "window.__vacuumApply && window.__vacuumApply("
            + json.dumps(payload)
            + ")"
        )
    except Exception:  # noqa: BLE001
        pass


def _vacuum_destroy() -> None:
    global _vacuum_win
    win = _vacuum_win
    _vacuum_win = None
    if win is None:
        return
    try:
        win.destroy()
    except Exception:  # noqa: BLE001
        pass


def _destroy_tray_chrome() -> None:
    """Destroy Vacuum HTML tray + any leftover GDI tray (never hide-reuse)."""
    _vacuum_destroy()
    try:
        ring.destroy_side_tray()
    except Exception:  # noqa: BLE001
        pass


def _vacuum_place(bbox: list[int], *, fresh: bool = False) -> dict[str, Any]:
    """Show Vacuum Ripple HTML tray (destroy+create when fresh — never hide-reuse)."""
    global _vacuum_win, _vacuum_api
    if fresh:
        _vacuum_destroy()
    geom = _vacuum_geom(bbox)
    if _vacuum_win is None:
        if _vacuum_api is None:
            _vacuum_api = VacuumTrayApi()
        _vacuum_win = webview.create_window(
            title="Charter Tray",
            url=VACUUM_TRAY_URL,
            width=int(geom["width"]),
            height=int(geom["height"]),
            x=int(geom["x"]),
            y=int(geom["y"]),
            frameless=True,
            easy_drag=False,
            shadow=False,
            on_top=True,
            focus=True,
            resizable=False,
            background_color="#000000",
            js_api=_vacuum_api,
            min_size=(40, 40),
        )
    else:
        try:
            _vacuum_win.resize(int(geom["width"]), int(geom["height"]))
            _vacuum_win.move(int(geom["x"]), int(geom["y"]))
            _vacuum_win.on_top = True
            try:
                _vacuum_win.show()
            except Exception:  # noqa: BLE001
                pass
        except Exception as exc:  # noqa: BLE001
            return {"status": "error", "error": "vacuum_place_failed", "message": str(exc)[:120]}
    _vacuum_push_state(focus=bool(_vacuum_note_open))
    return {"status": "ok", "geometry": geom, **geom}


def _vacuum_set_note(open_: bool) -> None:
    global _vacuum_note_open
    _vacuum_note_open = bool(open_)
    bbox = ring.get_capture_bbox()
    _vacuum_place(bbox, fresh=False)
    if _vacuum_note_open:
        _on_note_panel_open()
    _vacuum_push_state(focus=_vacuum_note_open)


class VacuumTrayApi:
    """JS bridge for charter_vacuum_tray.html (KAN-552 Vacuum Ripple)."""

    def tray_ready(self) -> dict[str, Any]:
        _vacuum_push_state(focus=False)
        return {"status": "ok"}

    def tray_verb(self, verb: str = "") -> dict[str, Any]:
        v = str(verb or "").strip().lower()
        if v == "note":
            _vacuum_set_note(not _vacuum_note_open)
            return {"status": "ok", "note_open": _vacuum_note_open}
        _on_tray_verb(v)
        _vacuum_push_state()
        return {"status": "ok", "verb": v}

    def note_close(self) -> dict[str, Any]:
        _vacuum_set_note(False)
        return {"status": "ok", "note_open": False}

    def note_save(self, text: str = "") -> dict[str, Any]:
        _on_note_panel_save(str(text or ""))
        return {"status": "ok"}


def _notify_main(js: str) -> None:
    win = _main_window
    if win is None:
        return
    try:
        win.evaluate_js(js)
    except Exception:  # noqa: BLE001
        pass


def _api_json(
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = Request(f"{API}{path}", data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=12.0) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {"status": "ok"}
    except HTTPError as exc:
        try:
            raw = exc.read().decode("utf-8")
            return json.loads(raw) if raw else {"status": "error", "error": str(exc)}
        except Exception:  # noqa: BLE001
            return {"status": "error", "error": str(exc)[:120]}
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "error": str(exc)[:120]}


def _emit_float_event(
    event: str,
    session_id: str = "",
    *,
    status: str = "",
    message: str = "",
    still_count: int | None = None,
    still_id: str = "",
) -> None:
    safe_event = str(event or "")[:32]
    safe_id = str(session_id or _float_session_id or "")[:64]
    payload: dict[str, Any] = {"type": safe_event, "session_id": safe_id}
    if status:
        payload["status"] = str(status)[:16]
    if message:
        payload["message"] = str(message)[:160]
    if still_count is not None:
        payload["still_count"] = int(still_count)
    if still_id:
        payload["still_id"] = str(still_id)[:64]
    _notify_main(
        "window.__charterFloatEvent && window.__charterFloatEvent("
        + json.dumps(payload)
        + ")"
    )


def _place_chrome(bbox: list[int], *, fresh_tray: bool = False) -> dict[str, Any]:
    """Show hollow ring + Vacuum Ripple HTML tray beside bbox.

    Start/Resume use fresh_tray=True (destroy+create HTML tray — never hide-reuse).
    Drag/nudge/resize re-places the existing vacuum window.
    """
    ring_out = ring.set_capture_bbox(bbox, show=True)
    # GDI Look 4 rail stays off — Vacuum Ripple HTML is the Accepted paint.
    if fresh_tray:
        try:
            ring.destroy_side_tray()
        except Exception:  # noqa: BLE001
            pass
    tray_out = _vacuum_place(list(bbox), fresh=bool(fresh_tray))
    return {"ring": ring_out, "dock": tray_out, "tray": tray_out}


def _on_ring_geom(bbox: list[int]) -> None:
    """Persist hole after native drag/resize; keep Vacuum tray glued."""
    global _tray_side
    sid = _float_session_id
    if isinstance(bbox, (list, tuple)) and len(bbox) == 4 and _float_visible:
        try:
            _vacuum_place([int(v) for v in bbox], fresh=False)
        except Exception:  # noqa: BLE001
            pass
    if not sid or not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        return
    try:
        virtual, _m = _snap_context()
        from plans.charter_snap import bounds_to_frame

        frame = bounds_to_frame([int(v) for v in bbox], virtual)
        _api_json(
            "POST",
            f"/manual-sessions/{sid}/frame",
            {
                **(frame or {}),
                "frame_mode": "float",
                "screen_bbox": [int(v) for v in bbox],
            },
        )
    except Exception:  # noqa: BLE001
        pass


def _session_id_or_open() -> str:
    sid = str(_float_session_id or "")
    if sid:
        return sid
    open_data = _api_json("GET", "/manual-sessions/open")
    sess = (open_data or {}).get("session") or {}
    return str(sess.get("id") or "")


def _on_note_panel_open() -> None:
    """KAN-536 / KAN-552: load session notes into Vacuum Ripple Note sheet."""
    global _vacuum_notes, _vacuum_note_open
    sid = _session_id_or_open()
    if not sid:
        try:
            ring.flash_tip("Note failed — no open session")
        except Exception:  # noqa: BLE001
            pass
        _vacuum_note_open = False
        _vacuum_push_state()
        return
    data = _api_json("GET", f"/manual-sessions/{sid}")
    sess = (data or {}).get("session") or {}
    notes = sess.get("notes") if isinstance(sess, dict) else None
    _vacuum_notes = _vacuum_notes_for_js(notes if isinstance(notes, list) else [])
    _vacuum_push_state(focus=True)
    _emit_float_event(
        "note",
        sid,
        status="ok",
        message="Note panel open — type beside the tray",
    )


def _on_note_panel_save(text: str) -> None:
    """Save from Vacuum Ripple Note sheet (does not need Manual window)."""
    global _vacuum_notes
    sid = _session_id_or_open()
    body = str(text or "").strip()
    if not sid:
        try:
            ring.flash_tip("Note failed — no open session")
        except Exception:  # noqa: BLE001
            pass
        return
    if not body:
        try:
            ring.flash_tip("Type a note first")
        except Exception:  # noqa: BLE001
            pass
        return
    out = _api_json(
        "POST",
        f"/manual-sessions/{sid}/notes",
        {"text": body},
    )
    if (out or {}).get("status") != "ok":
        msg = str(
            (out or {}).get("message")
            or (out or {}).get("error")
            or "Note failed"
        )[:120]
        try:
            ring.flash_tip(msg)
        except Exception:  # noqa: BLE001
            pass
        _emit_float_event("note", sid, status="error", message=msg)
        return
    sess = (out or {}).get("session") or {}
    notes = sess.get("notes") if isinstance(sess, dict) else []
    n = len(notes) if isinstance(notes, list) else 0
    _vacuum_notes = _vacuum_notes_for_js(notes if isinstance(notes, list) else [])
    _vacuum_push_state(focus=False)
    try:
        win = _vacuum_win
        if win is not None:
            win.evaluate_js(
                "var t=document.getElementById('note-ta'); if(t) t.value='';"
            )
        ring.flash_tip(f"Note saved · {n}", ms=1600)
    except Exception:  # noqa: BLE001
        pass
    _emit_float_event(
        "note",
        sid,
        status="ok",
        message=f"Note saved · {n} notes",
    )


def _on_tray_verb(verb: str) -> None:
    """Tray button → session actions (Vacuum HTML or legacy)."""
    global _paused, _tray_collapsed, _float_visible, _assist_on, _mist_on
    global _vacuum_note_open
    sid = _float_session_id
    v = str(verb or "").strip().lower()

    if v == "toggle":
        _tray_collapsed = not _tray_collapsed
        if _tray_collapsed:
            _vacuum_note_open = False
        try:
            _vacuum_place(ring.get_capture_bbox(), fresh=False)
        except Exception:  # noqa: BLE001
            pass
        return

    if not sid:
        # Try open session from API.
        open_data = _api_json("GET", "/manual-sessions/open")
        sess = (open_data or {}).get("session") or {}
        sid = str(sess.get("id") or "")
        if not sid:
            if v == "still":
                _emit_float_event(
                    "still",
                    "",
                    status="error",
                    message="Still failed — no open session",
                )
            elif v == "pause":
                # KAN-538: never silent — tip + Manual status.
                msg = "Pause failed — no open session"
                try:
                    ring.flash_tip(msg)
                except Exception:  # noqa: BLE001
                    pass
                _emit_float_event(
                    "pause",
                    "",
                    status="error",
                    message=msg,
                )
            return

    if v == "pause":
        # KAN-538: API + tray on-state + tip + Manual status (not icon-only).
        nxt = not _paused
        out = _api_json(
            "POST",
            f"/manual-sessions/{sid}/toggles",
            {"paused": nxt},
        )
        if (out or {}).get("status") != "ok":
            msg = (
                (out or {}).get("message")
                or (out or {}).get("error")
                or "Pause failed"
            )
            try:
                ring.flash_tip(str(msg)[:80])
            except Exception:  # noqa: BLE001
                pass
            _emit_float_event(
                "pause",
                sid,
                status="error",
                message=str(msg)[:160],
            )
            return
        sess = (out or {}).get("session") or {}
        if isinstance(sess, dict) and "paused" in sess:
            nxt = bool(sess.get("paused"))
        _paused = bool(nxt)
        _vacuum_push_state()
        ring.set_toggle_flags(pause=_paused)
        if _paused:
            tip = "Paused"
            msg = "Paused — Still blocked until Resume"
        else:
            tip = "Recording"
            msg = "Recording — session resumed"
        try:
            ring.flash_tip(tip, ms=1800)
        except Exception:  # noqa: BLE001
            pass
        _emit_float_event("pause", sid, status="ok", message=msg)
        return

    if v == "still":
        # KAN-534: never silent — Manual status must show success or failure.
        if _paused:
            msg = "Still blocked while paused — Resume first"
            try:
                ring.flash_tip(msg)
            except Exception:  # noqa: BLE001
                pass
            _emit_float_event("still", sid, status="error", message=msg)
            return
        bbox = ring.get_capture_bbox()
        if not bbox or len(bbox) != 4:
            msg = "Still failed — no capture hole"
            try:
                ring.flash_tip(msg)
            except Exception:  # noqa: BLE001
                pass
            _emit_float_event("still", sid, status="error", message=msg)
            return
        # Hard-fail if bbox unknown — no all-screens grab (KAN-525 AC).
        # KAN-548: flash tip AFTER chrome restore — destroy_side_tray / fresh
        # tray recreate hide/kill the tip if shown mid-capture.
        tip_flash = ""
        try:
            ring.hide_ring()
            _destroy_tray_chrome()
            time.sleep(0.12)
            out = _api_json(
                "POST",
                f"/manual-sessions/{sid}/stills",
                {"screen_bbox": [int(x) for x in bbox]},
            )
            if out.get("status") != "ok":
                msg = (
                    out.get("message") or out.get("error") or "Still failed"
                )
                msg = str(msg)[:120]
                tip_flash = msg
                _notify_main(
                    "window.__manualFloatFailStatus=" + json.dumps(msg)
                )
                _emit_float_event("still", sid, status="error", message=msg)
            else:
                sess = out.get("session") or {}
                stills = sess.get("stills") or []
                n = len(stills) if isinstance(stills, list) else 0
                captured = bool((out.get("still") or {}).get("captured", True))
                last_id = ""
                if isinstance(stills, list) and stills:
                    last_id = str((stills[-1] or {}).get("id") or "")
                msg = (
                    f"Still saved · {n} stills"
                    if captured
                    else str(
                        out.get("message")
                        or "Still recorded with placeholder — capture failed"
                    )[:120]
                )
                tip_flash = "Still saved" if captured else "Still placeholder"
                _notify_main("window.__manualFloatFailStatus=''")
                _emit_float_event(
                    "still",
                    sid,
                    status="ok",
                    message=msg,
                    still_count=n,
                    still_id=last_id,
                )
                if last_id:
                    _notify_main(
                        "window.__manualLastStillId=" + json.dumps(last_id)
                    )
        except Exception as exc:  # noqa: BLE001
            msg = f"Still failed: {exc}"[:120]
            tip_flash = msg
            _notify_main(
                "window.__manualFloatFailStatus=" + json.dumps(msg)
            )
            _emit_float_event("still", sid, status="error", message=msg)
        finally:
            if _float_visible:
                _place_chrome(bbox, fresh_tray=True)
            if tip_flash:
                try:
                    # Brief settle so tray HWND exists for near-tray tip + timer.
                    time.sleep(0.05)
                    ring.flash_tip(tip_flash, ms=2200)
                except Exception:  # noqa: BLE001
                    pass
        return

    # Note verb is handled by VacuumTrayApi.tray_verb → _vacuum_set_note.

    if v == "assist":
        nxt = not _assist_on
        _api_json(
            "POST",
            f"/manual-sessions/{sid}/toggles",
            {"agent_assist": nxt},
        )
        _assist_on = bool(nxt)
        try:
            ring.set_toggle_flags(assist=_assist_on)
        except Exception:  # noqa: BLE001
            pass
        _vacuum_push_state()
        return

    if v == "mist":
        nxt = not _mist_on
        _api_json(
            "POST",
            f"/manual-sessions/{sid}/toggles",
            {"armed_mist": nxt},
        )
        _mist_on = bool(nxt)
        try:
            ring.set_toggle_flags(mist=_mist_on)
        except Exception:  # noqa: BLE001
            pass
        _vacuum_push_state()
        return

    if v == "end":
        _api_json("POST", f"/manual-sessions/{sid}/end")
        _emit_float_event("ended", sid)
        # notify_main path also closes chrome via DesktopApi when called from JS;
        # native path closes here.
        try:
            api = DesktopApi()
            api.charter_float_close()
        except Exception:  # noqa: BLE001
            pass
        return

    if v == "cancel":
        # Native confirm (no WebView sheet).
        import ctypes

        result = ctypes.windll.user32.MessageBoxW(
            0,
            "Cancel this charter session? Nothing is written to Jira.",
            "Cancel charter",
            0x00000031,  # MB_OKCANCEL | MB_ICONWARNING
        )
        if int(result) != 1:  # IDOK
            return
        _api_json(
            "POST",
            f"/manual-sessions/{sid}/cancel",
            {"confirm": True},
        )
        _emit_float_event("cancelled", sid)
        try:
            api = DesktopApi()
            api.charter_float_close()
        except Exception:  # noqa: BLE001
            pass


class DesktopApi:
    """JS bridge for main window (native Charter chrome — no float WebView)."""

    def charter_float_available(self) -> dict[str, Any]:
        # Native host is always available once the ring thread can start.
        payload = is_float_available_payload(True)
        payload["mode"] = "g_tray_look4"
        payload["host"] = "native_toolwindow"
        payload["click_through_hole"] = True
        payload["tray_side"] = _tray_side
        payload["tray_collapsed"] = _tray_collapsed
        payload["placement"] = "side"
        return payload

    def charter_float_set_tray(self, prefs: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        global _tray_side, _tray_collapsed
        data = prefs if isinstance(prefs, dict) else {}
        if "side" in data:
            _tray_side = ring.normalize_tray_side(data.get("side"))
        if "collapsed" in data:
            _tray_collapsed = bool(data.get("collapsed"))
        virtual, monitors = _snap_context()
        dock = {"status": "ok"}
        if _float_visible:
            dock = ring.set_tray_prefs(
                side=_tray_side,
                collapsed=_tray_collapsed,
                virtual=virtual,
                monitors=monitors,
            )
        return {
            "status": "ok",
            "side": _tray_side,
            "collapsed": _tray_collapsed,
            "note_open": False,
            "dock": dock,
            "screen_bbox": ring.get_capture_bbox(),
            "host": "native_toolwindow",
            "placement": "side",
        }

    def charter_float_open(self, session: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        """Show hollow ring + Look 4 native side tray. Fresh CreateWindow every Start."""
        global _float_visible, _float_session_id, _tray_collapsed, _paused
        sess = session if isinstance(session, dict) else {}
        _float_session_id = str(sess.get("id") or "")
        _tray_collapsed = False
        _paused = bool(sess.get("paused"))
        ring.set_toggle_flags(
            pause=_paused,
            assist=bool(sess.get("agent_assist")),
            mist=bool(sess.get("armed_mist")),
        )
        virtual, monitors = _snap_context()
        bbox = ring.default_capture_bbox(virtual=virtual, monitors=monitors)
        # Prefer saved screen_bbox when Resume carries one.
        saved = sess.get("screen_bbox")
        if isinstance(saved, (list, tuple)) and len(saved) == 4:
            try:
                bbox = [int(v) for v in saved]
            except (TypeError, ValueError):
                pass
        try:
            placed = _place_chrome(bbox, fresh_tray=True)
            dock_out = placed.get("dock") or {}
            ring_out = placed.get("ring") or {}
            if dock_out.get("status") != "ok":
                try:
                    ring.hide_ring()
                    _destroy_tray_chrome()
                except Exception:  # noqa: BLE001
                    pass
                _float_visible = False
                return {
                    "status": "error",
                    "error": dock_out.get("error") or "dock_place_failed",
                    "available": True,
                    "mode": "g_tray_look4",
                    "host": "native_toolwindow",
                    "session_id": _float_session_id,
                    "screen_bbox": bbox,
                    "ring": ring_out,
                    "dock": dock_out,
                }
            _float_visible = True
            # Persist hole bbox + float mode so Still hard-fail path has bbox.
            if _float_session_id:
                virtual, _m = _snap_context()
                from plans.charter_snap import bounds_to_frame

                frame = bounds_to_frame(bbox, virtual)
                _api_json(
                    "POST",
                    f"/manual-sessions/{_float_session_id}/frame",
                    {
                        **(frame or {}),
                        "frame_mode": "float",
                        "screen_bbox": bbox,
                    },
                )
            return {
                "status": "ok",
                "available": True,
                "mode": "g_tray_look4",
                "host": "native_toolwindow",
                "placement": "side",
                "session_id": _float_session_id,
                "screen_bbox": bbox,
                "ring": ring_out,
                "dock": dock_out,
                "side": _tray_side,
                "collapsed": _tray_collapsed,
            }
        except Exception as exc:  # noqa: BLE001
            _float_visible = False
            return {
                "status": "error",
                "error": "float_open_failed",
                "message": str(exc)[:200],
                "available": True,
            }

    def charter_float_close(self) -> dict[str, Any]:
        global _float_visible, _float_session_id
        _float_session_id = ""
        try:
            ring.hide_ring()
        except Exception:  # noqa: BLE001
            pass
        try:
            # Destroy — never hide-reuse tray (KAN-525 / KAN-552).
            _destroy_tray_chrome()
        except Exception:  # noqa: BLE001
            pass
        _float_visible = False
        return {"status": "ok", "available": True, "host": "native_toolwindow"}

    def charter_float_screen_bbox(self) -> dict[str, Any]:
        bbox = ring.get_capture_bbox()
        virtual, _m = _snap_context()
        from plans.charter_snap import bounds_to_frame

        frame = bounds_to_frame(bbox, virtual)
        return {
            "status": "ok",
            "screen_bbox": bbox,
            "frame": frame,
            "geometry": ring.dock_geom_for_bbox(
                bbox,
                side=_tray_side,
                collapsed=_tray_collapsed,
            ),
            "side": _tray_side,
            "collapsed": _tray_collapsed,
            "host": "native_toolwindow",
            "placement": "side",
        }

    def charter_float_nudge(self, dx: int = 0, dy: int = 0) -> dict[str, Any]:
        bbox = ring.nudge_bbox(ring.get_capture_bbox(), int(dx), int(dy))
        placed = _place_chrome(bbox) if _float_visible else {
            "ring": ring.set_capture_bbox(bbox, show=True),
            "dock": {"status": "ok"},
        }
        return {
            "status": "ok",
            "screen_bbox": bbox,
            "dock": placed.get("dock"),
            "ring": placed.get("ring"),
        }

    def charter_float_drag_by(self, dx: int = 0, dy: int = 0) -> dict[str, Any]:
        """Drag capture hole by delta; tray stays glued to the side."""
        if not _float_visible:
            return {"status": "error", "error": "float_unavailable"}
        bbox = ring.nudge_bbox(ring.get_capture_bbox(), int(dx), int(dy))
        placed = _place_chrome(bbox)
        return {
            "status": "ok",
            "screen_bbox": bbox,
            "dock": placed.get("dock"),
            "ring": placed.get("ring"),
        }

    def charter_float_resize_capture(self, d_w: int = 0, d_h: int = 0) -> dict[str, Any]:
        bbox = ring.resize_bbox(ring.get_capture_bbox(), int(d_w), int(d_h))
        placed = _place_chrome(bbox) if _float_visible else {
            "ring": ring.set_capture_bbox(bbox, show=True),
            "dock": {"status": "ok"},
        }
        return {
            "status": "ok",
            "screen_bbox": bbox,
            "dock": placed.get("dock"),
            "ring": placed.get("ring"),
        }

    def charter_float_set_size(self, width: int, height: int) -> dict[str, Any]:
        """Tray size is fixed by Look 4; capture size uses resize_capture."""
        del width, height
        geom = ring.dock_geom_for_bbox(
            ring.get_capture_bbox(),
            side=_tray_side,
            collapsed=_tray_collapsed,
        )
        return {"status": "ok", "geometry": geom, "locked": True, "host": "native_toolwindow"}

    def charter_float_apply_ring(self) -> dict[str, Any]:
        return ring.show_ring()

    def charter_float_prepare_still(self) -> dict[str, Any]:
        bbox = ring.get_capture_bbox()
        try:
            ring.hide_ring()
            _destroy_tray_chrome()
            time.sleep(0.12)
        except Exception as exc:  # noqa: BLE001
            return {
                "status": "error",
                "error": "hide_failed",
                "message": str(exc)[:120],
                "screen_bbox": bbox,
            }
        virtual, _m = _snap_context()
        from plans.charter_snap import bounds_to_frame

        return {
            "status": "ok",
            "screen_bbox": bbox,
            "frame": bounds_to_frame(bbox, virtual),
            "hidden": True,
        }

    def charter_float_restore(self) -> dict[str, Any]:
        bbox = ring.get_capture_bbox()
        try:
            if _float_visible or _float_session_id:
                _place_chrome(bbox)
            else:
                ring.show_ring()
        except Exception as exc:  # noqa: BLE001
            return {"status": "error", "error": "show_failed", "message": str(exc)[:120]}
        return {
            "status": "ok",
            "available": True,
            "screen_bbox": bbox,
            "host": "native_toolwindow",
        }

    def charter_float_notify_main(self, event: str, session_id: str = "") -> dict[str, Any]:
        safe_event = str(event or "")[:32]
        safe_id = str(session_id or _float_session_id or "")[:64]
        _emit_float_event(safe_event, safe_id)
        if safe_event in {"ended", "cancelled"}:
            self.charter_float_close()
        return {"status": "ok", "event": safe_event}


def main() -> int:
    global _main_window

    cleaned = sanitize_playwright_browsers_path()
    if cleaned.get("cleared"):
        print(
            "NOTE: cleared invalid PLAYWRIGHT_BROWSERS_PATH "
            f"({cleaned.get('reason')}) → use default ms-playwright.",
            flush=True,
        )

    server = threading.Thread(target=_serve, name="fastapi-desktop", daemon=True)
    server.start()
    if not _wait_ready():
        print(f"ERROR: FastAPI did not become ready on {HEALTH}", flush=True)
        return 1

    try:
        ring.ensure_ring_thread()
        ring.set_verb_callback(_on_tray_verb)
        ring.set_geom_callback(_on_ring_geom)
        ring.set_note_callbacks(
            on_open=_on_note_panel_open,
            on_save=_on_note_panel_save,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"NOTE: charter ring init deferred ({exc})", flush=True)

    api = DesktopApi()
    print(f"Opening desktop window → {URL}", flush=True)
    _main_window = webview.create_window(
        title="AI Testing Agent",
        url=URL,
        width=1280,
        height=820,
        min_size=(960, 640),
        background_color="#000000",
        js_api=api,
    )
    # Charter Frame stays single main window; Vacuum tray is a destroy-only
    # second window created on Start (KAN-552) — never hide-reuse (KAN-525).
    webview.start()
    try:
        ring.destroy_ring()
    except Exception:  # noqa: BLE001
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
