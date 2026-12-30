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
from pet.animation import PetAnimator
from pet.events import EVENT_IDS, EVENT_META, get_active_event, get_next_event
from pet.render import render_pet_canvas
from pet.shapes import name_tag_bounds
from pet.species import (
    SPECIES_CATALOG,
    SPECIES_ORDER,
    check_species_unlocks,
    species_progress_text,
    stage_label,
)
from pet.traits import compute_personality_trait, get_trait_meta
from pet.states import (
    DEFAULT_REACTION_TOGGLES,
    PetStateMachine,
    compute_stage,
    mood_label,
    xp_for_next_stage,
)
from sensors import (
    MediaSessionReader,
    is_cursor_in_notch,
    read_active_window,
    read_cpu_and_battery,
    read_cursor_side,
    read_idle_seconds,
    read_meeting_active,
)

app = fenn.Plugin()
STATE_FILE = os.path.join(app.data_dir, "state.json")
FOCUS_OPTIONS = (15, 25, 50)
HYDRATE_INTERVAL_SEC = 45 * 60.0
EYE_REST_INTERVAL_SEC = 20 * 60.0
MIN_DAILY_ACTIVE_FOR_STREAK = 10.0
NAME_TAG_DURATION = 3.0
NAME_TAG_FADE = 0.6
PAGE_CANVAS_H = 96
_IMAGE_EXTS = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".avif", ".svg", ".ico", ".tif", ".tiff",
})
_ARCHIVE_EXTS = frozenset({".zip", ".exe", ".msi", ".7z", ".rar"})
_DOC_EXTS = frozenset({".pdf", ".docx", ".doc", ".txt", ".md"})


def _today_iso():
    return dt.date.today().isoformat()


def _days_between(older_iso, newer_iso):
    try:
        return (dt.date.fromisoformat(newer_iso) - dt.date.fromisoformat(older_iso)).days
    except (TypeError, ValueError):
        return 0


_PER_ANIMAL_KEYS = (
    "name", "custom_name", "birth_date", "age_days", "xp", "stage",
    "current_mood", "total_focus_minutes", "today_date", "today_active_minutes",
    "last_qualified_date", "current_streak", "longest_streak",
    "total_pets", "treats_fed", "play_sessions", "last_seen", "last_care_ts",
    "night_minutes", "gaming_minutes", "watching_minutes", "trait",
)


def _fresh_animal_stats(species="cat", name=None, custom_name=False):
    today = _today_iso()
    default_nm = SPECIES_CATALOG.get(species, SPECIES_CATALOG["cat"])["label"]
    return {
        "name": name if (custom_name and name) else default_nm,
        "custom_name": bool(custom_name and name),
        "birth_date": today,
        "age_days": 0,
        "xp": 0,
        "stage": "kitten",
        "current_mood": "Chill",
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
        "last_care_ts": time.time(),
        "night_minutes": 0.0,
        "gaming_minutes": 0.0,
        "watching_minutes": 0.0,
        "trait": "curious",
    }


def _fresh_stats(name="Cat", muted=False, toggles=None, species="cat"):
    prof = _fresh_animal_stats(species=species, name=name, custom_name=(name != SPECIES_CATALOG.get(species, SPECIES_CATALOG["cat"])["label"]))
    data = {
        "species": species,
        "unlocked_species": ["cat"],
        "pet_profiles": {species: dict(prof)},
        "focus_minutes": 25,
        "muted": muted,
        "toggles": dict(toggles or DEFAULT_REACTION_TOGGLES),
    }
    data.update(prof)
    return data


def _save_active_profile(data):
    """Stores the active animal's stats into data['pet_profiles'][species]."""
    sp = data.get("species", "cat")
    profiles = data.setdefault("pet_profiles", {})
    profiles[sp] = {k: data[k] for k in _PER_ANIMAL_KEYS if k in data}


def _load_profile_into_active(data, species):
    """Loads species' separate stats from pet_profiles (creating fresh if new)."""
    profiles = data.setdefault("pet_profiles", {})
    prof = profiles.get(species)
    if not isinstance(prof, dict):
        prof = _fresh_animal_stats(species=species)
        profiles[species] = dict(prof)
    else:
        base_prof = _fresh_animal_stats(species=species)
        for k in _PER_ANIMAL_KEYS:
            if k in prof and prof[k] is not None:
                base_prof[k] = prof[k]
        if not base_prof.get("custom_name"):
            base_prof["name"] = SPECIES_CATALOG.get(species, SPECIES_CATALOG["cat"])["label"]
        prof = base_prof
        profiles[species] = dict(prof)
    data["species"] = species
    for k in _PER_ANIMAL_KEYS:
        data[k] = prof[k]


def _switch_active_profile(data, new_species):
    """Saves current animal's stats and switches to new_species' separate stats."""
    _save_active_profile(data)
    _load_profile_into_active(data, new_species)
    roll_day_and_streaks(data)
    sync_derived_fields(data, state=runtime.get("state", "idle") if "runtime" in globals() else "idle")


def load_pet_state():
    """Loads state.json from FENN_DATA_DIR with safe defaults and backward migration."""
    base = _fresh_stats()
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            for key in ("species", "unlocked_species", "focus_minutes", "muted", *_PER_ANIMAL_KEYS):
                if key in raw and raw[key] is not None:
                    base[key] = raw[key]
            if "custom_name" not in raw:
                raw_nm = str(raw.get("name") or "").strip()
                base["custom_name"] = bool(raw_nm and raw_nm != "Mochi")
            if not base.get("custom_name"):
                base["name"] = SPECIES_CATALOG.get(base.get("species", "cat"), SPECIES_CATALOG["cat"])["label"]
            # Migrate legacy streak_days field if present
            if "current_streak" not in raw and raw.get("streak_days"):
                base["current_streak"] = int(raw["streak_days"])
                base["longest_streak"] = max(int(base["longest_streak"]), base["current_streak"])
            if isinstance(raw.get("toggles"), dict):
                for tk in DEFAULT_REACTION_TOGGLES:
                    if tk in raw["toggles"]:
                        base["toggles"][tk] = bool(raw["toggles"][tk])
            raw_un = raw.get("unlocked_species")
            base["unlocked_species"] = ([s for s in raw_un if s in SPECIES_CATALOG] if isinstance(raw_un, list) else []) or ["cat"]
            if base.get("species") not in SPECIES_CATALOG:
                base["species"] = "cat"
            if isinstance(raw.get("pet_profiles"), dict):
                base["pet_profiles"] = {k: v for k, v in raw["pet_profiles"].items() if k in SPECIES_CATALOG and isinstance(v, dict)}
                cur_sp = base.get("species", "cat")
                if cur_sp in base["pet_profiles"]:
                    _load_profile_into_active(base, cur_sp)
                else:
                    _save_active_profile(base)
            else:
                _save_active_profile(base)
    except (OSError, ValueError):
        pass
    sync_derived_fields(base)
    return base


