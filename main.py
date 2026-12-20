"""Notch Pet: smooth white vector cat living in Fenn's open notch."""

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
import pet
from pet.animation import PetAnimator, _STATE_POSES
from pet.mood import DEFAULT_MOOD_SCORE, check_reunion_kind, decay_mood_active, mood_label_from_score
from pet.reactions import SystemReactionController
from pet.render import render_pet_canvas
from pet.shapes import name_tag_bounds
from pet.species import SPECIES_ORDER, UNLOCK_RULES, get_species
from pet.states import (
    DEFAULT_REACTION_TOGGLES,
    PetStateMachine,
    compute_stage,
    mood_label,
    xp_for_next_stage,
)
from pet.unlocks import DEFAULT_NAMES, evaluate_unlocks, get_effective_unlocked, switch_species
from sensors import (
    DownloadsWatcher,
    GamingMonitor,
    MediaSessionReader,
    is_cursor_in_notch,
    read_active_window,
    read_cpu_and_battery,
    read_cursor_norm,
    read_cursor_side,
    read_idle_seconds,
    read_meeting_status,
    read_network_status,
)

app = fenn.Plugin()
STATE_FILE = os.path.join(app.data_dir, "state.json")
FOCUS_SECONDS = 25 * 60
MIN_DAILY_ACTIVE_FOR_STREAK = 10.0
NAME_TAG_DURATION = 3.0
NAME_TAG_FADE = 0.6

_PICKER_PREVIEW_POSE = {
    **_STATE_POSES["idle"],
    "state": "idle", "prev_state": "idle", "blend": 1.0, "phase": 0.4, "state_age": 1.0,
    "tail_phase": 0.3, "body_x": 0.0, "head_x": 0.0, "breath": 0.2,
    "ear_twitch": 0.0, "ear_twitch_side": 1, "cursor_x": 0.0,
    "chomp": 0.0, "pant": 0.0, "yawn": 0.0, "mood_label": "content",
    "facing_away": 0.0, "happy_blend": 0.0, "behavior": None,
    "beh_prog": 0.0, "beh_env": 0.0, "eat_kind": "plain", "eat_prog": 0.0,
    "play": None, "play_tired": False, "purr_intensity": 0.0,
    "sys_prog": 0.0, "critical_low_bat": False, "gaming_stress": 0,
    "unlock_banner": None, "unlock_prog": 0.0,
}


def _today_iso():
    return dt.date.today().isoformat()


def _days_between(older_iso, newer_iso):
    try:
        return (dt.date.fromisoformat(newer_iso) - dt.date.fromisoformat(older_iso)).days
    except (TypeError, ValueError):
        return 0


def _fresh_stats(name="Mochi", muted=False, toggles=None):
    today = _today_iso()
    now_ts = time.time()
    return {
        "name": name,
        "birth_date": today,
        "age_days": 0,
        "xp": 0,
        "stage": "kitten",
        "current_mood": "Chill",
        "mood_score": DEFAULT_MOOD_SCORE,
        "mood_label": mood_label_from_score(DEFAULT_MOOD_SCORE),
        "mood_decay_bucket_sec": 0.0,
        "last_active_ts": now_ts,
        "last_interaction_ts": now_ts,
        "total_focus_minutes": 0.0,
        "today_date": today,
        "today_active_minutes": 0.0,
        "last_qualified_date": "",
        "current_streak": 0,
        "longest_streak": 0,
        "total_pets": 0,
        "treats_fed": 0,
        "play_sessions": 0,
        "last_seen": today,
        "last_care_ts": now_ts,
        "muted": muted,
        "species": "cat",
        "unlocked_species": ["cat"],
        "celebrated_unlocks": ["cat"],
        "midnight_crossings": 0,
        "user_named": False,
        "debug_unlock_all": False,
        "game_processes": [],
        "toggles": dict(toggles or DEFAULT_REACTION_TOGGLES),
    }


def load_pet_state():
    """Loads state.json from FENN_DATA_DIR with safe defaults and backward migration."""
    base = _fresh_stats()
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            for key in (
                "name", "birth_date", "xp", "total_focus_minutes",
                "mood_score", "mood_label", "mood_decay_bucket_sec",
                "last_active_ts", "last_interaction_ts",
                "today_date", "today_active_minutes", "last_qualified_date",
                "current_streak", "longest_streak", "total_pets",
                "treats_fed", "play_sessions", "last_seen", "last_care_ts", "muted",
                "species", "unlocked_species", "celebrated_unlocks",
                "midnight_crossings", "debug_unlock_all", "game_processes",
            ):
                if key in raw and raw[key] is not None:
                    base[key] = raw[key]
            # Migrate user_named cleanly so existing custom names are never overwritten
            if "user_named" in raw:
                base["user_named"] = bool(raw["user_named"])
            else:
                base["user_named"] = bool(raw.get("name") and raw["name"] not in DEFAULT_NAMES.values())
            # Migrate legacy streak_days field if present
            if "current_streak" not in raw and raw.get("streak_days"):
                base["current_streak"] = int(raw["streak_days"])
                base["longest_streak"] = max(int(base["longest_streak"]), base["current_streak"])
            if isinstance(raw.get("toggles"), dict):
                for tk in DEFAULT_REACTION_TOGGLES:
                    if tk in raw["toggles"]:
                        base["toggles"][tk] = bool(raw["toggles"][tk])
    except (OSError, ValueError):
        pass
    if base.get("species") not in SPECIES_ORDER:
        base["species"] = "cat"
    evaluate_unlocks(base)
    if base["species"] not in get_effective_unlocked(base):
        base["species"] = "cat"
    sync_derived_fields(base)
    return base


