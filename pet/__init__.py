"""Notch Pet 1-bit sprites, state machine, and frame animator."""

from pet.animation import PetAnimator
from pet.sprites import render_pet_canvas
from pet.states import (
    ALL_STATES,
    DEFAULT_REACTION_TOGGLES,
    STAGE_THRESHOLDS,
    compute_stage,
    xp_for_next_stage,
)

__all__ = [
    "PetAnimator",
    "render_pet_canvas",
    "ALL_STATES",
    "DEFAULT_REACTION_TOGGLES",
    "STAGE_THRESHOLDS",
    "compute_stage",
    "xp_for_next_stage",
]
