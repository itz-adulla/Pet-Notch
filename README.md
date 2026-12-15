# Notch Pet for Fenn

A tiny **1-bit black-and-white (`#000000` / `#FFFFFF`) pixel-art cat** that lives in your open Fenn notch (`wide` tile), reacts to what you are doing on Windows, and grows over time (`kitten` → `young` → `adult`).

> **Note on Closed Pill:** Fenn Protocol v1 only supports `ring`, `glyph` (Phosphor icon), and `pulse` badges in the collapsed pill—custom `canvas` sprites are not supported there. Notch Pet therefore renders on its `wide` tile inside the open notch and leaves the closed pill blank.

## Installation

1. Place this folder at:
   `%APPDATA%\Fenn\plugins\notchpet\`
2. (Optional) Enable **Plugin dev mode** in **Fenn Settings** (under the two columns) so Fenn auto-loads and reloads the plugin folder on save.
3. Fenn detects `requirements.txt` (`psutil>=5.9.0`, `winrt-Windows.Media.Control>=2.0.0`) and offers one-click install into the plugin's isolated environment. If dependencies are not installed yet, `psutil` sensors fall back to Win32 `ctypes` (`GetSystemTimes` / `GetSystemPowerStatus`), and media detection gracefully stays off without crashing.
4. Open Fenn's notch, click the pencil icon to move/resize **Notch Pet** (defaults to `wide`, supports `small` and `large`), or press `Ctrl+Shift+B` to jump straight to its page.

## Reactions & States

| State | Trigger |
| --- | --- |
| `idle` | Default: breathing, blinking, tail swish, glances toward cursor side |
| `sleep` | User idle for 5+ minutes (`GetLastInputInfo`), curled up with floating `Z` |
| `wake` | User returns from 5+ min idle: stretch + happy hop (`!`) |
| `dance` | Media/music playing via Windows Media Session (`winrt` / `winsdk`) |
| `hot` | CPU stays ≥ 85% for 8+ seconds: sweating & panting |
| `focus` | Built-in 25m Focus timer active (or coding IDE foreground window) |
| `love` | Clicking the pet or clicking **Pet**: happy eyes + floating pixel heart |
| `tired` | Laptop battery < 20% and unplugged: droopy eyes + pixel battery icon |
| `night` | Local time between 1:00 AM and 5:00 AM: yawning in a nightcap |
| `eat` | Dropping any file onto the open Notch Pet page (file is untouched) |
| `sad` | Ignored for 3+ days (gentle sleepy/sad mood; pet never dies) |

## Growth & Persistence

- Saved locally in `%APPDATA%\Fenn\plugin-data\notchpet\state.json` (`FENN_DATA_DIR`, so dev mode reloads do not loop and updates preserve your pet).
- **XP** is earned from active PC usage, 25m Focus sessions, and daily streaks—never from spam-clicking.
- **Stages:** `kitten` (0 XP) → `young` (120 XP) → `adult` (400 XP).
- **Privacy:** Zero network calls and zero telemetry.

## Manual Test Checklist in Fenn

- [ ] **Open notch (`idle`)**: Expand Fenn; verify the pure black-and-white pixel cat blinks, breathes, swishes its tail, and glances left/right when moving your cursor across the screen.
- [ ] **Pet (`love`)**: Click the cat on the tile or page; confirm happy `^ ^` eyes and a floating pixel heart appear.
- [ ] **Focus (`focus`)**: Click the sliders icon (or press `Ctrl+Shift+B`) to open the page, click **Start Focus (25m)**, and verify the cat wears a headband behind a tiny pixel desk.
- [ ] **Eat (`eat`)**: While the Notch Pet page is open, drag and drop any small file onto Fenn; confirm the nom animation plays and the file itself is untouched.
- [ ] **Dance (`dance`)**: Play audio in Spotify, YouTube, or another media app (with `winrt-Windows.Media.Control` installed); confirm head bobbing + pixel music note.
- [ ] **Hot (`hot`)**: Run a brief CPU stress load (>85% for ~10s); confirm panting + pixel sweat drop.
- [ ] **Sleep & Wake (`sleep` → `wake`)**: Leave mouse/keyboard untouched for 5 minutes to see curled-up sleeping `Z`, then move the mouse to see the wake hop (`!`).
- [ ] **Night (`night`)**: Between 1:00 AM and 5:00 AM local time (with no higher-priority trigger active), confirm the nightcap + yawn.
- [ ] **Tired (`tired`)**: Unplug laptop below 20% battery; confirm droopy eyes + pixel battery icon.
- [ ] **Settings & Persistence**: Rename your pet, toggle a reaction off, reload Fenn, and confirm `state.json` in `%APPDATA%\Fenn\plugin-data\notchpet\` kept your name, toggles, and XP.
