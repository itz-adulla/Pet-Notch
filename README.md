# Notch Pet for Fenn

A smooth, Dynamic Island-style **pure white (`#FFFFFF`) vector cat** with `#000000` cut-out facial features that lives in your open Fenn notch (`wide` tile), reacts to what you are doing on Windows, has autonomous idle behaviors, lasting moods, and interactive feeding, play, and purr-hold mechanics.

> **Notes on Fenn Protocol v1 Limits:**
> - **Closed pill:** Fenn Protocol v1 only supports `ring`, `glyph`, and `pulse` badges in the collapsed pill—custom `canvas` sprites are not supported there, so Notch Pet renders in the open notch's `wide` tile.
> - **Hover & drag/hold events:** Fenn Canvas sends discrete left `click` (`{"x", "y"}`) and `key` (`{"key", "repeat", "shift"}` when `keys=True`) events, plus `files` drops while the page is open. It does **not** emit `pointerdown`, `pointerup`, `drag`, `mousemove`, `right-click`, or `tile_hover` events.
>   - **Yarn ball**: Clicking near the yarn ball (or clicking **Yarn**) flicks it with 2D physics (friction, wall bounces, squashy bounce).
>   - **Laser dot**: Holding **`L`** on the open page canvas (`keys=True` repeat) or toggling **Laser** moves the white dot with your cursor.
>   - **Hold-to-purr**: Holding **`Space`** or **`P`** on the open page canvas (`keys=True` repeat) purrs while held and eases out over 300 ms on release; on the tile, rapid double-click (or the **Purr** button) simulates press-and-release hold.
>   - **File drops**: Fenn sends `files` while the plugin page is open (`accepts_files = true`).

## Interactions

1. **Feed it (`files` drop)**:
   - Image drop (`.png`, `.jpg`, `.gif`, etc.) spawns a small white **fish treat** (thin black outline & eye); cat looks, pounces, chews (`nom nom` + crumbs), licks its lips, and gains `+10` mood.
   - Any other file spawns plain food (`+5` mood). Files are **never** read, moved, copied, or deleted.
   - **Fullness cap**: After 5 consecutive feedings in 3 minutes, the cat rubs its belly and refuses more until cooldown passes.
2. **Play (Yarn Ball & Laser Dot)**:
   - Tiny white **yarn ball** with thin black strands sits in the corner; flicking/clicking it rolls & bounces it within the canvas while the cat tracks, crouches, and pounces to bat it back.
   - **Laser dot**: Hold **`L`** on the open page (or click **Laser**) to guide the white dot; the cat chases it.
   - Grants `+8` mood per session (3-minute cooldown), and after ~60 seconds of continuous play the cat gets tired and pants.
3. **Pet & Hold**:
   - Single click gives a short heart reaction (`+5` mood).
   - Hold **`Space`/`P`** (on open page) or double-click / click **Purr** for half-closed eyes, thin vibration lines, `+1 mood/sec`, and a smooth 300 ms ease-out on release.

## Manual Test Checklist

- [ ] **Feed (Plain vs Fish Treat & Fullness)**: Open the Notch Pet page, drop a `.png`/`.jpg` image onto Fenn → verify the white fish treat appears, cat pounces, chews with crumbs, licks its lips, and mood rises `+10`. Drop a `.txt` file → plain food (`+5`). Drop 5+ files in a row → after 5, the cat rubs its belly and refuses more until 3 minutes pass.
- [ ] **Play (Yarn Ball & 60s Fatigue)**: Click the yarn ball in the corner (or click **Yarn**) → verify rolling, friction, squashy wall bounces, and the cat watching/pouncing to bat it away (`+8` mood once per session). Keep flicking/playing for ~60s → verify the cat gets tired and pants.
- [ ] **Play (Laser Dot)**: With the Notch Pet page open, hold **`L`** (or click **Laser**) and move your mouse → verify the white laser dot tracks your cursor and the cat chases it.
- [ ] **Pet & Hold**: Single-click the cat → short hearts (`+5` mood). Hold **`Space`** or **`P`** on the open page (or double-click the cat / click **Purr**) → half-closed eyes, thin vibration lines, `+1` mood/sec; release `Space`/`P` (or click again) → eases back smoothly over ~300 ms.
- [ ] **Idle Behaviors & Moods**: Check **Settings** tab debug buttons (`Groom`, `Chase`, `Stretch`, `Knock`, `Sulking`, `Bored`, `Content`, `Happy`) and verify `state.json` persists under `%APPDATA%\Fenn\plugin-data\notchpet\`.
