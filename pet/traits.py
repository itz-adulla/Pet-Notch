"""Habit-based personality traits and subtle idle animation modifiers."""

TRAIT_CATALOG = {
    "curious": {
        "label": "Curious",
        "icon": "sparkle",
        "desc": "Just getting started",
        "tail_speed_mult": 1.0,
        "tail_amp_mult": 1.0,
        "eye_mult": 1.0,
        "ear_offset": 0.0,
    },
    "night_owl": {
        "label": "Night Owl",
        "icon": "moon",
        "desc": "Active late at night",
        "tail_speed_mult": 0.85,
        "tail_amp_mult": 0.90,
        "eye_mult": 0.88,
        "ear_offset": 0.08,
    },
    "scholar": {
        "label": "Scholar",
        "icon": "laptop",
        "desc": "Dedicated focus & coding",
        "tail_speed_mult": 0.78,
        "tail_amp_mult": 0.82,
        "eye_mult": 1.0,
        "ear_offset": -0.02,
    },
    "gamer": {
        "label": "Gamer",
        "icon": "flame",
        "desc": "Frequent gaming sessions",
        "tail_speed_mult": 1.35,
        "tail_amp_mult": 1.15,
        "eye_mult": 1.0,
        "ear_offset": -0.04,
    },
    "cinephile": {
        "label": "Cinephile",
        "icon": "eye",
        "desc": "Loves watching videos",
        "tail_speed_mult": 0.90,
        "tail_amp_mult": 1.05,
        "eye_mult": 0.95,
        "ear_offset": 0.02,
    },
    "spoiled": {
        "label": "Spoiled",
        "icon": "heart",
        "desc": "Lots of pets & treats",
        "tail_speed_mult": 1.20,
        "tail_amp_mult": 1.25,
        "eye_mult": 1.0,
        "ear_offset": -0.06,
    },
}


def compute_personality_trait(pet_data):
    """Determines the dominant personality trait from real tracked habits."""
    night_m = float(pet_data.get("night_minutes", 0.0) or 0.0)
    focus_m = float(pet_data.get("total_focus_minutes", 0.0) or 0.0)
    gaming_m = float(pet_data.get("gaming_minutes", 0.0) or 0.0)
    watching_m = float(pet_data.get("watching_minutes", 0.0) or 0.0)
    care_score = int(pet_data.get("total_pets", 0) or 0) + int(pet_data.get("treats_fed", 0) or 0) * 2

    # Normalize against practical real-use thresholds (score >= 1.0 qualifies)
    candidates = [
        ("night_owl", night_m / 20.0),
        ("gamer", gaming_m / 15.0),
        ("cinephile", watching_m / 15.0),
        ("spoiled", care_score / 12.0),
        ("scholar", focus_m / 45.0),
    ]
    best_id, best_score = max(candidates, key=lambda item: item[1])
    if best_score < 1.0:
        return "curious"
    return best_id


def get_trait_meta(trait_id):
    return TRAIT_CATALOG.get(trait_id, TRAIT_CATALOG["curious"])