def sync_derived_fields(data, state="idle"):
    """Keeps age_days, stage, mood_label, and current_mood consistent inside state.json."""
    today = _today_iso()
    if not data.get("birth_date"):
        data["birth_date"] = today
    data["age_days"] = max(0, _days_between(data["birth_date"], today))
    data["stage"] = compute_stage(int(data.get("xp", 0)))
    data["mood_label"] = mood_label_from_score(data.get("mood_score", DEFAULT_MOOD_SCORE))
    data["current_mood"] = mood_label(state)


def save_pet_state(data):
    """Atomically writes state.json to FENN_DATA_DIR."""
    tmp = STATE_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STATE_FILE)
    except OSError as exc:
        app.log(f"Failed to save state.json: {exc}", "warn")


def roll_day_and_streaks(data, while_running=False):
    """Handles midnight rollovers and 10-minute active-day streak qualification."""
    today = _today_iso()
    changed = False

    if while_running and runtime.get("session_date") != today:
        runtime["session_date"] = today
        data["midnight_crossings"] = int(data.get("midnight_crossings", 0)) + 1
        changed = True

    if data.get("today_date") != today:
        data["today_date"] = today
        data["today_active_minutes"] = 0.0
        last_q = data.get("last_qualified_date") or ""
        if last_q and _days_between(last_q, today) > 1:
            data["current_streak"] = 0
        changed = True

    if data.get("last_seen") != today:
        data["last_seen"] = today
        changed = True

    # Qualify today once active minutes reach >= 10 (never double-counts across restarts)
    if float(data.get("today_active_minutes", 0.0)) >= MIN_DAILY_ACTIVE_FOR_STREAK:
        if data.get("last_qualified_date") != today:
            last_q = data.get("last_qualified_date") or ""
            if last_q and _days_between(last_q, today) == 1:
                data["current_streak"] = int(data.get("current_streak", 0)) + 1
            else:
                data["current_streak"] = 1
            data["longest_streak"] = max(
                int(data.get("longest_streak", 0)),
                int(data["current_streak"]),
            )
            data["last_qualified_date"] = today
            data["xp"] = int(data.get("xp", 0)) + 20
            changed = True

    return changed


pet_data = load_pet_state()
_reunion_kind = check_reunion_kind(pet_data)
pet_data["last_active_ts"] = time.time()
if roll_day_and_streaks(pet_data):
    sync_derived_fields(pet_data)
save_pet_state(pet_data)

fsm = PetStateMachine()
sys_reactions = SystemReactionController()
animator = PetAnimator(initial_mood=pet_data.get("mood_label", "content"), species=pet_data.get("species", "cat"))
if _reunion_kind:
    animator.behaviors.trigger(_reunion_kind)

runtime = {
    "tile_size": "wide",
    "tile_w": 104,
    "tile_h": 36,
    "page_w": 536,
    "page_tab": 0,  # 0=Stats, 1=Settings
    "session_date": _today_iso(),
    "reset_armed": False,
    "state": "idle",
    "prev_state": "idle",
    "focus_active": False,
    "focus_ends_at": 0.0,
    "purr_active": False,
    "purr_bucket": 0.0,
    "active_xp_bucket": 0.0,
    "last_habit_ts": time.monotonic(),
    "last_save_ts": time.monotonic(),
    "last_play_ts": 0.0,
    "in_notch": False,
    "name_tag_until": 0.0,
    "last_hover_poll": 0.0,
    "name_draft": None,
    "debug_ctx": None,
    "debug_ctx_until": 0.0,
    "debug_gaming_stress": 0,
    "sensors": {
        "cpu_percent": 0.0,
        "gpu_percent": 0.0,
        "battery_percent": None,
        "plugged_in": True,
        "idle_seconds": 0.0,
        "cursor_side": 0,
        "in_notch": False,
        "media_playing": False,
        "media_title": "",
        "media_backend": "none",
        "window_title": "",
        "is_coding": False,
        "is_fullscreen": False,
        "is_meeting": False,
        "is_gaming": False,
        "gaming_stress": 0,
        "net_connected": True,
        "download_done": None,
    },
}

shared = {"stop": False}
last_sent = {"tile": None, "page": None}


def _ignored_days():
    last_care = float(pet_data.get("last_care_ts") or time.time())
    return max(0.0, (time.time() - last_care) / 86400.0)


def _name_tag_alpha():
    rem = runtime["name_tag_until"] - time.monotonic()
    if rem <= 0.0:
        return 0.0
    if rem >= NAME_TAG_FADE:
        return 1.0
    return max(0.0, min(1.0, rem / NAME_TAG_FADE))


def _record_play_session():
    now = time.monotonic()
    if now - runtime["last_play_ts"] >= 120.0:
        pet_data["play_sessions"] = int(pet_data.get("play_sessions", 0)) + 1
        pet.add_mood(pet_data, 8)
        runtime["last_play_ts"] = now


def _effective_sensors():
    sdata = dict(runtime["sensors"])
    now = time.monotonic()
    if runtime["debug_ctx"] and now < runtime["debug_ctx_until"]:
        if runtime["debug_ctx"] == "meeting":
            sdata["is_meeting"] = True
        elif runtime["debug_ctx"] == "gaming":
            sdata["is_gaming"] = True
            sdata["gaming_stress"] = runtime["debug_gaming_stress"]
    else:
        runtime["debug_ctx"] = None
    return sdata


