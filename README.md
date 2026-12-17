# Notch Pet for Fenn

A smooth, Dynamic Island-style **pure white (`#FFFFFF`) vector cat** with `#000000` cut-out facial features that lives in your open Fenn notch (`wide` tile), reacts to what you are doing on Windows, and grows over time (`kitten` → `young` → `adult`).

> **Note on Closed Pill:** Fenn Protocol v1 only supports `ring`, `glyph` (Phosphor icon), and `pulse` badges in the collapsed pill—custom `canvas` sprites are not supported there. Notch Pet therefore renders on its `wide` tile inside the open notch and leaves the closed pill blank.

## Vector Rendering & Animation

- **Pure white vector silhouette (`#FFFFFF`)**: Built from anti-aliased overlapping `circle`s and convex `polygon`s (no `rect` body blocks, no pixel grids, no gray shading).
- **Cut-out facial features (`#000000`)**: Big round eyes, tiny nose, and small curved mouth drawn in pure black to match the dark notch background.
- **Parametric animation**: Continuous sine breathing, lagged sine-wave tapered curled tail, 120 ms smooth blink, eased ear twitches, ease-out cursor head-following, and 280 ms smooth pose blending between states.
- **Adaptive pacing**: Renders up to ~30 fps only during transitions/active animations and drops to ~6–12 fps when calm or asleep; skips duplicate draws when unchanged.
- **Compact small-tile mode**: On `small` (`44×44`) tiles, switches to a simplified crisp cat head + ears + eyes instead of shrinking the full body.

## Installation

1. Place this folder at:
   `%APPDATA%\Fenn\plugins\notchpet\`
2. (Optional) Enable **Plugin dev mode** in **Fenn Settings** (under the two columns) so Fenn auto-loads and reloads the plugin folder on save.
3. Fenn detects `requirements.txt` (`psutil>=5.9.0`, `winrt-Windows.Media.Control>=2.0.0`) and offers one-click install into the plugin's isolated environment. Without those packages, CPU/battery sensors fall back to Win32 `ctypes` (`GetSystemTimes` / `GetSystemPowerStatus`), and media detection stays off safely.
4. Open Fenn's notch, click the pencil icon to move/resize **Notch Pet** (defaults to `wide`, supports `small` and `large`), or press `Ctrl+Shift+B` to jump straight to its page.

## Reactions & States

| State | Trigger & Visual |
| --- | --- |
| `idle` | Gentle breathing, smooth 120 ms blink, flowing curled tail, head eases toward cursor side |
| `sleep` | Idle 5+ min: curled into a round white ball, slow breathing, floating white `"z"` / `"Z"` |
| `wake` | Return from sleep: stretched upward hop with smooth white `!` |
| `dance` | Media playing: smooth swaying head/body bounce + floating white music note |
| `hot` | CPU ≥ 85% for 8+ sec: panting open mouth + smooth white teardrop sweat |
| `focus` | 25m Focus timer (or IDE window): cut-out black headband + minimal white desk/laptop |
| `love` | Click pet: happy `^ ^` eyes + smooth white vector hearts floating up and fading out |
| `tired` | Laptop battery < 20% unplugged: droopy half-lidded eyes + minimal white battery icon |
| `night` | 1:00 AM–5:00 AM: curved white nightcap + yawning open mouth |
| `eat` | Drop a file on the open page (untouched): smooth chomping mouth + floating white crumbs |
| `sad` | Ignored 3+ days: droopy ears + white `?` (never dies) |

## Growth & Persistence

- Saved locally in `%APPDATA%\Fenn\plugin-data\notchpet\state.json`.
- **XP** is earned from active PC usage, 25m Focus sessions, and daily streaks—never from spam-clicking.
- **Stages:** `kitten` (0 XP) → `young` (120 XP) → `adult` (400 XP).
- **Privacy:** Zero network calls and zero telemetry.

## Manual Test Checklist in Fenn

- [ ] **Open notch (`idle`)**: Expand Fenn; verify the smooth white cat breathes gently, blinks smoothly, flows its curled tail, and eases its head/eyes toward your cursor left/right.
- [ ] **Compact (`small`) tile**: Resize the tile to `small` in Fenn's editor; verify it switches to the simplified head-with-ears-and-eyes view instead of squishing the full body.
- [ ] **Pet (`love`)**: Click the cat on the tile or page; confirm smooth transition to `^ ^` eyes and rising pure-white vector hearts that fade out.
- [ ] **Focus (`focus`)**: Open the page (`Ctrl+Shift+B` or sliders button), click **Start Focus (25m)**, and verify the cut-out headband and white desk/laptop silhouette appear.
- [ ] **Eat (`eat`)**: While the Notch Pet page is open, drop any small file onto Fenn; confirm the chomp animation plays and the file is untouched.
- [ ] **Dance (`dance`)**: Play audio in a media app (with `winrt-Windows.Media.Control` installed); confirm smooth swaying bounce + floating white music note.
- [ ] **Hot (`hot`)**: Run a brief CPU stress load (≥85% for ~10s); confirm panting mouth + smooth white teardrop sweat sliding down.
- [ ] **Sleep & Wake (`sleep` → `wake`)**: Leave input idle for 5 minutes to verify the cat blends into a curled white sleeping ball with rising `"z"`/`"Z"`, then move the mouse to see the wake hop.
- [ ] **Night (`night`)**: Between 1:00 AM and 5:00 AM local time (when idle), confirm the white nightcap and yawning mouth.
- [ ] **Tired (`tired`)**: Unplug laptop below 20% battery; confirm droopy eyes and the minimal white battery icon.
