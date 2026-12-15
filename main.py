"""Notch Pet: a 1-bit black-and-white pixel cat living in Fenn's open notch."""

import datetime as dt
import json
import os
import sys
import threading
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

for _stream in (sys.stdout, sys.stdin):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

import fenn
from pet.animation import PetAnimator
from pet.sprites import render_pet_canvas
from pet.states import (
    DEFAULT_REACTION_TOGGLES,
    PetStateMachine,
    compute_stage,
    xp_for_next_stage,
)
from sensors import (
    MediaSessionReader,
    read_active_window,
    read_cpu_and_battery,
    read_cursor_side,
    read_idle_seconds,
)

app = fenn.Plugin()
STATE_FILE = os.path.join(app.data_dir, "state.json")
FOCUS_SECONDS = 25 * 60


def _today_iso():
    return dt.date.today().isoformat()


def load_pet_state():
    """Loads state.json from FENN_DATA_DIR with safe defaults."""
    today = _today_iso()
    base = {
        "name": "Mochi",
        "xp": 0,
        "streak_days": 1,
        "total_focus_minutes": 0.0,
        "last_seen": today,
        "last_care_ts": time.time(),
        "muted": False,
        "toggles": dict(DEFAULT_REACTION_TOGGLES),
    }
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            for key in ("name", "xp", "streak_days", "total_focus_minutes",
                        "last_seen", "last_care_ts", "muted"):
                if key in raw and raw[key] is not None:
                    base[key] = raw[key]
            if isinstance(raw.get("toggles"), dict):
                for tk in DEFAULT_REACTION_TOGGLES:
                    if tk in raw["toggles"]:
                        base["toggles"][tk] = bool(raw["toggles"][tk])
    except (OSError, ValueError):
        pass
    return base


def save_pet_state(data):
    """Atomically writes state.json to FENN_DATA_DIR."""
    tmp = STATE_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STATE_FILE)
    except OSError as exc:
        app.log(f"Failed to save state.json: {exc}", "warn")


def update_daily_streak(data):
    """Updates streak_days on day change; never kills pet on multi-day absence."""
    today = _today_iso()
    last = data.get("last_seen") or today
    if last == today:
        return False
    try:
        gap = (dt.date.today() - dt.date.fromisoformat(last)).days
    except ValueError:
        gap = 1
    if gap == 1:
        data["streak_days"] = int(data.get("streak_days", 1)) + 1
        data["xp"] = int(data.get("xp", 0)) + 20
    elif gap > 1:
        data["streak_days"] = 1
    data["last_seen"] = today
    return True


pet_data = load_pet_state()
if update_daily_streak(pet_data):
    save_pet_state(pet_data)

fsm = PetStateMachine()
animator = PetAnimator()

runtime = {
    "tile_size": "wide",
    "tile_w": 104,
    "tile_h": 36,
    "page_w": 536,
    "state": "idle",
    "focus_active": False,
    "focus_ends_at": 0.0,
    "active_xp_bucket": 0.0,
    "focus_xp_bucket": 0.0,
    "last_habit_ts": time.monotonic(),
    "last_save_ts": time.monotonic(),
    "sensors": {
        "cpu_percent": 0.0,
        "battery_percent": None,
        "plugged_in": True,
        "idle_seconds": 0.0,
        "cursor_side": 0,
        "media_playing": False,
        "media_title": "",
        "media_backend": "none",
        "window_title": "",
        "is_coding": False,
    },
}

shared = {"stop": False}
last_sent = {"tile": None, "page": None}


def _ignored_days():
    last_care = float(pet_data.get("last_care_ts") or time.time())
    return max(0.0, (time.time() - last_care) / 86400.0)


def _refresh_state():
    runtime["state"] = fsm.evaluate(
        runtime["sensors"],
        pet_data["toggles"],
        focus_active=runtime["focus_active"],
        ignored_days=_ignored_days(),
    )