def _refresh_state():
    eff_sensors = _effective_sensors()
    sys_react, sys_age, sys_prog, critical_low_bat = sys_reactions.update(eff_sensors, pet_data["toggles"])
    runtime["sensors"]["download_done"] = None

    new_state = fsm.evaluate(
        eff_sensors,
        pet_data["toggles"],
        focus_active=runtime["focus_active"],
        ignored_days=_ignored_days(),
        sys_reaction=sys_react,
    )
    if new_state != runtime["state"]:
        if new_state in ("dance", "wake", "focus") and runtime["state"] not in ("dance", "wake", "focus"):
            _record_play_session()
        runtime["prev_state"] = runtime["state"]
    runtime["state"] = new_state
    sync_derived_fields(pet_data, state=new_state)
    animator.set_state(
        new_state,
        cursor_side=eff_sensors.get("cursor_side", 0),
        mood_label=pet_data.get("mood_label", "content"),
        critical_low_bat=critical_low_bat,
        sys_reaction_prog=sys_prog,
        gaming_stress=eff_sensors.get("gaming_stress", 0),
    )


def _check_unlocks():
    new_unlocks = evaluate_unlocks(pet_data)
    if new_unlocks:
        sp = get_species(new_unlocks[-1])
        animator.trigger_unlock_celebration(sp.display_name)
        save_pet_state(pet_data)


def _update_growth(dt_sec):
    # Cap delta to prevent sleep/hibernate jumps from inflating active minutes
    dt_capped = max(0.0, min(dt_sec, 10.0))

    if runtime["focus_active"] and time.time() >= runtime["focus_ends_at"]:
        runtime["focus_active"] = False
        pet_data["xp"] = int(pet_data.get("xp", 0)) + 25
        fsm.trigger("wake", duration=4.0)

    idle_sec = float(runtime["sensors"].get("idle_seconds", 0.0))
    if idle_sec < 120.0 and dt_capped > 0.0:
        pet_data["last_active_ts"] = time.time()
        mins = dt_capped / 60.0
        pet_data["total_focus_minutes"] = float(pet_data.get("total_focus_minutes", 0.0)) + mins
        pet_data["today_active_minutes"] = float(pet_data.get("today_active_minutes", 0.0)) + mins

        # Decay 1 mood point per 20 minutes of active PC time with no interaction
        decay_mood_active(pet_data, dt_capped)

        rate = 2.0 if runtime["focus_active"] else 0.5
        runtime["active_xp_bucket"] += mins * rate
        if runtime["active_xp_bucket"] >= 1.0:
            gained = int(runtime["active_xp_bucket"])
            runtime["active_xp_bucket"] -= gained
            pet_data["xp"] = int(pet_data.get("xp", 0)) + gained

    roll_day_and_streaks(pet_data, while_running=True)
    sync_derived_fields(pet_data, state=runtime["state"])
    _check_unlocks()

    # Persist every 60 seconds
    if time.monotonic() - runtime["last_save_ts"] >= 60.0:
        save_pet_state(pet_data)
        runtime["last_save_ts"] = time.monotonic()


def _tile_canvas_size():
    sz = runtime["tile_size"]
    w = int(runtime["tile_w"] or (44 if sz == "small" else 104))
    h = int(runtime["tile_h"] or (104 if sz == "large" else 36))
    if sz == "small":
        return w, h, True
    if sz == "large":
        return w, max(32, h - 28), False
    return max(48, w - 34), h, False


def build_tile_view(pose):
    sz = runtime["tile_size"]
    w = int(runtime["tile_w"] or (44 if sz == "small" else 104))
    h = int(runtime["tile_h"] or (104 if sz == "large" else 36))
    can_w, can_h, compact = _tile_canvas_size()
    stage = pet_data["stage"]
    mood = pet_data["current_mood"]
    name = pet_data.get("name") or "Mochi"
    tag_alpha = _name_tag_alpha()
    tip = f"{name} · {stage.title()} · {mood} — Click cat to pet, click tag/stats icon for stats"

    cat_can = render_pet_canvas(
        can_w, can_h, stage, pose, species=pet_data.get("species", "cat"),
        compact=compact, muted=pet_data["muted"],
        name_tag=name if tag_alpha > 0.02 else None,
        name_tag_alpha=tag_alpha,
        unlock_banner=pose.get("unlock_banner"),
        canvas_id="tile_pet", tooltip=tip,
    )

    if sz == "small":
        return cat_can

    if sz == "large":
        return fenn.column([
            cat_can,
            fenn.row([
                fenn.text(name, size="small", color="white", bold=True),
                fenn.spacer(),
                fenn.button("open_stats", icon="chart-bar", tooltip="View Stats & Settings"),
            ], align="center"),
        ], gap=2)

    # Default wide tile (104 x 36 points), strictly monochrome black & white
    return fenn.row([
        cat_can,
        fenn.column([
            fenn.text(mood[:8], size="small", color="dim"),
            fenn.button("open_stats", icon="chart-bar", tooltip="Stats & Settings"),
        ], gap=1, align="center", justify="center"),
    ], gap=4, align="center")


