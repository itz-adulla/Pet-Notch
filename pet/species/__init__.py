"""Species registry & single-dict unlock threshold configuration."""

from pet.species.bunny import BunnySpecies
from pet.species.cat import CatSpecies
from pet.species.dog import DogSpecies
from pet.species.ghost import GhostSpecies
from pet.species.penguin import PenguinSpecies

SPECIES_ORDER = ("cat", "dog", "bunny", "penguin", "ghost")

# Single config dict for all unlock thresholds — adjust requirements in one place.
UNLOCK_RULES = {
    "cat": {"metric": "starter", "target": 0, "label": "Starter"},
    "dog": {"metric": "streak", "target": 3, "label": "3-day streak"},
    "bunny": {"metric": "focus_hours", "target": 10.0, "label": "10 focus hours"},
    "penguin": {"metric": "treats_fed", "target": 25, "label": "25 treats fed"},
    "ghost": {
        "metric": "ghost_dual",
        "streak_target": 14,
        "midnight_target": 20,
        "label": "14d streak / 20 midnights",
    },
}

SPECIES_REGISTRY = {
    "cat": CatSpecies(),
    "dog": DogSpecies(),
    "bunny": BunnySpecies(),
    "penguin": PenguinSpecies(),
    "ghost": GhostSpecies(),
}


def get_species(species_id):
    """Returns the registered SpeciesRig (defaults safely to Cat)."""
    return SPECIES_REGISTRY.get(str(species_id or "cat").lower(), SPECIES_REGISTRY["cat"])
