# Notch Pet for Fenn

A smooth, Dynamic Island-style **pure white (`#FFFFFF`) vector cat** with `#000000` cut-out facial features that lives in your open Fenn notch (`wide` tile), reacts to what you are doing on Windows, has autonomous idle behaviors, lasting moods, and grows over time (`kitten` → `young` → `adult`).

> **Notes on Fenn Protocol v1 Limits:**
> - **Closed pill:** Fenn Protocol v1 only supports `ring`, `glyph`, and `pulse` badges in the collapsed pill—custom `canvas` sprites are not supported there, so Notch Pet renders in the open notch's `wide` tile.
> - **Hover detection:** Fenn does not emit a `tile_hover` event for notch tiles. Notch Pet uses native `tooltip` on hover plus a lightweight top-center `GetCursorPos` check to show and fade the 3-second name tag.
> - **Held pet:** Fenn Protocol v1 emits discrete `click` events (no `pointerdown` / `pointerup` hold duration events). A **Purr** toggle button (`+1 mood/sec`) is included alongside click-to-pet (`+5 mood`).

## Features

- **Pure white vector cat (`#FFFFFF`)**: Smooth pear-shaped body, solid white belly, pointed triangular ears, small oval eyes, triangle nose, `"w"` mouth, whiskers, tucked front paws, back ovals, and a flowing curled tail.
- **Idle Random Behaviors** (every 20–60s while `idle` and not `sulking`, never repeating twice in a row, instantly canceled on interaction/state change):
  - `groom`: paw arcs up to wipe cheek & face
  - `tail_chase`: circular spin chasing tail, then sits dizzy
  - `stretch`: paws slide forward, back arches smoothly
  - `knock`: tiny white ball/cup appears at tile edge, cat glances & swipes it off with a bounce
- **Lasting Mood System (`0–100`)**:
  - `sulking` (`0–20`): sits facing away with drooping ears & slow tail (no random behaviors)
  - `bored` (`21–40`): slumped posture, slow blinks, slowly looks around
  - `content` (`41–70`): normal cat look
  - `happy` (`71–100`): purring chest bob, half-closed happy eyes, slight smile, slow tail sway
  - Decays `-1` per 20 minutes of active PC time with no interaction; rises on click (`+5`), Purr (`+1/s`), play (`+8`), and feeding (`+10`); blends smoothly over ~500 ms.
  - **12+ hour reunion**: On first launch after ≥ 12 hours away, shows a joyful reunion hop (if above `sulking`) or a forgiving head nudge (if `sulking`).
- **Stats, Streaks & Name Tag**: 3-second fading hover name tag, `birth_date`, `age_days`, `total_focus_minutes`, 10-minute active-day `current_streak` / `longest_streak`, care counters, and 2-step **Reset stats**.

## Manual Test Checklist

### Behaviors & Moods (Quick Debug Buttons in Settings Tab)
- [ ] **Idle Behaviors (`Groom`, `Chase`, `Stretch`, `Knock`)**: Open the **Settings** tab and click each button under **Test Behaviors & Moods**. Verify smooth 280 ms ease-in/out, and verify clicking the cat or dropping a file cancels any running behavior immediately.
- [ ] **Lasting Moods (`Sulking`, `Bored`, `Content`, `Happy`)**: Click each mood button and verify the 500 ms gradual transition:
  - `Sulking` (`10`): cat turns to face away (smooth white back of head, drooping ears, no face visible).
  - `Bored` (`30`): slumped posture, slow blinks, glances around.
  - `Content` (`55`): upright normal cat.
  - `Happy` (`85`): gentle chest bob, half-closed curved eyes, slight smile, slow tail sway.
- [ ] **Mood Hooks**: Click **Pet** (`+5`), toggle **Purr** (`+1/sec`), start **Focus 25m** (`+8`), drop a file on the open page (`+10`).
- [ ] **12h+ Reunion**: Close Fenn, edit `%APPDATA%\Fenn\plugin-data\notchpet\state.json` to set `"last_active_ts"` to 13 hours ago (`current_epoch - 46800`), and set `"mood_score": 65` (for joyful hop) or `"mood_score": 10` (for forgiving nudge), then start Fenn.

### Stats, Name Tag & Streaks
- [ ] **Name tag**: Move cursor away from top, then into the notch; verify the rounded white tag fades out after ~3 seconds. Clicking it opens **Stats**.
- [ ] **Reset stats**: Click **Reset stats** → **Cancel** (unchanged), then **Reset stats** → **Confirm Reset** (counters zeroed; name & toggles kept).
- [ ] **Fake date/time for streaks**: In `state.json`, set `"last_qualified_date"` to yesterday, `"today_date"` to today, `"today_active_minutes": 9.9`, `"current_streak": 2`; after ~10s active PC time, `Streak` increments to `3`.