def _update_growth(dt_sec):
    if update_daily_streak(pet_data):
        save_pet_state(pet_data)

    # Check built-in Focus timer completion
    if runtime["focus_active"] and time.time() >= runtime["focus_ends_at"]:
        runtime["focus_active"] = False
        pet_data["xp"] = int(pet_data.get("xp", 0)) + 25
        fsm.trigger("wake", duration=4.0)
        save_pet_state(pet_data)

    # Organic XP from active PC time and focus sessions (never spam-clicking)
    idle_sec = float(runtime["sensors"].get("idle_seconds", 0.0))
    if idle_sec < 120.0 and dt_sec > 0.0:
        mins = dt_sec / 60.0
        if runtime["focus_active"]:
            pet_data["total_focus_minutes"] = float(pet_data.get("total_focus_minutes", 0.0)) + mins
            runtime["focus_xp_bucket"] += mins * 2.0
            if runtime["focus_xp_bucket"] >= 1.0:
                gained = int(runtime["focus_xp_bucket"])
                runtime["focus_xp_bucket"] -= gained
                pet_data["xp"] = int(pet_data.get("xp", 0)) + gained
        else:
            runtime["active_xp_bucket"] += mins * 0.5  # 1 XP per 2 active minutes
            if runtime["active_xp_bucket"] >= 1.0:
                gained = int(runtime["active_xp_bucket"])
                runtime["active_xp_bucket"] -= gained
                pet_data["xp"] = int(pet_data.get("xp", 0)) + gained

    if time.monotonic() - runtime["last_save_ts"] >= 30.0:
        save_pet_state(pet_data)
        runtime["last_save_ts"] = time.monotonic()


def build_tile_view():
    sz = runtime["tile_size"]
    w = int(runtime["tile_w"] or (44 if sz == "small" else 104))
    h = int(runtime["tile_h"] or (104 if sz == "large" else 36))
    stage = compute_stage(int(pet_data.get("xp", 0)))
    state = runtime["state"]
    glance = int(runtime["sensors"].get("cursor_side", 0))
    sad = _ignored_days() >= 3.0
    name = pet_data.get("name") or "Mochi"
    tip = f"{name} ({stage}) · {state} — Click to pet"

    if sz == "small":
        return render_pet_canvas(
            w, h, stage, state, animator.frame, glance=glance,
            muted=pet_data["muted"], sad_ignored=sad, canvas_id="tile_pet", tooltip=tip,
        )

    if sz == "large":
        can_h = max(32, h - 28)
        cat_can = render_pet_canvas(
            w, can_h, stage, state, animator.frame, glance=glance,
            muted=pet_data["muted"], sad_ignored=sad, canvas_id="tile_pet", tooltip=tip,
        )
        return fenn.column([
            cat_can,
            fenn.row([
                fenn.text(f"{name}", size="small", bold=True),
                fenn.spacer(),
                fenn.button("open_room", icon="sliders", tooltip="Settings & Focus Timer"),
            ], align="center"),
        ], gap=2)

    # Default: wide tile (104 x 36 points)
    btn_area = 30
    can_w = max(48, w - btn_area - 4)
    cat_can = render_pet_canvas(
        can_w, h, stage, state, animator.frame, glance=glance,
        muted=pet_data["muted"], sad_ignored=sad, canvas_id="tile_pet", tooltip=tip,
    )
    return fenn.row([
        cat_can,
        fenn.column([
            fenn.text(state, size="small", color="dim"),
            fenn.button("open_room", icon="sliders", tooltip="Open Pet Room & Settings"),
        ], gap=1, align="center", justify="center"),
    ], gap=4, align="center")


