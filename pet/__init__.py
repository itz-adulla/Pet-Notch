"""Notch Pet smooth vector shapes, state machine, behaviors, and lasting mood."""

from pet.animation import PetAnimator
from pet.behaviors import IDLE_BEHAVIORS, BehaviorController
from pet.interactions import FeedController, HoldPetController, PlayController, is_image_path
from pet.mood import MoodBlender, add_mood, check_reunion_kind, decay_mood_active, mood_label_from_score
from pet.reactions import SystemReactionController
from pet.render import render_pet_canvas
from pet.species import SPECIES_ORDER, UNLOCK_RULES, get_species
from pet.states import (
    ALL_STATES,
    DEFAULT_REACTION_TOGGLES,
    STAGE_THRESHOLDS,
    compute_stage,
    xp_for_next_stage,
)
from pet.unlocks import DEFAULT_NAMES, evaluate_unlocks, get_effective_unlocked, switch_species

__all__ = [
    "PetAnimator",
    "BehaviorController",
    "FeedController",
    "HoldPetController",
    "PlayController",
    "SystemReactionController",
    "is_image_path",
    "MoodBlender",
    "IDLE_BEHAVIORS",
    "add_mood",
    "check_reunion_kind",
    "decay_mood_active",
    "mood_label_from_score",
    "render_pet_canvas",
    "SPECIES_ORDER",
    "UNLOCK_RULES",
    "get_species",
    "DEFAULT_NAMES",
    "evaluate_unlocks",
    "get_effective_unlocked",
    "switch_species",
    "ALL_STATES",
    "DEFAULT_REACTION_TOGGLES",
    "STAGE_THRESHOLDS",
    "compute_stage",
    "xp_for_next_stage",
]
