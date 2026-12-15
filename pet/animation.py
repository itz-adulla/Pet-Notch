"""Frame-based animation sequencer with low-CPU idle pacing."""

import time


class PetAnimator:
    """Advances animation frames at ~8-10 fps when active, slower when idle/sleep."""

    def __init__(self):
        self.frame = 0
        self.last_tick = time.monotonic()

    def step(self, state):
        """Returns (advanced: bool, sleep_hint: float) for the main loop."""
        now = time.monotonic()
        if state in ("wake", "dance", "love", "eat", "hot"):
            interval = 0.11  # ~9 fps for expressive animations
        elif state in ("focus", "idle", "tired", "night", "sad"):
            interval = 0.18  # ~5.5 fps for gentle idle/blink/tail swish
        else:  # sleep
            interval = 0.50  # ~2 fps for sleeping Z's

        if now - self.last_tick >= interval:
            self.last_tick = now
            self.frame = (self.frame + 1) % 10000
            return True, interval
        return False, max(0.02, interval - (now - self.last_tick))
