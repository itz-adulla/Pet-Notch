"""Notch Pet smooth vector shapes, state machine, and parametric animator."""

from pet.animation import PetAnimator
from pet.events import EVENT_CATALOG, EVENT_IDS, EVENT_META, get_active_event, get_next_event
from pet.play import YarnPlayController
from pet.render import render_pet_canvas
from pet.species import (
    SPECIES_CATALOG,
    SPECIES_ORDER,
    check_species_unlocks,
    species_progress_text,
)
from pet.traits import TRAIT_CATALOG, compute_personality_trait, get_trait_meta
from pet.states import (
    ALL_STATES,
    DEFAULT_REACTION_TOGGLES,
    STAGE_THRESHOLDS,
    compute_stage,
    xp_for_next_stage,
)

__all__ = [
    "PetAnimator",
    "EVENT_CATALOG",
    "EVENT_IDS",
    "EVENT_META",
    "get_active_event",
    "get_next_event",
    "YarnPlayController",
    "render_pet_canvas",
    "SPECIES_CATALOG",
    "SPECIES_ORDER",
    "check_species_unlocks",
    "species_progress_text",
    "TRAIT_CATALOG",
    "compute_personality_trait",
    "get_trait_meta",
    "ALL_STATES",
    "DEFAULT_REACTION_TOGGLES",
    "STAGE_THRESHOLDS",
    "compute_stage",
    "xp_for_next_stage",
]