def sync_derived_fields(data, state="idle"):
    """Keeps age_days, stage, and current_mood consistent inside state.json."""
    today = _today_iso()
    if not data.get("birth_date"):
        data["birth_date"] = today
    data["age_days"] = max(0, _days_between(data["birth_date"], today))
    data["stage"] = compute_stage(int(data.get("xp", 0)))
    data["current_mood"] = mood_label(state)
    data["trait"] = compute_personality_trait(data)
    newly = check_species_unlocks(data)
    if newly and "fsm" in globals() and "runtime" in globals():
        names = ", ".join(SPECIES_CATALOG[s]["label"] for s in newly)
        runtime["unlock_banner"] = f"Unlocked {names}!"
        runtime["unlock_banner_until"] = time.monotonic() + 8.0
        fsm.trigger("love", duration=3.5)


def save_pet_state(data):
    """Atomically writes state.json to FENN_DATA_DIR."""
    _save_active_profile(data)
    tmp = STATE_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STATE_FILE)
    except OSError as exc:
        app.log(f"Failed to save state.json: {exc}", "warn")


def roll_day_and_streaks(data):
    """Handles midnight rollovers and 10-minute active-day streak qualification."""
    today = _today_iso()
    changed = False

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
if roll_day_and_streaks(pet_data):
    sync_derived_fields(pet_data)
    save_pet_state(pet_data)

fsm = PetStateMachine()
animator = PetAnimator()

_SHORT_MOOD = {
    "Chill": "Chill",
    "Sleeping": "Sleep",
    "In Call": "Call",
    "Perky": "Perky",
    "Vibing": "Vibe",
    "Overheating": "Hot!",
    "Focused": "Focus",
    "Affectionate": "Love",
    "Low Battery": "Low",
    "Late Night": "Night",
    "Snack Time": "Yum",
    "Misses You": "Miss",
    "Charging": "Chrg",
    "Charged": "Full",
    "Hydrate": "Sip",
    "Watching": "Watch",
    "Gaming": "Game",
    "RAM Panic!": "RAM!",
    "Zoomies!": "Zoom!",
    "Take Break!": "Break",
    "Oops...": "Oops",
    "Look Away": "20-20",
}

_MOOD_ICON = {
    "Chill": "cat",
    "Sleeping": "moon",
    "In Call": "phone",
    "Perky": "sparkle",
    "Vibing": "music-note",
    "Overheating": "flame",
    "Focused": "laptop",
    "Affectionate": "heart",
    "Low Battery": "battery-low",
    "Late Night": "moon",
    "Snack Time": "cookie",
    "Misses You": "eye",
    "Charging": "lightning",
    "Charged": "battery-full",
    "Hydrate": "drop",
    "Watching": "sparkle",
    "Gaming": "flame",
    "RAM Panic!": "flame",
    "Zoomies!": "sparkle",
    "Take Break!": "timer",
    "Oops...": "cat",
    "Look Away": "eye",
}

