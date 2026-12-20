# Notch Pet for Fenn

A smooth, Dynamic Island-style **pure white (`#FFFFFF`) vector cat** with `#000000` cut-out facial features that lives in your open Fenn notch (`wide` tile), reacts to what you are doing on Windows, and grows over time (`kitten` → `young` → `adult`).

> **Note on Closed Pill & Hover:**
> - Fenn Protocol v1 only supports `ring`, `glyph`, and `pulse` badges in the collapsed pill—custom `canvas` sprites are not supported there. Notch Pet uses the collapsed pill to mirror a live countdown `ring` (`"25m"`..`"1m"`) whenever a Focus session is active, while rendering the animated cat in the open notch's `wide` tile.
> - Fenn does not send a `tile_hover` event to notch tiles (`app.preview()` is taskbar-only). Notch Pet displays a native `tooltip` on hover and detects when your cursor enters the top-center notch area to show the rounded name tag for ~3 seconds before fading out.

## Features

- **Pure white vector cat (`#FFFFFF`)**: Smooth pear-shaped body, solid white belly, pointed triangular ears, small oval eyes, triangle nose, `"w"` mouth, whiskers, tucked front paws, back ovals, and a flowing curled tail.
- **Parametric animation & adaptive CPU**: Continuous breathing, lagged tail wave, 120 ms blinks, 280 ms state blending (~30 fps only while animating, ~6–12 fps when calm/asleep).
- **Name tag**: A small rounded white tag with thin black text and outline appears briefly for ~3 seconds when moving into the notch, then fades out. Clicking the name tag (or the chart icon) opens the **Stats** view.
- **Productive Focus & Break Nudge**: Choose **15m / 25m / 50m** Focus timers in Settings (with live collapsed-pill countdown ring) plus a 45-minute **Hydrate / Break** (`sip`) reminder after uninterrupted work.
- **Live PC Pulse & Call Quiet Mode**: Shows live CPU%, battery/AC state, and Windows **Now Playing** track right in the Hero Card, plus automatic calm still mode during mic/Zoom/Meet/Teams/Discord calls (`ConsentStore\microphone` read-only).
- **Monthly Event Costumes (±5 Days)**: Dresses the cat in a pure-white vector costume from 5 days before through 5 days after seasonal events across all 12 months (`New Year's Day` Jan 1, `Valentine's Day` Feb 14, `St. Patrick's Day` Mar 17, `Easter` & `Earth Day` Apr 22, `May Day` May 1, `Summer Solstice` Jun 21, `Mid-Summer` Jul 4, `Int'l Cat Day` Aug 8, `Autumn Equinox` Sep 22, `Halloween` Oct 31, `Thanksgiving` 4th Thu Nov, `Christmas` Dec 25), with instant `< Event >` / `Auto` preview in Settings.
- **Interactive Care & Copy Summary**: Drop an image for a white fish treat (`+5 XP`, 5-treat cap), double-click or toggle **Purr**, flick the **Yarn** ball, or click **Share** to copy your daily focus/streak summary to the clipboard.
- **Monochrome Stats & Settings**: View `name`, `stage`, `age_days`, `total_focus_minutes` (hours), `current_streak`, `longest_streak`, `current_mood`, `total_pets`, `treats_fed`, and `play_sessions`, plus a **Daily 10m Streak Goal** bar and two-step **Reset stats** confirmation.

## Installation