def build_page_view():
    xp = int(pet_data.get("xp", 0))
    stage = compute_stage(xp)
    floor_xp, next_xp = xp_for_next_stage(xp)
    xp_frac = 1.0 if next_xp == floor_xp else max(0.0, min(1.0, (xp - floor_xp) / (next_xp - floor_xp)))
    name = pet_data.get("name") or "Mochi"
    state = runtime["state"]
    glance = int(runtime["sensors"].get("cursor_side", 0))
    sad = _ignored_days() >= 3.0

    can_w = max(240, int(runtime["page_w"]) - 32)
    cat_can = render_pet_canvas(
        can_w, 128, stage, state, animator.frame, glance=glance,
        muted=pet_data["muted"], sad_ignored=sad, canvas_id="page_pet",
        tooltip=f"Click to pet {name}, or drop any file here to feed!",
    )

    if runtime["focus_active"]:
        rem_m = max(1, int((runtime["focus_ends_at"] - time.time()) // 60) + 1)
        focus_label = f"Stop Focus ({rem_m}m)"
    else:
        focus_label = "Start Focus (25m)"

    controls = fenn.row([
        fenn.button("act_pet", label="Pet", icon="heart", primary=True),
        fenn.button("act_focus", label=focus_label, icon="timer", primary=runtime["focus_active"]),
        fenn.spacer(),
        fenn.button(
            "act_mute",
            label="Muted" if pet_data["muted"] else "Bubbles On",
            icon="speaker-slash" if pet_data["muted"] else "speaker-high",
        ),
    ], gap=6, align="center")

    stats_card = fenn.card([
        fenn.row([
            fenn.text(f"{name} · {stage.title()}", bold=True),
            fenn.spacer(),
            fenn.text(f"{xp} XP", size="small", color="accent", mono=True),
        ], align="center"),
        fenn.progress(xp_frac, color="accent"),
        fenn.row([
            fenn.text(f"State: {state}", size="small", color="dim"),
            fenn.text(f"Streak: {pet_data['streak_days']}d", size="small", color="dim"),
            fenn.text(f"Focus: {int(pet_data['total_focus_minutes'])}m", size="small", color="dim"),
        ], gap=14),
    ], padding=8, gap=6)

    toggles = pet_data["toggles"]
    toggle_items = [
        ("sleep", "Sleep (idle 5m)"),
        ("dance", "Dance (music)"),
        ("hot", "Hot (CPU >= 85%)"),
        ("focus", "Focus (timer)"),
        ("window_focus", "Focus (IDE window)"),
        ("tired", "Tired (battery < 20%)"),
        ("night", "Night (1am-5am)"),
        ("eat", "Eat (dropped file)"),
    ]

    settings_card = fenn.card([
        fenn.row([
            fenn.text("Name", bold=True),
            fenn.text_input("pet_name", value=name, hint="Pet name...", width=180),
            fenn.spacer(),
            fenn.text(f"Drop any file to feed {name}", size="small", color="faint"),
        ], gap=8, align="center"),
        fenn.divider(),
        fenn.grid(2, [
            fenn.toggle(f"tog:{k}", toggles.get(k, True), label=lbl)
            for k, lbl in toggle_items
        ], gap=6),
    ], padding=8, gap=6)

    return fenn.column([cat_can, controls, stats_card, settings_card], gap=8, scroll=True, id="notchpet_page")


def draw(force_page=False):
    tile_node = build_tile_view()
    tile_str = json.dumps(tile_node, sort_keys=True)
    if tile_str != last_sent["tile"]:
        last_sent["tile"] = tile_str
        fenn.emit({"type": "tile", "view": json.loads(tile_str)})

    if app.page_open or force_page:
        page_node = build_page_view()
        page_str = json.dumps(page_node, sort_keys=True)
        if page_str != last_sent["page"] or force_page:
            last_sent["page"] = page_str
            app.page(json.loads(page_str))


# Background sensor thread -------------------------------------------------------

def sensor_loop():
    media = MediaSessionReader()
    read_cpu_and_battery()  # prime cpu counter
    while not shared["stop"]:
        t0 = time.monotonic()
        try:
            cb = read_cpu_and_battery()
            idle_sec = read_idle_seconds()
            cursor_side = read_cursor_side()
            med = media.read()
            win = read_active_window()
            app._inbox.put({
                "type": "sensors",
                "cpu_percent": cb["cpu_percent"],
                "battery_percent": cb["battery_percent"],
                "plugged_in": cb["plugged_in"],
                "idle_seconds": idle_sec,
                "cursor_side": cursor_side,
                "media_playing": med["playing"],
                "media_title": med["title"],
                "media_backend": med["backend"],
                "window_title": win["title"],
                "is_coding": win["is_coding"],
            })
        except Exception as exc:
            app.log(f"Sensor poll error: {exc}", "warn")

        elapsed = time.monotonic() - t0
        time.sleep(max(0.5, 3.0 - elapsed))
    media.close()


@app.on_message("sensors")
def on_sensors(msg):
    now = time.monotonic()
    dt_sec = max(0.0, now - runtime["last_habit_ts"])
    runtime["last_habit_ts"] = now
    runtime["sensors"] = msg
    _update_growth(dt_sec)
    _refresh_state()
    draw()


# Fenn interactions --------------------------------------------------------------

def _pet_reaction():
    pet_data["last_care_ts"] = time.time()
    fsm.trigger("love", duration=3.0)
    save_pet_state(pet_data)
    _refresh_state()
    draw(force_page=app.page_open)


@app.on_message("event")
def on_event(msg):
    eid = msg.get("id", "")
    kind = msg.get("kind", "")
    val = msg.get("value")

    if eid in ("tile_pet", "page_pet", "act_pet") and kind == "click":
        _pet_reaction()
        return
    if eid == "open_room" and kind == "click":
        app.open_page()
        return
    if eid == "act_focus" and kind == "click":
        runtime["focus_active"] = not runtime["focus_active"]
        if runtime["focus_active"]:
            runtime["focus_ends_at"] = time.time() + FOCUS_SECONDS
        _refresh_state()
    elif eid == "act_mute" and kind == "click":
        pet_data["muted"] = not pet_data.get("muted", False)
        save_pet_state(pet_data)
    elif eid == "pet_name" and kind in ("submit", "change"):
        cleaned = (val or "").strip()[:18]
        if cleaned:
            pet_data["name"] = cleaned
            if kind == "submit":
                save_pet_state(pet_data)
    elif eid.startswith("tog:") and kind == "change":
        key = eid.split(":", 1)[1]
        if key in pet_data["toggles"]:
            pet_data["toggles"][key] = bool(val)
            save_pet_state(pet_data)
            _refresh_state()
    else:
        return

    draw(force_page=app.page_open)


@app.on_message("tile_click")
def on_tile_click(_):
    _pet_reaction()


@app.on_message("files")
def on_files(msg):
    # Do not read, move, or delete dropped files; only trigger the eat animation.
    if msg.get("paths") and pet_data["toggles"].get("eat", True):
        pet_data["last_care_ts"] = time.time()
        fsm.trigger("eat", duration=3.5)
        save_pet_state(pet_data)
        _refresh_state()
        draw(force_page=app.page_open)


@app.on_message("hotkey")
def on_hotkey(_):
    app.show()


@app.on_message("hello")
def on_hello(_):
    draw(force_page=True)


@app.on_message("layout")
def on_layout(msg):
    if msg.get("target") == "tile":
        runtime["tile_size"] = msg.get("size") or runtime["tile_size"]
        runtime["tile_w"] = msg.get("width") or runtime["tile_w"]
        runtime["tile_h"] = msg.get("height") or runtime["tile_h"]
    elif msg.get("target") == "page" and msg.get("width"):
        runtime["page_w"] = msg["width"]
    last_sent["tile"] = None
    last_sent["page"] = None
    draw(force_page=app.page_open)


@app.on_message("page_open")
def on_page_open(_):
    last_sent["page"] = None
    draw(force_page=True)


@app.on_message("shutdown")
def on_shutdown(_):
    shared["stop"] = True
    save_pet_state(pet_data)


def anim_tick():
    advanced, _ = animator.step(runtime["state"])
    if advanced:
        _refresh_state()
        draw()


app.every(0.11, anim_tick)
_refresh_state()
draw(force_page=True)
threading.Thread(target=sensor_loop, daemon=True).start()
app.run()