runtime = {
    "tile_size": "wide",
    "tile_w": 104,
    "tile_h": 36,
    "page_w": 536,
    "page_tab": 0,  # 0=Stats, 1=Settings
    "reset_armed": False,
    "state": "idle",
    "prev_state": "idle",
    "focus_active": False,
    "focus_ends_at": 0.0,
    "focus_total_sec": 25 * 60.0,
    "active_xp_bucket": 0.0,
    "continuous_active_sec": 0.0,
    "eye_rest_active_sec": 0.0,
    "bossy_active_sec": 0.0,
    "last_habit_ts": time.monotonic(),
    "last_save_ts": time.monotonic(),
    "last_play_ts": 0.0,
    "last_cat_click_ts": 0.0,
    "in_notch": False,
    "name_tag_until": 0.0,
    "last_hover_poll": 0.0,
    "name_draft": None,
    "copied_until": 0.0,
    "last_badge": None,
    "prev_plugged": None,
    "prev_bat_pct": None,
    "feed_window_start": 0.0,
    "feed_count": 0,
    "next_mug_at": time.monotonic() + 90.0,
    "next_zoom_at": time.monotonic() + 45.0,
    "preview_costume": None,
    "unlock_banner": "",
    "unlock_banner_until": 0.0,
    "locked_hint": "",
    "locked_hint_until": 0.0,
    "event_cache_date": "",
    "active_event": None,
    "next_event": None,
    "sensors": {
        "cpu_percent": 0.0,
        "ram_percent": 0.0,
        "battery_percent": None,
        "plugged_in": True,
        "idle_seconds": 0.0,
        "cursor_side": 0,
        "in_notch": False,
        "media_playing": False,
        "media_title": "",
        "media_artist": "",
        "media_backend": "none",
        "window_title": "",
        "is_coding": False,
        "is_watching": False,
        "is_gaming": False,
        "is_meeting": False,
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
        runtime["last_play_ts"] = now


def _sync_events_cache():
    today = _today_iso()
    if runtime.get("event_cache_date") != today:
        runtime["event_cache_date"] = today
        runtime["active_event"] = get_active_event()
        runtime["next_event"] = get_next_event()


def _resolved_costume():
    if runtime.get("preview_costume"):
        return runtime["preview_costume"]
    if not pet_data["toggles"].get("costumes", True):
        return None
    _sync_events_cache()
    ev = runtime.get("active_event")
    return ev["id"] if ev else None


def _sync_pill_badge():
    """Mirrors Focus countdown onto Fenn's collapsed pill cleanly (no flicker)."""
    if runtime["focus_active"]:
        rem = max(0.0, runtime["focus_ends_at"] - time.time())
        tot = max(60.0, float(runtime.get("focus_total_sec", 25 * 60.0)))
        frac = round(max(0.0, min(1.0, 1.0 - rem / tot)), 2)
        rem_m = max(1, int((rem + 59.0) // 60.0))
        lbl = f"{rem_m}m"
        cur = (frac, lbl)
        if cur != runtime["last_badge"]:
            runtime["last_badge"] = cur
            app.badge_ring(frac, lbl)
    elif runtime["last_badge"] is not None:
        runtime["last_badge"] = None
        app.clear_badge()


def _refresh_state():
    bat = runtime["sensors"].get("battery_percent")
    plugged = bool(runtime["sensors"].get("plugged_in", True))
    if bat is not None and pet_data["toggles"].get("charging", True):
        if runtime["prev_plugged"] is False and plugged:
            fsm.trigger("charging", duration=4.4)
        elif runtime["prev_bat_pct"] is not None and plugged and runtime["prev_bat_pct"] < 99 and bat >= 99:
            fsm.trigger("battery_full", duration=4.0)
        runtime["prev_plugged"] = plugged
        runtime["prev_bat_pct"] = bat

    new_state = fsm.evaluate(
        runtime["sensors"],
        pet_data["toggles"],
        focus_active=runtime["focus_active"],
        ignored_days=_ignored_days(),
    )
    if new_state != runtime["state"]:
        if new_state in ("dance", "wake", "focus") and runtime["state"] not in ("dance", "wake", "focus"):
            _record_play_session()
        runtime["prev_state"] = runtime["state"]
    runtime["state"] = new_state
    if new_state == "meeting" and animator.purring:
        animator.purring = False
        animator.purr_until = 0.0
    sync_derived_fields(pet_data, state=new_state)
    animator.set_state(
        new_state,
        cursor_side=runtime["sensors"].get("cursor_side", 0),
        costume=_resolved_costume(),
    )
    _sync_pill_badge()


def _update_growth(dt_sec):
    # Cap delta to prevent sleep/hibernate jumps from inflating active minutes
    dt_capped = max(0.0, min(dt_sec, 10.0))

    if runtime["focus_active"] and time.time() >= runtime["focus_ends_at"]:
        runtime["focus_active"] = False
        pet_data["xp"] = int(pet_data.get("xp", 0)) + 25
        runtime["continuous_active_sec"] = 0.0
        if pet_data["toggles"].get("hydrate", True):
            fsm.trigger("hydrate", duration=5.5)
        else:
            fsm.trigger("wake", duration=4.0)

    idle_sec = float(runtime["sensors"].get("idle_seconds", 0.0))
    if idle_sec < 120.0 and dt_capped > 0.0:
        mins = dt_capped / 60.0
        pet_data["total_focus_minutes"] = float(pet_data.get("total_focus_minutes", 0.0)) + mins
        pet_data["today_active_minutes"] = float(pet_data.get("today_active_minutes", 0.0)) + mins
        hour = dt.datetime.now().hour
        if hour >= 23 or hour < 4:
            pet_data["night_minutes"] = float(pet_data.get("night_minutes", 0.0)) + mins
        if runtime["state"] == "gaming":
            pet_data["gaming_minutes"] = float(pet_data.get("gaming_minutes", 0.0)) + mins
        elif runtime["state"] == "watching":
            pet_data["watching_minutes"] = float(pet_data.get("watching_minutes", 0.0)) + mins

        if not runtime["sensors"].get("is_meeting"):
            if pet_data["toggles"].get("hydrate", True):
                runtime["continuous_active_sec"] += dt_capped
                if runtime["continuous_active_sec"] >= HYDRATE_INTERVAL_SEC:
                    runtime["continuous_active_sec"] = 0.0
                    pet_data["xp"] = int(pet_data.get("xp", 0)) + 5
                    fsm.trigger("hydrate", duration=6.0)
            if pet_data["toggles"].get("eye_rest", True):
                runtime["eye_rest_active_sec"] += dt_capped
                if runtime["eye_rest_active_sec"] >= EYE_REST_INTERVAL_SEC:
                    runtime["eye_rest_active_sec"] = 0.0
                    pet_data["xp"] = int(pet_data.get("xp", 0)) + 3
                    fsm.trigger("eye_rest", duration=20.0)
            if pet_data["toggles"].get("chaos", True):
                runtime["bossy_active_sec"] += dt_capped
                if runtime["bossy_active_sec"] >= 7200.0:
                    runtime["bossy_active_sec"] = 0.0
                    fsm.trigger("bossy", duration=20.0)

        now_m = time.monotonic()
        if pet_data["toggles"].get("chaos", True):
            if runtime["state"] == "idle" and now_m >= runtime["next_mug_at"]:
                runtime["next_mug_at"] = now_m + 120.0
                animator.trigger_eat(kind="plain", duration=3.2)
                fsm.trigger("mug_knock", duration=3.2)
            elif 2 <= hour < 4 and runtime["state"] in ("idle", "night") and now_m >= runtime["next_zoom_at"]:
                runtime["next_zoom_at"] = now_m + 120.0
                fsm.trigger("zoomies", duration=3.0)

        rate = 2.0 if runtime["focus_active"] else 0.5
        runtime["active_xp_bucket"] += mins * rate
        if runtime["active_xp_bucket"] >= 1.0:
            gained = int(runtime["active_xp_bucket"])
            runtime["active_xp_bucket"] -= gained
            pet_data["xp"] = int(pet_data.get("xp", 0)) + gained
    elif idle_sec >= 120.0:
        runtime["continuous_active_sec"] = 0.0
        runtime["eye_rest_active_sec"] = 0.0
        runtime["bossy_active_sec"] = 0.0

    roll_day_and_streaks(pet_data)
    sync_derived_fields(pet_data, state=runtime["state"])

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
        return w, max(32, h - 36), False
    return max(48, w - 34), h, False


def build_tile_view(pose):
    sz = runtime["tile_size"]
    w = int(runtime["tile_w"] or (44 if sz == "small" else 104))
    h = int(runtime["tile_h"] or (104 if sz == "large" else 36))
    can_w, can_h, compact = _tile_canvas_size()
    stage = pet_data["stage"]
    mood = pet_data["current_mood"]
    cur_sp = pet_data.get("species", "cat")
    sp_label = SPECIES_CATALOG.get(cur_sp, SPECIES_CATALOG["cat"])["label"]
    stage_lbl = stage_label(stage, cur_sp)
    tag_alpha = _name_tag_alpha()
    tip = f"{sp_label} · {stage_lbl} · {mood} — Click to pet, click tag/stats icon for stats"

    fg = "white" if app.dark else "black"
    cat_can = render_pet_canvas(
        can_w, can_h, stage, pose, compact=compact,
        muted=pet_data["muted"],
        name_tag=sp_label if tag_alpha > 0.02 else None,
        name_tag_alpha=tag_alpha,
        canvas_id="tile_pet", tooltip=tip,
        species=cur_sp, dark=app.dark,
    )

    if sz == "small":
        return cat_can

    if sz == "large":
        xp = int(pet_data.get("xp", 0))
        floor_xp, next_xp = xp_for_next_stage(xp)
        xp_frac = 1.0 if next_xp == floor_xp else max(0.0, min(1.0, (xp - floor_xp) / (next_xp - floor_xp)))
        return fenn.column([
            cat_can,
            fenn.progress(xp_frac, color=fg),
            fenn.row([
                fenn.text(sp_label, size="small", color=fg, bold=True),
                fenn.text(f"· {stage_lbl}", size="small", color="faint"),
                fenn.spacer(),
                fenn.button("open_stats", icon="chart-bar", tooltip="View Stats & Settings"),
            ], gap=3, align="center"),
        ], gap=2)

    # Default wide tile (104 x 36 points), strictly monochrome black & white
    short_m = _SHORT_MOOD.get(mood, mood[:5])
    return fenn.row([
        cat_can,
        fenn.column([
            fenn.text(short_m, size="small", color="dim"),
            fenn.button("open_stats", icon="chart-bar", tooltip="Stats & Settings"),
        ], gap=1, align="center", justify="center"),
    ], gap=4, align="center")


def build_page_view(pose):
    xp = int(pet_data.get("xp", 0))
    stage = pet_data["stage"]
    floor_xp, next_xp = xp_for_next_stage(xp)
    xp_frac = 1.0 if next_xp == floor_xp else max(0.0, min(1.0, (xp - floor_xp) / (next_xp - floor_xp)))
    name = pet_data.get("name") or "Cat"
    mood = pet_data["current_mood"]
    m_icon = _MOOD_ICON.get(mood, "cat")
    age_days = int(pet_data.get("age_days", 0))
    focus_mins = float(pet_data.get("total_focus_minutes", 0.0))
    focus_hours = focus_mins / 60.0
    today_m = float(pet_data.get("today_active_minutes", 0.0))
    today_frac = min(1.0, today_m / MIN_DAILY_ACTIVE_FOR_STREAK)
    cur_streak = int(pet_data.get("current_streak", 0))
    best_streak = int(pet_data.get("longest_streak", 0))
    birth_date = pet_data.get("birth_date", _today_iso())

    focus_mins_cfg = int(pet_data.get("focus_minutes", 25))
    if focus_mins_cfg not in FOCUS_OPTIONS:
        focus_mins_cfg = 25

    cur_sp = pet_data.get("species", "cat")
    sp_meta = SPECIES_CATALOG.get(cur_sp, SPECIES_CATALOG["cat"])
    sp_label = sp_meta["label"]
    stage_lbl = stage_label(stage, cur_sp)
    name = pet_data.get("name") or sp_label
    fg = "white" if app.dark else "black"
    can_w = max(240, int(runtime["page_w"]) - 52)
    cat_can = render_pet_canvas(
        can_w, PAGE_CANVAS_H, stage, pose, compact=False,
        muted=pet_data["muted"], canvas_id="page_pet",
        tooltip=f"Click {name} to pet (double-click for {sp_meta['ability_label'].lower()}), flick yarn ball, or drop a file!",
        species=cur_sp, dark=app.dark,
    )

    if runtime["focus_active"]:
        rem_m = max(1, int((runtime["focus_ends_at"] - time.time()) // 60) + 1)
        focus_label = f"{rem_m}m"
    else:
        focus_label = f"{focus_mins_cfg}m"

    # Live PC Pulse + Now-Playing line
    sdata = runtime["sensors"]
    cpu_pct = int(round(float(sdata.get("cpu_percent", 0.0))))
    bat = sdata.get("battery_percent")
    plugged = bool(sdata.get("plugged_in", True))
    pwr_str = f"Bat {bat}%" + (" ⚡" if plugged else "") if bat is not None else "AC"
    ctx_tag = (
        "In Call" if runtime["state"] == "meeting"
        else ("Gaming" if runtime["state"] == "gaming"
              else ("Watching" if runtime["state"] == "watching"
                    else ("Coding" if sdata.get("is_coding") else "")))
    )
    pulse_str = f"{cpu_pct}% · {pwr_str}" + (f" · {ctx_tag}" if ctx_tag else "")

    hero_children = [
        fenn.row([
            fenn.text(name, size="title", color=fg, bold=True),
            fenn.text(f"· {stage_lbl} · {sp_label}", size="small", color="dim"),
            fenn.spacer(),
            fenn.text(pulse_str, size="small", color="faint", mono=True),
            fenn.icon(m_icon, size=13, color=fg),
            fenn.text(mood, size="small", color=fg),
        ], gap=4, align="center"),
    ]
    if time.monotonic() < runtime.get("unlock_banner_until", 0.0) and runtime.get("unlock_banner"):
        hero_children.append(fenn.row([
            fenn.icon("sparkle", size=12, color=fg),
            fenn.text(runtime["unlock_banner"], size="small", color=fg, bold=True),
            fenn.spacer(),
        ], gap=4, align="center"))
    if runtime.get("preview_costume"):
        meta = EVENT_META.get(runtime["preview_costume"], {})
        ev_str = f"Preview: {meta.get('name', '')} ({meta.get('costume', '')})"
    elif pet_data["toggles"].get("costumes", True):
        _sync_events_cache()
        ev = runtime.get("active_event")
        nxt = runtime.get("next_event")
        if ev:
            d = ev["days_until"]
            when = "Today!" if d == 0 else (f"in {d}d" if d > 0 else f"{-d}d ago")
            ev_str = f"{ev['name']} ({when}) · {ev['costume']}"
        elif nxt:
            ev_str = f"Next: {nxt['name']} in {nxt['days_until']}d"
        else:
            ev_str = ""
    else:
        ev_str = ""

    if sdata.get("media_playing") and sdata.get("media_title"):
        m_title = str(sdata.get("media_title", ""))
        m_artist = str(sdata.get("media_artist", ""))
        track = f"{m_title} — {m_artist}" if m_artist else m_title
        hero_children.append(fenn.row([
            fenn.icon("music-note", size=11, color="dim"),
            fenn.text(track[:42], size="small", color="dim"),
            fenn.spacer(),
            fenn.text(ev_str, size="small", color="faint") if ev_str else fenn.spacer(size=0),
        ], gap=4, align="center"))
    elif ev_str:
        hero_children.append(fenn.row([
            fenn.icon("sparkle", size=11, color="dim"),
            fenn.text(ev_str, size="small", color="dim"),
            fenn.spacer(),
        ], gap=4, align="center"))

    yarn_moving = bool(pose.get("play", {}).get("actively_playing"))
    hero_children.extend([
        cat_can,
        fenn.row([
            fenn.button("act_pet", label="Pet", icon="heart"),
            fenn.button("act_purr", label=sp_meta["ability_label"], icon=sp_meta["ability_icon"], primary=animator.purring, tooltip=f"{sp_meta['ability_label']} (auto-stops after 2s)"),
            fenn.button("act_yarn", label="Yarn", icon="basketball", primary=yarn_moving),
            fenn.button("act_focus", label=focus_label, icon="timer", primary=runtime["focus_active"], tooltip=f"Toggle {focus_mins_cfg}m Focus timer (mirrors ring in collapsed pill)"),
            fenn.button(
                "act_mute",
                label="Muted" if pet_data["muted"] else "Bubbles",
                icon="speaker-slash" if pet_data["muted"] else "speaker-high",
            ),
            fenn.spacer(),
            fenn.chips("page_tab", ["Stats", "Settings"], selected=runtime["page_tab"]),
        ], gap=4, align="center"),
    ])
    hero_card = fenn.card(hero_children, padding=8, gap=4)

    body = [hero_card]

    if runtime["page_tab"] == 0:
        metrics_row = fenn.grid(3, [
            fenn.card([
                fenn.row([fenn.icon("flame", size=13, color=fg), fenn.text("Streak", size="small", color="dim")], gap=4, align="center"),
                fenn.text(f"{cur_streak} d", size="title", color=fg, bold=True, mono=True),
                fenn.text(f"Best {best_streak} d", size="small", color="faint"),
            ], padding=8, gap=2),
            fenn.card([
                fenn.row([fenn.icon("clock", size=13, color=fg), fenn.text("Focus Time", size="small", color="dim")], gap=4, align="center"),
                fenn.text(f"{focus_hours:.1f} h", size="title", color=fg, bold=True, mono=True),
                fenn.text(f"{int(focus_mins)} min", size="small", color="faint"),
            ], padding=8, gap=2),
            fenn.card([
                fenn.row([fenn.icon("calendar", size=13, color=fg), fenn.text("Age", size="small", color="dim")], gap=4, align="center"),
                fenn.text(f"{age_days} d", size="title", color=fg, bold=True, mono=True),
                fenn.text(f"Born {birth_date}", size="small", color="faint"),
            ], padding=8, gap=2),
        ], gap=6)

        xp_text = f"{xp} XP (Max)" if next_xp == floor_xp else f"{xp} / {next_xp} XP"
        goal_text = "Qualified" if today_m >= MIN_DAILY_ACTIVE_FOR_STREAK else f"{today_m:.1f} / 10 m"

        if runtime["reset_armed"]:
            care_footer = fenn.row([
                fenn.text("Reset all stats and age?", size="small", color=fg),
                fenn.spacer(),
                fenn.button("act_reset_cancel", label="Cancel"),
                fenn.button("act_reset_confirm", label="Confirm Reset", icon="trash"),
            ], gap=5, align="center")
        else:
            copied_now = time.monotonic() < runtime.get("copied_until", 0.0)
            care_footer = fenn.row([
                fenn.icon("heart", size=12, color="dim"),
                fenn.text(f"{int(pet_data.get('total_pets', 0))}", size="small", color=fg, mono=True),
                fenn.text("pets", size="small", color="faint"),
                fenn.icon("cookie", size=12, color="dim"),
                fenn.text(f"{int(pet_data.get('treats_fed', 0))}", size="small", color=fg, mono=True),
                fenn.text("treats", size="small", color="faint"),
                fenn.icon("sparkle", size=12, color="dim"),
                fenn.text(f"{int(pet_data.get('play_sessions', 0))}", size="small", color=fg, mono=True),
                fenn.text("play", size="small", color="faint"),
                fenn.spacer(),
                fenn.button("act_copy", label="Copied!" if copied_now else "Share", icon="copy"),
                fenn.button("act_reset_arm", label="Reset", icon="arrow-counter-clockwise"),
            ], gap=4, align="center")

        t_meta = get_trait_meta(pet_data.get("trait", "curious"))
        progress_card = fenn.card([
            fenn.row([
                fenn.text(f"Growth · {stage_lbl}", size="small", color=fg, bold=True),
                fenn.spacer(),
                fenn.text(xp_text, size="small", color="dim", mono=True),
            ], align="center"),
            fenn.progress(xp_frac, color=fg),
            fenn.row([
                fenn.text("Daily 10m Streak Goal", size="small", color="dim"),
                fenn.spacer(),
                fenn.text(goal_text, size="small", color=fg if today_m >= MIN_DAILY_ACTIVE_FOR_STREAK else "dim", mono=True),
            ], align="center"),
            fenn.progress(today_frac, color=fg),
            fenn.row([
                fenn.icon(t_meta["icon"], size=12, color=fg),
                fenn.text(f"Trait · {t_meta['label']}", size="small", color=fg, bold=True),
                fenn.spacer(),
                fenn.text(t_meta["desc"], size="small", color="dim"),
            ], gap=4, align="center"),
            fenn.divider(),
            care_footer,
        ], padding=9, gap=5)

        body.extend([metrics_row, progress_card])

    else:
        toggles = pet_data["toggles"]
        toggle_items = [
            ("sleep", "Sleep (idle 5m)"),
            ("meeting", "Quiet Call / Mic mode"),
            ("hydrate", "Hydrate / Break nudge"),
            ("eye_rest", "20-20-20 eye rest"),
            ("charging", "Plug-in / Full battery"),
            ("costumes", "Monthly costumes (±5d)"),
            ("screen_aware", "Screen-aware props"),
            ("chaos", "Chaos / Mischief mode"),
            ("idle_life", "Idle wander & groom"),
            ("dance", "Dance (music)"),
            ("hot", "Hot (CPU >= 85%)"),
            ("focus", "Focus (timer)"),
            ("window_focus", "Focus (IDE window)"),
            ("tired", "Tired (battery < 20%)"),
            ("night", "Night (1am-5am)"),
            ("eat", "Eat (dropped file)"),
        ]
        on_cnt = sum(1 for k, _ in toggle_items if toggles.get(k, True))
        input_name = name if runtime["name_draft"] is None else runtime["name_draft"]
        focus_idx = FOCUS_OPTIONS.index(focus_mins_cfg) if focus_mins_cfg in FOCUS_OPTIONS else 1
        prev_cid = runtime.get("preview_costume")
        prev_lbl = EVENT_META[prev_cid]["name"] if prev_cid in EVENT_META else "Auto (±5d)"
        unlocked_set = set(pet_data.get("unlocked_species") or ["cat"])
        sp_buttons = []
        for sid in SPECIES_ORDER:
            meta = SPECIES_CATALOG[sid]
            is_un = sid in unlocked_set
            sp_buttons.append(fenn.button(
                f"species:{sid}",
                label=meta["label"],
                icon=None if is_un else "lock",
                primary=(cur_sp == sid),
                tooltip=meta["unlock_text"] if is_un else species_progress_text(sid, pet_data),
            ))
        id_children = [
            fenn.row([
                fenn.text("Pet Name", color=fg, bold=True),
                fenn.text_input("pet_name", value=input_name, hint="Pet name...", width=155, live=True),
                fenn.spacer(),
                fenn.text("Focus", size="small", color="dim"),
                fenn.chips("focus_dur", ["15m", "25m", "50m"], selected=focus_idx),
            ], gap=6, align="center"),
            fenn.row([fenn.text("Species", size="small", color="dim")]),
            fenn.grid(3, sp_buttons, gap=4),
        ]
        if time.monotonic() < runtime.get("locked_hint_until", 0.0) and runtime.get("locked_hint"):
            id_children.append(fenn.text(runtime["locked_hint"], size="small", color="dim"))
        id_children.append(
            fenn.row([
                fenn.text("Costume", size="small", color="dim"),
                fenn.button("costume_prev", icon="caret-left", tooltip="Previous monthly costume"),
                fenn.text(prev_lbl, size="small", color=fg, bold=bool(prev_cid)),
                fenn.button("costume_next", icon="caret-right", tooltip="Next monthly costume"),
                fenn.spacer(),
                fenn.button("costume_auto", label="Auto", primary=(prev_cid is None), tooltip="Use calendar ±5 days"),
            ], gap=5, align="center")
        )
        identity_card = fenn.card(id_children, padding=8, gap=5)
        reactions_card = fenn.card([
            fenn.row([
                fenn.text("Reactions & Sensors", size="small", color=fg, bold=True),
                fenn.spacer(),
                fenn.text(f"{on_cnt}/{len(toggle_items)} active", size="small", color="dim"),
            ], align="center"),
            fenn.divider(),
            fenn.grid(2, [
                fenn.toggle(f"tog:{k}", toggles.get(k, True), label=lbl)
                for k, lbl in toggle_items
            ], gap=4),
        ], padding=8, gap=5)
        body.extend([identity_card, reactions_card])

    actions = [
        {"id": "tab_stats", "icon": "chart-bar", "tooltip": "Stats"},
        {"id": "tab_settings", "icon": "sliders", "tooltip": "Settings"},
    ]
    return fenn.column(body, gap=8, scroll=True, id="notchpet_page"), actions


def draw(force_page=False):
    pose = animator.step(
        species=pet_data.get("species", "cat"),
        trait=pet_data.get("trait", "curious"),
        idle_life_on=pet_data["toggles"].get("idle_life", True),
    )
    sdata = runtime["sensors"]
    screen_on = pet_data["toggles"].get("screen_aware", True)
    pose["coding_glasses"] = bool(screen_on and sdata.get("is_coding"))
    pose["gaming_hot"] = bool(float(sdata.get("cpu_percent", 0.0)) >= 70.0)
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
            is_meet = read_meeting_active(fg_exe=win["exe"], fg_title=win["title"])
            app._inbox.put({
                "type": "sensors",
                "cpu_percent": cb["cpu_percent"],
                "ram_percent": cb.get("ram_percent", 0.0),
                "battery_percent": cb["battery_percent"],
                "plugged_in": cb["plugged_in"],
                "idle_seconds": idle_sec,
                "cursor_side": cursor_side,
                "in_notch": in_notch,
                "media_playing": med["playing"],
                "media_title": med["title"],
                "media_artist": med.get("artist", ""),
                "media_backend": med["backend"],
                "window_title": win["title"],
                "is_coding": win["is_coding"],
                "is_watching": win["is_watching"],
                "is_gaming": win["is_gaming"],
                "is_meeting": is_meet,
            })
        except Exception as exc:
            app.log(f"Sensor poll error: {exc}", "warn")

        elapsed = time.monotonic() - t0
        # Poll slightly faster (1.5s) only while cursor is in notch so name tag triggers promptly
        step_s = 1.5 if runtime.get("in_notch") else 3.0
        time.sleep(max(0.4, step_s - elapsed))
    media.close()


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

def _pet_reaction(allow_double_purr=False):
    if runtime["state"] == "meeting":
        return
    animator.idle_life.cancel()
    now_m = time.monotonic()
    if allow_double_purr and (now_m - runtime.get("last_cat_click_ts", 0.0)) <= 0.65:
        runtime["last_cat_click_ts"] = 0.0
        animator.toggle_purr()
        pet_data["last_care_ts"] = time.time()
        _refresh_state()
        save_pet_state(pet_data)
        draw(force_page=app.page_open)
        return
    if runtime["state"] == "bossy":
        runtime["continuous_active_sec"] = 0.0
        runtime["bossy_active_sec"] = 0.0
        fsm.transient_state = None
    runtime["last_cat_click_ts"] = now_m
    pet_data["last_care_ts"] = time.time()
    pet_data["total_pets"] = int(pet_data.get("total_pets", 0)) + 1
    fsm.trigger("love", duration=3.0)
    _refresh_state()
    save_pet_state(pet_data)
    draw(force_page=app.page_open)


def _flick_yarn(nx=None, ny=None):
    if runtime["state"] == "meeting":
        return
    animator.idle_life.cancel()
    if animator.play.flick(nx, ny):
        pet_data["last_care_ts"] = time.time()
        if animator.play.should_count_session():
            pet_data["play_sessions"] = int(pet_data.get("play_sessions", 0)) + 1
            pet_data["xp"] = int(pet_data.get("xp", 0)) + 2
    _refresh_state()
    save_pet_state(pet_data)
    draw(force_page=app.page_open)


def _open_stats_page():
    runtime["page_tab"] = 0
    runtime["reset_armed"] = False
    app.open_page()
    draw(force_page=True)


@app.on_message("event")
def on_event(msg):
    eid = msg.get("id", "")
    kind = msg.get("kind", "")
    val = msg.get("value")

    if eid == "tile_pet" and kind == "click":
        can_w, can_h, compact = _tile_canvas_size()
        if isinstance(val, dict) and can_w > 0 and can_h > 0:
            cx = float(val.get("x", -1))
            cy = float(val.get("y", -1))
            if _name_tag_alpha() > 0.05:
                s = min(can_w, can_h) / 34.0 if compact else min(can_w / 50.0, can_h / 42.0)
                sp_lbl = SPECIES_CATALOG.get(pet_data.get("species", "cat"), SPECIES_CATALOG["cat"])["label"]
                tx, ty, tw, th, _ = name_tag_bounds(can_w, sp_lbl, s=s)
                if tx <= cx <= tx + tw + 4 and ty <= cy <= ty + th + 4:
                    _open_stats_page()
                    return
            nx, ny = cx / can_w, cy / can_h
            if not compact and animator.play.hit_test(nx, ny):
                _flick_yarn(nx, ny)
                return
        _pet_reaction(allow_double_purr=True)
        return

    if eid == "page_pet" and kind == "click":
        can_w = max(240, int(runtime["page_w"]) - 52)
        if isinstance(val, dict) and can_w > 0:
            nx = float(val.get("x", 0.0)) / can_w
            ny = float(val.get("y", 0.0)) / float(PAGE_CANVAS_H)
            if animator.play.hit_test(nx, ny):
                _flick_yarn(nx, ny)
                return
        _pet_reaction(allow_double_purr=True)
        return

    if eid == "act_pet" and kind == "click":
        _pet_reaction()
        return
    if eid == "act_purr" and kind == "click":
        if runtime["state"] == "meeting":
            return
        animator.toggle_purr()
        pet_data["last_care_ts"] = time.time()
        _refresh_state()
        save_pet_state(pet_data)
        draw(force_page=app.page_open)
        return
    if eid == "act_yarn" and kind == "click":
        _flick_yarn()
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
    elif eid == "act_focus" and kind == "click":
        runtime["focus_active"] = not runtime["focus_active"]
        if runtime["focus_active"]:
            mins_cfg = int(pet_data.get("focus_minutes", 25))
            if mins_cfg not in FOCUS_OPTIONS:
                mins_cfg = 25
            dur_s = mins_cfg * 60.0
            runtime["focus_total_sec"] = dur_s
            runtime["focus_ends_at"] = time.time() + dur_s
            _record_play_session()
        _refresh_state()
        save_pet_state(pet_data)
    elif eid == "focus_dur" and kind == "change" and isinstance(val, dict):
        idx = int(val.get("index", 1))
        if 0 <= idx < len(FOCUS_OPTIONS):
            pet_data["focus_minutes"] = FOCUS_OPTIONS[idx]
            save_pet_state(pet_data)
    elif eid == "costume_prev" and kind == "click":
        cur = runtime.get("preview_costume")
        idx = (EVENT_IDS.index(cur) - 1) % len(EVENT_IDS) if cur in EVENT_IDS else len(EVENT_IDS) - 1
        runtime["preview_costume"] = EVENT_IDS[idx]
        _refresh_state()
    elif eid == "costume_next" and kind == "click":
        cur = runtime.get("preview_costume")
        idx = (EVENT_IDS.index(cur) + 1) % len(EVENT_IDS) if cur in EVENT_IDS else 0
        runtime["preview_costume"] = EVENT_IDS[idx]
        _refresh_state()
    elif eid == "costume_auto" and kind == "click":
        runtime["preview_costume"] = None
        _refresh_state()
    elif eid == "act_copy" and kind == "click":
        cur_sp = pet_data.get("species", "cat")
        sp_lbl = SPECIES_CATALOG.get(cur_sp, SPECIES_CATALOG["cat"])["label"]
        nm = pet_data.get("name") or sp_lbl
        stg = stage_label(pet_data.get("stage", "kitten"), cur_sp)
        tr_lbl = get_trait_meta(pet_data.get("trait", "curious"))["label"]
        fh = float(pet_data.get("total_focus_minutes", 0.0)) / 60.0
        cs = int(pet_data.get("current_streak", 0))
        xp_v = int(pet_data.get("xp", 0))
        fenn.emit({"type": "copy", "text": f"{nm} ({stg} · {tr_lbl}) · {fh:.1f}h active focus · {cs}d streak · {xp_v} XP"})
        runtime["copied_until"] = time.monotonic() + 2.0
    elif eid == "act_mute" and kind == "click":
        pet_data["muted"] = not pet_data.get("muted", False)
        save_pet_state(pet_data)
    elif eid == "act_reset_arm" and kind == "click":
        runtime["reset_armed"] = True
    elif eid == "act_reset_cancel" and kind == "click":
        runtime["reset_armed"] = False
    elif eid == "act_reset_confirm" and kind == "click":
        cur_sp = pet_data.get("species", "cat")
        sp_lbl = SPECIES_CATALOG.get(cur_sp, SPECIES_CATALOG["cat"])["label"]
        keep_custom = bool(pet_data.get("custom_name", False))
        keep_name = (pet_data.get("name") or sp_lbl) if keep_custom else sp_lbl
        fresh = _fresh_animal_stats(species=cur_sp, name=keep_name, custom_name=keep_custom)
        for k in _PER_ANIMAL_KEYS:
            pet_data[k] = fresh[k]
        pet_data.setdefault("pet_profiles", {})[cur_sp] = dict(fresh)
        runtime["focus_active"] = False
        runtime["reset_armed"] = False
        runtime["active_xp_bucket"] = 0.0
        runtime["continuous_active_sec"] = 0.0
        runtime["eye_rest_active_sec"] = 0.0
        runtime["bossy_active_sec"] = 0.0
        animator.purring = False
        animator.purr_until = 0.0
        animator.chonk_until = 0.0
        runtime["last_habit_ts"] = time.monotonic()
        _refresh_state()
        save_pet_state(pet_data)
    elif eid == "pet_name" and kind in ("submit", "change"):
        raw_val = "" if val is None else str(val)
        runtime["name_draft"] = raw_val[:18]
        cleaned = raw_val.strip()[:18]
        if cleaned:
            pet_data["name"] = cleaned
            pet_data["custom_name"] = True
            if kind == "submit":
                runtime["name_draft"] = None
                save_pet_state(pet_data)
        elif kind == "submit":
            pet_data["custom_name"] = False
            sp_lbl = SPECIES_CATALOG.get(pet_data.get("species", "cat"), SPECIES_CATALOG["cat"])["label"]
            pet_data["name"] = sp_lbl
            runtime["name_draft"] = None
            save_pet_state(pet_data)
    elif eid.startswith("species:") and kind == "click":
        sid = eid.split(":", 1)[1]
        if sid in SPECIES_CATALOG:
            unlocked_set = set(pet_data.get("unlocked_species") or ["cat"])
            if sid in unlocked_set:
                if sid != pet_data.get("species", "cat"):
                    _switch_active_profile(pet_data, sid)
                    runtime["name_draft"] = None
                    runtime["reset_armed"] = False
                    runtime["active_xp_bucket"] = 0.0
                    runtime["continuous_active_sec"] = 0.0
                    _refresh_state()
                    save_pet_state(pet_data)
                runtime["locked_hint"] = ""
                runtime["locked_hint_until"] = 0.0
            else:
                runtime["locked_hint"] = species_progress_text(sid, pet_data)
                runtime["locked_hint_until"] = time.monotonic() + 5.0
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


@app.on_message("theme")
def on_theme(msg):
    if "dark" in msg:
        app.dark = bool(msg["dark"])
    draw(force_page=app.page_open)


@app.on_message("files")
def on_files(msg):
    # Do not read, move, or delete dropped files; check extension only.
    paths = msg.get("paths") or []
    if paths and pet_data["toggles"].get("eat", True) and runtime["state"] != "meeting":
        now_m = time.monotonic()
        if runtime["feed_window_start"] == 0.0 or (now_m - runtime["feed_window_start"]) >= 180.0:
            runtime["feed_window_start"] = now_m
            runtime["feed_count"] = 0
        if runtime["feed_count"] >= 5:
            animator.trigger_chonk(duration=10.0)
            fsm.trigger("love", duration=2.5)
            _refresh_state()
            draw(force_page=app.page_open)
            return
        runtime["feed_count"] += 1
        exts = [os.path.splitext(str(p or ""))[1].lower() for p in paths]
        is_fish = any(e in _IMAGE_EXTS for e in exts)
        is_arch = any(e in _ARCHIVE_EXTS for e in exts)
        is_doc = any(e in _DOC_EXTS for e in exts)
        kind = "fish" if is_fish else ("archive" if is_arch else ("doc" if is_doc else "plain"))
        dur = 4.0 if is_fish else 3.5
        pet_data["last_care_ts"] = time.time()
        pet_data["treats_fed"] = int(pet_data.get("treats_fed", 0)) + 1
        pet_data["xp"] = int(pet_data.get("xp", 0)) + (5 if is_fish else 2)
        animator.trigger_eat(kind=kind, duration=dur)
        fsm.trigger("eat", duration=dur)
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
def on_hello(msg):
    tile = msg.get("tile") if isinstance(msg, dict) else None
    if isinstance(tile, dict):
        runtime["tile_size"] = tile.get("size") or runtime["tile_size"]
        runtime["tile_w"] = tile.get("width") or runtime["tile_w"]
        runtime["tile_h"] = tile.get("height") or runtime["tile_h"]
        last_sent["tile"] = None
    draw(force_page=True)


@app.on_message("page_close")
def on_page_close(_):
    if runtime["name_draft"] is not None:
        runtime["name_draft"] = None
        save_pet_state(pet_data)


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
    if runtime["focus_active"]:
        _sync_pill_badge()
    draw()


app.every(0.085, anim_tick)
_refresh_state()
draw(force_page=True)
threading.Thread(target=sensor_loop, daemon=True).start()
app.run()
