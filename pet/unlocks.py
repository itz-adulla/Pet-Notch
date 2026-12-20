"""Species unlock progression, migration defaults, & safe species switching."""

from pet.species import SPECIES_ORDER, UNLOCK_RULES, get_species

DEFAULT_NAMES = {sp.species_id: sp.default_pet_name for sp in (get_species(s) for s in SPECIES_ORDER)}


def is_species_earned(species_id, data):
    """Checks real usage stats against UNLOCK_RULES."""
    rule = UNLOCK_RULES.get(species_id)
    if not rule:
        return False
    metric = rule["metric"]
    if metric == "starter":
        return True
    if metric == "streak":
        best = max(int(data.get("current_streak", 0)), int(data.get("longest_streak", 0)))
        return best >= int(rule["target"])
    if metric == "focus_hours":
        hours = float(data.get("total_focus_minutes", 0.0)) / 60.0
        return hours >= float(rule["target"])
    if metric == "treats_fed":
        return int(data.get("treats_fed", 0)) >= int(rule["target"])
    if metric == "ghost_dual":
        best = max(int(data.get("current_streak", 0)), int(data.get("longest_streak", 0)))
        mids = int(data.get("midnight_crossings", 0))
        return best >= int(rule["streak_target"]) or mids >= int(rule["midnight_target"])
    return False


def evaluate_unlocks(data):
    """Updates data['unlocked_species'] from stats; returns newly unlocked species IDs."""
    unlocked = list(data.get("unlocked_species") or ["cat"])
    if "cat" not in unlocked:
        unlocked.insert(0, "cat")

    celebrated = list(data.get("celebrated_unlocks") or ["cat"])
    if "cat" not in celebrated:
        celebrated.append("cat")

    newly_unlocked = []
    for sid in SPECIES_ORDER:
        if sid not in unlocked and is_species_earned(sid, data):
            unlocked.append(sid)
        if sid in unlocked and sid not in celebrated:
            celebrated.append(sid)
            newly_unlocked.append(sid)

    data["unlocked_species"] = [s for s in SPECIES_ORDER if s in unlocked]
    data["celebrated_unlocks"] = celebrated
    return newly_unlocked


def get_effective_unlocked(data):
    """Returns active unlocked species list (all if debug_unlock_all is True)."""
    if data.get("debug_unlock_all"):
        return list(SPECIES_ORDER)
    unlocked = set(data.get("unlocked_species") or ["cat"])
    unlocked.add("cat")
    return [s for s in SPECIES_ORDER if s in unlocked]


def switch_species(data, species_id):
    """Switches active species if unlocked; updates name ONLY if user hasn't customized it."""
    sid = str(species_id or "cat").lower()
    if sid not in SPECIES_ORDER or sid not in get_effective_unlocked(data):
        return False
    data["species"] = sid
    if not data.get("user_named"):
        data["name"] = get_species(sid).default_pet_name
    return True