1. Place this folder at `%APPDATA%\Fenn\plugins\notchpet\`.
2. (Optional) Enable **Plugin dev mode** in **Fenn Settings** so Fenn reloads the folder on save.
3. Fenn reads `requirements.txt` (`psutil>=5.9.0`, `winrt-Windows.Media.Control>=2.0.0`). Without those packages, CPU/battery fall back to Win32 `ctypes` and media detection stays off safely.
4. Expand Fenn's notch or press `Ctrl+Shift+B` to open **Notch Pet**.

## Reactions & States

| State | Trigger & Visual |
| --- | --- |
| `idle` | Gentle breathing, 120 ms blinks, flowing curled tail, head eases toward cursor |
| `sleep` | Idle 5+ min: curled sleeping cat wearing a white santa cap (with breathing sway) + floating `"z"`/`"Z"` |
| `wake` | Return from sleep: happy hop + white `!` |
| `dance` | Media playing: smooth swaying bounce + white music note |
| `hot` | CPU ≥ 85% for 8+ sec: panting + smooth white teardrop sweat |
| `focus` | 25m Focus timer (or IDE window): small white beanie between ears |
| `love` | Click cat: `^ ^` eyes + smooth white vector hearts |
| `tired` | Laptop battery < 20% unplugged: droopy eyes + minimal white battery icon |
| `night` | 1:00 AM–5:00 AM: sleepy yawn |
| `eat` | Drop a file on the open page (file untouched): chomping + white crumbs |
| `meeting` | Active mic or conferencing window (Zoom/Teams/Meet/Discord voice): calm upright quiet pose (`shhh` at start, ultra-low FPS) |
| `charging` | Charger plugged in: hugs white plug + glowing white lightning bolt |
| `battery_full` | Reaches `99–100%` while plugged in: happy stretch + heart |
| `hydrate` | 45 min continuous active work or Focus timer finished: gentle `"sip"` break nudge |
| `sad` | Ignored 3+ days: droopy ears + `?` (never dies) |

## Growth, Active Streaks & `state.json`

Saved locally every 60 seconds and on shutdown in `%APPDATA%\Fenn\plugin-data\notchpet\state.json`:
- `birth_date`, `age_days`
- `total_focus_minutes` (counts active PC time only, `idle_seconds < 120`, never idle time or restart double-counting)
- `current_streak`, `longest_streak` (a day qualifies once `today_active_minutes >= 10.0`)
- `total_pets`, `treats_fed`, `play_sessions`, `current_mood`, `stage`, `xp`

## Manual Test Checklist

- [ ] **Name tag (`~3s` fade)**: Move your mouse away from the top of the screen, then move it up into the notch. Verify the small rounded white name tag with thin black text appears and fades out after ~3 seconds.
- [ ] **Open Stats view**: Click the visible name tag (or the chart icon on the tile, or press `Ctrl+Shift+B`) to open the **Stats** tab. Confirm it displays `name`, `stage`, `age` (`0 d`), `Focus Time`, `Streak`, `Best Streak`, `Today Active`, `Pets`, `Treats`, `Play`, and `Mood`.
- [ ] **Care counters**: Click the cat (`Pets` increments), drop a file on the open page (`Treats` increments), and click the yarn ball / **Yarn** button (or **Focus 25m**) (`Play` increments cleanly with cooldown).
- [ ] **Play with Yarn**: Click near the white yarn ball on the tile or open page (or click **Yarn** in the dock) → verify 2D bounce + squash on wall/floor hits, cat watching/crouching/pouncing to bat it back, returning to low idle FPS once still, and panting briefly after ~60s continuous play.
- [ ] **Two-step Reset stats**: Click **Reset stats** → verify it asks **Confirm Reset** / **Cancel** without resetting yet; click **Cancel** to verify stats stay intact, then click **Reset stats** → **Confirm Reset** to zero counters while keeping your pet's name and toggles.
- [ ] **How to fake date/time passing to test age & streaks**:
  1. Close Fenn (or toggle the plugin off briefly so it doesn't overwrite on shutdown).
  2. Open `%APPDATA%\Fenn\plugin-data\notchpet\state.json`.
  3. Set `"birth_date"` to 5 days ago (e.g. `"2026-12-12"`) to verify `Age` shows `5 d`.
  4. To test qualifying a day and incrementing a streak: set `"today_date"` to today, `"last_qualified_date"` to yesterday's ISO date, `"current_streak": 2`, `"longest_streak": 2`, and `"today_active_minutes": 9.9`. Save the file and restart/enable the plugin. Stay active for ~10 seconds until `today_active_minutes` crosses `10.0`—verify `Streak` and `Best Streak` both become `3 d`.
  5. To test a missed day resetting `current_streak`: set `"today_date"` to yesterday and `"last_qualified_date"` to 3 days ago with `"current_streak": 4, "longest_streak": 4`, then start the plugin—verify `Streak` resets to `0 d` while `Best Streak` remains `4 d`.
