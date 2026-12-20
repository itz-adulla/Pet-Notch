"""Notch Pet smooth vector shapes, state machine, and parametric animator."""

from pet.animation import PetAnimator
from pet.play import YarnPlayController
from pet.render import render_pet_canvas
from pet.states import (
    ALL_STATES,
    DEFAULT_REACTION_TOGGLES,
    STAGE_THRESHOLDS,
    compute_stage,
    xp_for_next_stage,
)

__all__ = [
    "PetAnimator",
    "YarnPlayController",
    "render_pet_canvas",
    "ALL_STATES",
    "DEFAULT_REACTION_TOGGLES",
    "STAGE_THRESHOLDS",
    "compute_stage",
    "xp_for_next_stage",
]