def build_page_view(pose):
    xp = int(pet_data.get("xp", 0))
    stage = pet_data["stage"]
    floor_xp, next_xp = xp_for_next_stage(xp)
    xp_frac = 1.0 if next_xp == floor_xp else max(0.0, min(1.0, (xp - floor_xp) / (next_xp - floor_xp)))
    name = pet_data.get("name") or "Mochi"
    mood = pet_data["current_mood"]
    age_days = int(pet_data.get("age_days", 0))
    focus_mins = float(pet_data.get("total_focus_minutes", 0.0))
    focus_hours = focus_mins / 60.0
    today_m = float(pet_data.get("today_active_minutes", 0.0))
    cur_streak = int(pet_data.get("current_streak", 0))
    best_streak = int(pet_data.get("longest_streak", 0))

    can_w = max(240, int(runtime["page_w"]) - 32)
    cat_can = render_pet_canvas(
        can_w, 120, stage, pose, species=pet_data.get("species", "cat"),
        compact=False, muted=pet_data["muted"], keys=True, canvas_id="page_pet",
        unlock_banner=pose.get("unlock_banner"),
        tooltip="Click pet to pet, flick yarn ball, or hold Space/P (purr) or L (laser)!",
    )

    if runtime["focus_active"]:
        rem_m = max(1, int((runtime["focus_ends_at"] - time.time()) // 60) + 1)
        focus_label = f"Stop Focus ({rem_m}m)"
    else:
        focus_label = "Focus 25m"

    laser_on = bool(pose.get("play", {}).get("laser_active"))
    controls = fenn.row([
        fenn.button("act_pet", label="Pet", icon="heart"),
        fenn.button("act_purr", label="Purring" if runtime["purr_active"] else "Purr", icon="hand-heart", primary=runtime["purr_active"]),
        fenn.button("act_yarn", label="Yarn", icon="basketball"),
        fenn.button("act_laser", label="Laser On" if laser_on else "Laser", icon="crosshair", primary=laser_on),
        fenn.button("act_focus", label=focus_label, icon="timer"),
        fenn.button(
            "act_mute",
            label="Muted" if pet_data["muted"] else "Bubbles",
            icon="speaker-slash" if pet_data["muted"] else "speaker-high",
        ),
        fenn.spacer(),
        fenn.chips("page_tab", ["Stats", "Settings"], selected=runtime["page_tab"]),
    ], gap=4, align="center")

    body = [cat_can, controls]

    if runtime["page_tab"] == 0:
        lasting_mood = f"{pet_data.get('mood_label', 'content').title()} ({int(round(pet_data.get('mood_score', DEFAULT_MOOD_SCORE)))})"
        sp_name = get_species(pet_data.get("species", "cat")).display_name
        stats_card = fenn.card([
            fenn.row([
                fenn.text(name, size="title", color="white", bold=True),
                fenn.text(f"· {sp_name} · {stage.title()}", size="body", color="dim"),
                fenn.spacer(),
                fenn.text(f"{mood} · {lasting_mood}", size="small", color="white"),
            ], gap=4, align="center"),
            fenn.progress(xp_frac, color="white"),
            fenn.grid(3, [
                fenn.column([
                    fenn.text("Age", size="small", color="dim"),
                    fenn.text(f"{age_days} d", color="white", bold=True, mono=True),
                ], gap=1),
                fenn.column([
                    fenn.text("Focus Time", size="small", color="dim"),
                    fenn.text(f"{focus_hours:.1f} h", color="white", bold=True, mono=True),
                ], gap=1),
                fenn.column([
                    fenn.text("XP", size="small", color="dim"),
                    fenn.text(f"{xp}", color="white", bold=True, mono=True),
                ], gap=1),
                fenn.column([
                    fenn.text("Streak", size="small", color="dim"),
                    fenn.text(f"{cur_streak} d", color="white", bold=True, mono=True),
                ], gap=1),
                fenn.column([
                    fenn.text("Best Streak", size="small", color="dim"),
                    fenn.text(f"{best_streak} d", color="white", bold=True, mono=True),
                ], gap=1),
                fenn.column([
                    fenn.text("Today Active", size="small", color="dim"),
                    fenn.text(f"{int(today_m)}/10 m", color="white", bold=True, mono=True),
                ], gap=1),
            ], gap=8),
            fenn.divider(),
            fenn.row([
                fenn.text(f"Pets: {int(pet_data.get('total_pets', 0))}", size="small", color="dim", mono=True),
                fenn.text(f"Treats: {int(pet_data.get('treats_fed', 0))}", size="small", color="dim", mono=True),
                fenn.text(f"Play: {int(pet_data.get('play_sessions', 0))}", size="small", color="dim", mono=True),
                fenn.spacer(),
            ], gap=12, align="center"),
        ], padding=10, gap=8)

        if runtime["reset_armed"]:
            reset_row = fenn.row([
                fenn.text("Reset all stats and age?", size="small", color="white"),
                fenn.spacer(),
                fenn.button("act_reset_cancel", label="Cancel"),
                fenn.button("act_reset_confirm", label="Confirm Reset", icon="trash"),
            ], gap=6, align="center")
        else:
            reset_row = fenn.row([
                fenn.text(f"Born {pet_data.get('birth_date', _today_iso())}", size="small", color="faint"),
                fenn.spacer(),
                fenn.button("act_reset_arm", label="Reset stats", icon="arrow-counter-clockwise"),
            ], gap=6, align="center")

        body.extend([stats_card, reset_row])

    else:
        effective_unlocked = set(get_effective_unlocked(pet_data))
        cur_species = pet_data.get("species", "cat")
        picker_items = []
        for sid in SPECIES_ORDER:
            sp = get_species(sid)
            is_unlocked = sid in effective_unlocked
            is_active = (sid == cur_species)
            if is_unlocked:
                prev = render_pet_canvas(
                    44, 42, "young", _PICKER_PREVIEW_POSE,
                    species=sid, compact=False, muted=True,
                    canvas_id=f"pick:{sid}", tooltip=f"Switch to {sp.display_name}",
                )
                picker_items.append(fenn.column([
                    prev,
                    fenn.button(f"pick:{sid}", label="Active" if is_active else sp.display_name, primary=is_active),
                ], gap=2, align="center"))
            else:
                prev = render_pet_canvas(
                    44, 42, "young", _PICKER_PREVIEW_POSE,
                    species=sid, compact=False, silhouette_only=True,
                    tooltip=f"Locked: {UNLOCK_RULES[sid]['label']}",
                )
                picker_items.append(fenn.column([
                    prev,
                    fenn.row([
                        fenn.icon("lock", size=12, color="dim"),
                        fenn.text(sp.display_name, size="small", color="white", bold=True),
                    ], gap=2, align="center"),
                    fenn.text(UNLOCK_RULES[sid]["label"], size="small", color="faint", wrap=True),
                ], gap=2, align="center"))

        species_card = fenn.card([
            fenn.row([
                fenn.text("Species", color="white", bold=True),
                fenn.spacer(),
                fenn.text(f"{len(effective_unlocked)}/{len(SPECIES_ORDER)} unlocked", size="small", color="dim"),
            ], align="center"),
            fenn.grid(5, picker_items, gap=6),
        ], padding=10, gap=6)

        toggles = pet_data["toggles"]
        toggle_items = [
            ("sleep", "Sleep (idle 5m)"),
            ("meeting", "Meeting mode (mic/call)"),
            ("gaming", "Gaming mode (game/GPU)"),
            ("dance", "Dance (music)"),
            ("hot", "Hot (CPU >= 85%)"),
            ("focus", "Focus (timer)"),
            ("window_focus", "Focus (IDE window)"),
            ("tired", "Tired (battery < 20%)"),
            ("night", "Night (1am-5am)"),
            ("eat", "Eat (dropped file)"),
            ("downloads", "Downloads reaction"),
        ]
        input_name = name if runtime["name_draft"] is None else runtime["name_draft"]
        settings_card = fenn.card([
            fenn.row([
                fenn.text("Name", color="white", bold=True),
                fenn.text_input("pet_name", value=input_name, hint="Pet name...", width=180, live=True),
                fenn.spacer(),
                fenn.text("Drop a file on page to feed", size="small", color="faint"),
            ], gap=8, align="center"),
            fenn.divider(),
            fenn.grid(2, [
                fenn.toggle(f"tog:{k}", toggles.get(k, True), label=lbl)
                for k, lbl in toggle_items
            ], gap=6),
        ], padding=10, gap=8)
        debug_card = fenn.card([
            fenn.text("Test Behaviors & Moods", size="small", color="dim", bold=True),
            fenn.row([
                fenn.button("dbg_beh:groom", label="Groom"),
                fenn.button("dbg_beh:tail_chase", label="Chase"),
                fenn.button("dbg_beh:stretch", label="Stretch"),
                fenn.button("dbg_beh:knock", label="Knock"),
                fenn.button("dbg_beh:reunion_joy", label="Reunion"),
            ], gap=4),
            fenn.row([
                fenn.button("dbg_mood:10", label="Sulking"),
                fenn.button("dbg_mood:30", label="Bored"),
                fenn.button("dbg_mood:55", label="Content"),
                fenn.button("dbg_mood:85", label="Happy"),
            ], gap=4),
            fenn.row([
                fenn.button("dbg_sys:charging", label="Plug In"),
                fenn.button("dbg_sys:battery_full", label="Full Bat"),
                fenn.button("dbg_sys:net_drop", label="Net Drop"),
                fenn.button("dbg_sys:net_reconnect", label="Reconnect"),
                fenn.button("dbg_sys:download_done", label="Download"),
            ], gap=4),
            fenn.row([
                fenn.button("dbg_ctx:meeting", label="Meeting"),
                fenn.button("dbg_ctx:gaming0", label="Gaming"),
                fenn.button("dbg_ctx:gaming2", label="Game Lag"),
                fenn.button("dbg_ctx:clear", label="End Ctx"),
                fenn.button("dbg_unlock_all", label="Relock" if pet_data.get("debug_unlock_all") else "Unlock All"),
            ], gap=4),
        ], padding=8, gap=6)
        body.extend([species_card, settings_card, debug_card])

    actions = [
        {"id": "tab_stats", "icon": "chart-bar", "tooltip": "Stats"},
        {"id": "tab_settings", "icon": "sliders", "tooltip": "Settings"},
    ]
    return fenn.column(body, gap=8, scroll=True, id="notchpet_page"), actions


def draw(force_page=False):
    cx, cy = (None, None)
    if animator.play.laser_active:
        cx, cy = read_cursor_norm()
    pose = animator.step(cursor_nx=cx, cursor_ny=cy)
    purr_pts = animator.pop_mood_points()
    if purr_pts > 0:
        pet.add_mood(pet_data, purr_pts)
    runtime["purr_active"] = animator.hold.holding

    tile_node = build_tile_view(pose)
    tile_str = json.dumps(tile_node, sort_keys=True)
    if tile_str != last_sent["tile"]:
        last_sent["tile"] = tile_str
        fenn.emit({"type": "tile", "view": json.loads(tile_str)})

    if app.page_open or force_page:
        page_node, page_actions = build_page_view(pose)
        page_str = json.dumps({"view": page_node, "actions": page_actions}, sort_keys=True)
        if page_str != last_sent["page"] or force_page:
            last_sent["page"] = page_str
            parsed = json.loads(page_str)
            app.page(parsed["view"], actions=parsed["actions"])


# Background sensor thread -------------------------------------------------------

def sensor_loop():
    media = MediaSessionReader()
    dl_watcher = DownloadsWatcher()
    gaming_mon = GamingMonitor(game_exes=pet_data.get("game_processes"))
    read_cpu_and_battery()
    while not shared["stop"]:
        t0 = time.monotonic()
        try:
            cb = read_cpu_and_battery()
            idle_sec = read_idle_seconds()
            cursor_side = read_cursor_side()
            in_notch = is_cursor_in_notch()
            med = media.read()
            win = read_active_window()
            meet = read_meeting_status(fg_exe=win["exe"], fg_title=win["title"])
            gam = gaming_mon.poll(
                fg_exe=win["exe"],
                is_fullscreen=win["is_fullscreen"],
                cpu_percent=cb["cpu_percent"],
            )
            net = read_network_status()
            dl_file = dl_watcher.poll()
            app._inbox.put({
                "type": "sensors",
                "cpu_percent": cb["cpu_percent"],
                "gpu_percent": gam["gpu_percent"],
                "battery_percent": cb["battery_percent"],
                "plugged_in": cb["plugged_in"],
                "idle_seconds": idle_sec,
                "cursor_side": cursor_side,
                "in_notch": in_notch,
                "media_playing": med["playing"],
                "media_title": med["title"],
                "media_backend": med["backend"],
                "window_title": win["title"],
                "is_coding": win["is_coding"],
                "is_fullscreen": win["is_fullscreen"],
                "is_meeting": meet["is_meeting"],
                "is_gaming": gam["is_gaming"],
                "gaming_stress": gam["gaming_stress"],
                "net_connected": net["connected"],
                "download_done": dl_file,
            })
        except Exception as exc:
            app.log(f"Sensor poll error: {exc}", "warn")

        elapsed = time.monotonic() - t0
        # Poll slowly (3.5s) normally, or 1.5s while cursor is in notch
        step_s = 1.5 if runtime.get("in_notch") else 3.5
        time.sleep(max(0.4, step_s - elapsed))
    media.close()
    gaming_mon.close()


@app.on_message("sensors")
def on_sensors(msg):
    now = time.monotonic()
    dt_sec = max(0.0, now - runtime["last_habit_ts"])
    runtime["last_habit_ts"] = now
    runtime["sensors"] = msg

    now_in_notch = bool(msg.get("in_notch", False))
    if now_in_notch and not runtime["in_notch"]:
        runtime["name_tag_until"] = now + NAME_TAG_DURATION
    runtime["in_notch"] = now_in_notch

    _update_growth(dt_sec)
    _refresh_state()
    draw()


# Fenn interactions --------------------------------------------------------------

def _pet_reaction():
    if runtime["state"] == "meeting":
        return
    pet_data["last_care_ts"] = time.time()
    pet_data["total_pets"] = int(pet_data.get("total_pets", 0)) + 1
    animator.behaviors.note_interaction()
    pet.add_mood(pet_data, 5)
    fsm.trigger("love", duration=3.0)
    _refresh_state()
    save_pet_state(pet_data)
    draw(force_page=app.page_open)


def _open_stats_page():
    runtime["page_tab"] = 0
    runtime["reset_armed"] = False
    app.open_page()
    draw(force_page=True)


def _handle_canvas_click(val, can_w, can_h):
    """Handles clicks on tile_pet / page_pet: yarn flick, cat pet, or double-click hold-purr."""
    if isinstance(val, dict) and can_w > 0 and can_h > 0:
        nx = float(val.get("x", 0.0)) / can_w
        ny = float(val.get("y", 0.0)) / can_h
        # Click on or near yarn ball (or outer edge while playing) flicks the ball
        if animator.play.hit_test_yarn(nx, ny) or (abs(nx - 0.44) > 0.24 and animator.play.mode == "yarn"):
            animator.behaviors.note_interaction()
            if animator.play.flick_yarn(nx, ny):
                pet_data["play_sessions"] = int(pet_data.get("play_sessions", 0)) + 1
                pet.add_mood(pet_data, 8)
            _refresh_state()
            save_pet_state(pet_data)
            draw(force_page=app.page_open)
            return

    res = animator.hold.on_cat_click()
    if res == "short_pet":
        _pet_reaction()
    else:
        animator.behaviors.note_interaction()
        if res == "hold_start":
            pet.add_mood(pet_data, 1)
        _refresh_state()
        save_pet_state(pet_data)
        draw(force_page=app.page_open)


@app.on_message("event")
def on_event(msg):
    eid = msg.get("id", "")
    kind = msg.get("kind", "")
    val = msg.get("value")

    if eid == "tile_pet" and kind == "click":
        can_w, can_h, compact = _tile_canvas_size()
        if _name_tag_alpha() > 0.05 and isinstance(val, dict):
            s = min(can_w, can_h) / 34.0 if compact else min(can_w / 50.0, can_h / 42.0)
            tx, ty, tw, th, _ = name_tag_bounds(can_w, pet_data.get("name") or "Mochi", s=s)
            cx = float(val.get("x", -1))
            cy = float(val.get("y", -1))
            if tx <= cx <= tx + tw + 4 and ty <= cy <= ty + th + 4:
                _open_stats_page()
                return
        _handle_canvas_click(val, can_w, can_h)
        return

    if eid == "page_pet" and kind == "click":
        can_w = max(240, int(runtime["page_w"]) - 32)
        _handle_canvas_click(val, can_w, 120)
        return

    if eid == "page_pet" and kind == "key" and isinstance(val, dict):
        key = str(val.get("key", ""))
        if key in ("Space", "P"):
            animator.hold.on_key_hold()
            animator.behaviors.note_interaction()
        elif key == "L":
            nx, ny = read_cursor_norm()
            if animator.play.pulse_laser(nx, ny):
                pet_data["play_sessions"] = int(pet_data.get("play_sessions", 0)) + 1
                pet.add_mood(pet_data, 8)
                save_pet_state(pet_data)
            animator.behaviors.note_interaction()
        elif animator.play.laser_active and key in ("Left", "Right", "Up", "Down", "A", "D", "W", "S"):
            dx = -0.06 if key in ("Left", "A") else (0.06 if key in ("Right", "D") else 0.0)
            dy = -0.06 if key in ("Up", "W") else (0.06 if key in ("Down", "S") else 0.0)
            animator.play.pulse_laser(animator.play.lx + dx, animator.play.ly + dy)
        elif key == "U":
            pet_data["debug_unlock_all"] = not pet_data.get("debug_unlock_all", False)
            if not pet_data["debug_unlock_all"] and pet_data.get("species") not in get_effective_unlocked(pet_data):
                switch_species(pet_data, "cat")
                animator.set_species("cat")
            save_pet_state(pet_data)
        _refresh_state()
        draw(force_page=app.page_open)
        return

    if eid == "act_pet" and kind == "click":
        _pet_reaction()
        return
    if eid == "open_stats" and kind == "click":
        _open_stats_page()
        return
    if eid == "tab_stats" and kind == "click":
        runtime["page_tab"] = 0
        runtime["reset_armed"] = False
        if runtime["name_draft"] is not None:
            runtime["name_draft"] = None
            save_pet_state(pet_data)
    elif eid == "tab_settings" and kind == "click":
        runtime["page_tab"] = 1
        runtime["reset_armed"] = False
    elif eid == "page_tab" and kind == "change":
        runtime["page_tab"] = int(val.get("index", 0) if isinstance(val, dict) else 0)
        runtime["reset_armed"] = False
        if runtime["page_tab"] == 0 and runtime["name_draft"] is not None:
            runtime["name_draft"] = None
            save_pet_state(pet_data)
    elif eid == "act_purr" and kind == "click":
        animator.behaviors.note_interaction()
        if animator.hold.toggle_click_hold():
            pet.add_mood(pet_data, 1)
        _refresh_state()
        save_pet_state(pet_data)
    elif eid == "act_yarn" and kind == "click":
        animator.behaviors.note_interaction()
        if animator.play.flick_yarn():
            pet_data["play_sessions"] = int(pet_data.get("play_sessions", 0)) + 1
            pet.add_mood(pet_data, 8)
            save_pet_state(pet_data)
        _refresh_state()
    elif eid == "act_laser" and kind == "click":
        animator.behaviors.note_interaction()
        if animator.play.toggle_laser_mode():
            pet_data["play_sessions"] = int(pet_data.get("play_sessions", 0)) + 1
            pet.add_mood(pet_data, 8)
            save_pet_state(pet_data)
        _refresh_state()
    elif eid == "act_focus" and kind == "click":
        runtime["focus_active"] = not runtime["focus_active"]
        animator.behaviors.note_interaction()
        if runtime["focus_active"]:
            runtime["focus_ends_at"] = time.time() + FOCUS_SECONDS
            _record_play_session()
        _refresh_state()
        save_pet_state(pet_data)
    elif eid.startswith("dbg_beh:") and kind == "click":
        bname = eid.split(":", 1)[1]
        if bname in ("groom", "tail_chase", "stretch", "knock"):
            fsm.trigger("idle", duration=4.5)
        animator.behaviors.trigger(bname)
        _refresh_state()
    elif eid.startswith("dbg_mood:") and kind == "click":
        val_m = float(eid.split(":", 1)[1])
        pet_data["mood_score"] = val_m
        pet_data["mood_label"] = mood_label_from_score(val_m)
        _refresh_state()
        save_pet_state(pet_data)
    elif eid.startswith("dbg_sys:") and kind == "click":
        rname = eid.split(":", 1)[1]
        dur = 15.0 if rname == "net_drop" else (5.2 if rname == "download_done" else 4.2)
        sys_reactions.trigger(rname, duration=dur)
        _refresh_state()
    elif eid.startswith("dbg_ctx:") and kind == "click":
        cname = eid.split(":", 1)[1]
        now_m = time.monotonic()
        if cname == "meeting":
            runtime["debug_ctx"] = "meeting"
            runtime["debug_ctx_until"] = now_m + 12.0
        elif cname == "gaming0":
            runtime["debug_ctx"] = "gaming"
            runtime["debug_gaming_stress"] = 0
            runtime["debug_ctx_until"] = now_m + 12.0
        elif cname == "gaming2":
            runtime["debug_ctx"] = "gaming"
            runtime["debug_gaming_stress"] = 2
            runtime["debug_ctx_until"] = now_m + 12.0
        else:
            runtime["debug_ctx"] = None
            runtime["debug_ctx_until"] = 0.0
        _refresh_state()
    elif eid.startswith("pick:") and kind == "click":
        sid = eid.split(":", 1)[1]
        if switch_species(pet_data, sid):
            runtime["name_draft"] = None
            animator.set_species(sid)
            _refresh_state()
            save_pet_state(pet_data)
    elif eid == "dbg_unlock_all" and kind == "click":
        pet_data["debug_unlock_all"] = not pet_data.get("debug_unlock_all", False)
        if not pet_data["debug_unlock_all"] and pet_data.get("species") not in get_effective_unlocked(pet_data):
            switch_species(pet_data, "cat")
            runtime["name_draft"] = None
            animator.set_species("cat")
        _refresh_state()
        save_pet_state(pet_data)
    elif eid == "act_mute" and kind == "click":
        pet_data["muted"] = not pet_data.get("muted", False)
        save_pet_state(pet_data)
    elif eid == "act_reset_arm" and kind == "click":
        runtime["reset_armed"] = True
    elif eid == "act_reset_cancel" and kind == "click":
        runtime["reset_armed"] = False
    elif eid == "act_reset_confirm" and kind == "click":
        keep_name = pet_data.get("name") or "Mochi"
        keep_user_named = bool(pet_data.get("user_named", False))
        keep_muted = bool(pet_data.get("muted", False))
        keep_toggles = dict(pet_data.get("toggles", DEFAULT_REACTION_TOGGLES))
        keep_species = pet_data.get("species", "cat")
        keep_unlocked = list(pet_data.get("unlocked_species", ["cat"]))
        keep_celeb = list(pet_data.get("celebrated_unlocks", ["cat"]))
        keep_dbg_all = bool(pet_data.get("debug_unlock_all", False))
        pet_data.clear()
        pet_data.update(_fresh_stats(name=keep_name, muted=keep_muted, toggles=keep_toggles))
        pet_data["user_named"] = keep_user_named
        pet_data["species"] = keep_species
        pet_data["unlocked_species"] = keep_unlocked
        pet_data["celebrated_unlocks"] = keep_celeb
        pet_data["debug_unlock_all"] = keep_dbg_all
        runtime["focus_active"] = False
        runtime["reset_armed"] = False
        runtime["active_xp_bucket"] = 0.0
        runtime["last_habit_ts"] = time.monotonic()
        _refresh_state()
        save_pet_state(pet_data)
    elif eid == "pet_name" and kind in ("submit", "change"):
        raw_val = "" if val is None else str(val)
        runtime["name_draft"] = raw_val[:18]
        cleaned = raw_val.strip()[:18]
        if cleaned:
            pet_data["name"] = cleaned
            pet_data["user_named"] = True
            if kind == "submit":
                runtime["name_draft"] = None
                save_pet_state(pet_data)
        elif kind == "submit":
            runtime["name_draft"] = None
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
    # Never read, move, copy, or delete dropped files; check extension only.
    paths = msg.get("paths") or []
    if paths and pet_data["toggles"].get("eat", True):
        animator.behaviors.note_interaction()
        accepted, kind, gain = animator.feed.feed(paths)
        if accepted:
            pet_data["last_care_ts"] = time.time()
            pet_data["treats_fed"] = int(pet_data.get("treats_fed", 0)) + 1
            pet.add_mood(pet_data, gain)
            dur = 4.0 if kind == "fish" else 3.5
        else:
            dur = 2.6  # full: belly rub & refuse
        fsm.trigger("eat", duration=dur)
        _check_unlocks()
        _refresh_state()
        save_pet_state(pet_data)
        draw(force_page=app.page_open)


@app.on_message("hotkey")
def on_hotkey(_):
    runtime["page_tab"] = 0
    runtime["reset_armed"] = False
    app.show()
    draw(force_page=True)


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
    runtime["reset_armed"] = False
    draw(force_page=True)


@app.on_message("shutdown")
def on_shutdown(_):
    shared["stop"] = True
    pet_data["last_active_ts"] = time.time()
    sync_derived_fields(pet_data, state=runtime["state"])
    save_pet_state(pet_data)


def anim_tick():
    now_m = time.monotonic()
    # Lightweight 0.35s hover check when user is active so notch hover name tag appears promptly
    if runtime["state"] != "sleep" and (now_m - runtime["last_hover_poll"]) >= 0.35:
        runtime["last_hover_poll"] = now_m
        now_in = is_cursor_in_notch()
        if now_in and not runtime["in_notch"]:
            runtime["name_tag_until"] = now_m + NAME_TAG_DURATION
        runtime["in_notch"] = now_in

    _refresh_state()
    if app._timers:
        # Run 30fps while name tag is fading or high-motion state active
        interval = 0.033 if (0.0 < _name_tag_alpha() < 1.0) else animator.recommended_interval()
        app._timers[0][1] = interval
    draw()


app.every(0.085, anim_tick)
_refresh_state()
draw(force_page=True)
threading.Thread(target=sensor_loop, daemon=True).start()
app.run()
