"""Cat species implementation (matches original smooth white vector cat identically)."""

import fenn
from pet.shapes import (
    BLACK,
    WHITE,
    add_curled_tail,
    add_face_cutouts,
    add_head_and_ears,
    add_paws,
    add_pear_body,
)
from pet.species.base import SpeciesRig


class CatSpecies(SpeciesRig):
    species_id = "cat"
    display_name = "Cat"
    default_pet_name = "Mochi"

    def draw_tail(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        s = rig["s"]
        bx, by = rig["bx"], rig["by"]
        body_mult = rig["body_mult"]
        stretch_env = pose["beh_env"] if pose.get("behavior") == "stretch" else (0.75 if pose.get("state") == "battery_full" else 0.0)
        add_curled_tail(
            shapes,
            bx + 5.6 * s * body_mult,
            by + 4.4 * s,
            s,
            pose["tail_phase"],
            pose["tail_amp"] * (1.25 if stretch_env > 0.2 else 1.0),
            pose["curl"],
        )

    def draw_body(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        stretch_env = pose["beh_env"] if pose.get("behavior") == "stretch" else (0.75 if pose.get("state") == "battery_full" else 0.0)
        add_pear_body(shapes, rig["bx"], rig["by"], rig["s"], rig["body_mult"], pose["breath"], pose["curl"], stretch_env=stretch_env)

    def draw_limbs(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        add_paws(
            shapes,
            rig["bx"],
            rig["bottom_y"],
            rig["s"],
            pose["curl"],
            pose=pose,
            hx=rig["hx"],
            hy=rig["hy"],
            silhouette_only=silhouette_only,
        )

    def draw_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        ear_tilt = 1.0 if pose.get("state") == "net_drop" else 0.0
        add_head_and_ears(
            shapes,
            rig["hx"],
            rig["hy"],
            rig["hr"],
            rig["s"],
            pose["ear_droop"],
            pose["ear_twitch"],
            pose["ear_twitch_side"],
            ear_tilt=ear_tilt,
        )

    def draw_face(self, shapes, rig, pose):
        add_face_cutouts(shapes, rig["hx"], rig["hy"], rig["hr"], rig["s"], pose)

    def draw_compact_head(self, shapes, rig, pose, col=WHITE, silhouette_only=False):
        add_head_and_ears(
            shapes,
            rig["hx"],
            rig["hy"],
            rig["hr"],
            rig["s"],
            pose["ear_droop"],
            pose["ear_twitch"],
            pose["ear_twitch_side"],
        )
        if not silhouette_only:
            add_face_cutouts(shapes, rig["hx"], rig["hy"], rig["hr"], rig["s"], pose)
