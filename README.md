# Notch Pet for Fenn

A smooth, Dynamic Island-style **pure white (`#FFFFFF`) vector pet** (**Cat, Dog, Bunny, Penguin, and Ghost**) with `#000000` cut-out facial features that lives in your open Fenn notch (`wide` tile), reacts to local Windows state, has autonomous idle behaviors, lasting moods, unlockable species, and interactive feeding, play, and purr-hold mechanics.

> **Notes on API & Protocol Limits:**
> - **Closed pill & hover/drag/hold:** Fenn Protocol v1 only supports `ring`, `glyph`, and `pulse` badges in the collapsed pill (not custom pill vector drawings, so compact head icons render on `small` 1x1 tiles and small pickers). Canvas supports discrete `click` + `key` (when `keys=True`) events only (no `pointerdown`/`pointerup`/`drag`/`hover`). Yarn flick uses clicks, Laser uses `L` key hold or toggle, Hold-to-purr uses `Space`/`P` hold or double-click/**Purr**, and Name Tag uses top-center cursor entry.
> - **Ghost opacity:** Fenn Canvas applies `#FFFFFFXX` alpha per primitive rather than per layer, so overlapping primitives show brighter/darker internal seams under partial alpha; Ghost therefore renders in solid `#FFFFFF`.
> - **Desktop PCs (no battery):** On desktops where `psutil.sensors_battery()` / `GetSystemPowerStatus` reports no battery, battery/charging reactions do nothing.
> - **Downloads watcher:** Uses Windows `SHGetKnownFolderPath` (read-only `os.scandir` polling every ~3.5s, ignoring partial extensions until size is stable for 2s) rather than adding a `watchdog` dependency.
> - **Wi-Fi/internet detection:** Uses `psutil.net_if_stats()` + Windows `INetworkListManager::GetConnectivity` via `ctypes` COM with zero pings and zero network traffic.
> - **Meeting detection:** Reads `HKCU\Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone` (`LastUsedTimeStart > 0` and `LastUsedTimeStop == 0`) plus process names / visible window titles (never reads or records audio/meeting content).
> - **Gaming & FPS-drop proxy:** Uses foreground process list (`DEFAULT_GAME_EXES` + `game_processes` in `state.json`), monitor `is_fullscreen` geometry, and Windows PDH `\GPU Engine(*engtype_3D)\Utilization Percentage` (never hooks or injects into games). True in-game FPS / ETW PresentMon requires elevation/hooking, so nervous tail twitch & sweat drop use **CPU/GPU spike and sustained load proxies** instead of real FPS.

## Unlockable Species (`pet/species/`)

All species share one parametric rig (`pet/species/base.py`) and swap behavior variants cleanly:
- **Cat** (`Mochi`) — Starter. Groom/lick paw, tail chase, arch stretch, knock ball.
- **Dog** (`Biscuit`) — Unlock: **3-day streak**. Floppy bouncing ears, wagging tail, happy tongue, ear scratch (`groom`), & play bow (`stretch`).
- **Bunny** (`Clover`) — Unlock: **10 total focus hours**. Tall independent ears (droop when sleeping/sulking), puff tail, binky hops, both-paw ear wash (`groom`), & lazy flop (`stretch`).
- **Penguin** (`Pip`) — Unlock: **25 treats fed**. Thin-outlined face & belly mask, waddle, flapping flippers, flipper preen (`groom`), flipper fan (`hot`), & extra love for fish treats.
- **Ghost** (`Boo`) — Unlock: **14-day streak** or **20 midnights running**. Wavy hem, stub arms, floats/drifts without walking, 360° spin (`stretch`), & ghostly push (`knock`).

*(Thresholds live in `UNLOCK_RULES` inside `pet/species/__init__.py`. For testing, click **Unlock All** in Settings or press **`U`** on the open page, or set `"debug_unlock_all": true` in `state.json`.)*

### Species & Unlock Test Checklist
- [ ] **Unlock & Celebration**: Meet a species' unlock threshold (or pre-seed `state.json` e.g. `"current_streak": 3`, `"treats_fed": 25`, `"total_focus_minutes": 600`, or `"midnight_crossings": 20`) → triggers a white vector confetti burst, joyful hop, and `"Unlocked <Species>!"` bubble once.
- [ ] **Species Picker & Silhouettes**: Open Settings → unlocked species show live previews & **Choose**/**Active**; locked species show a plain white silhouette + lock icon + requirement text.
- [ ] **Name Preservation**: Switch unlocked species before renaming → name adopts the new default (`Mochi` → `Biscuit`); set a custom name, then switch → custom name and all stats/streaks stay preserved.
- [ ] **Per-Species States & Accessories**: Check `idle`, `sleep` (white Santa cap fits between/atop ears cleanly), `dance`, `happy`, `sulking`, `gaming` (white headset), and `groom`/`stretch`/`knock` for each species.

## Context Modes (`sleep > meeting > system reactions > gaming > other`)

1. **Meeting Mode (`meeting`)**:
   - Triggered locally by active mic usage (`ConsentStore\microphone`) or running conferencing apps/browser tabs (Zoom, Teams, Google Meet, Discord voice, Webex, Skype).
   - Cat sits still and upright with calm half-closed eyes, shows a brief `"shhh"` paw-to-mouth gesture and `"quiet"` bubble once at entry (`< 3s`), then keeps minimal slow breath and slow blink (`~4 fps`) with zero random behaviors or bubbles. Stretches quietly when the call ends. Toggleable in **Settings** (`Meeting mode`).
2. **Gaming Mode (`gaming`)**:
   - Triggered by a known game process, a non-shell fullscreen foreground window, or sustained high 3D GPU load (`>= 65%` for `>= 10s`).
   - Wears a white gaming headset (crown band between ears, one ear cup, mic boom, thin black outlines; replaced by sleep's Santa cap if idle 5m).
   - Eyes stay screen-focused; CPU/GPU spikes or sustained high load trigger a nervous tail twitch, escalating to a white sweat drop if load stays very high. Relaxes and removes the headset when closed. Toggleable in **Settings** (`Gaming mode`).

## System Reactions (Local Only)

1. **Battery & Charging (`charging`, `tired`, `battery_full`)**:
   - Plugged in & charging: hugs a tiny white plug with cord, half-closed content eyes, glowing white lightning bolt on plug-in.
   - `< 20%` and unplugged: tired posture, droopy ears, one-bar battery icon (`<= 10%` adds a small shaking worry shiver).
   - Fully charged (`>= 99%` while plugged): happy stretch, then relaxes.
2. **Wi-Fi / Internet Drops (`net_drop`, `net_reconnect`)**:
   - Requires connection loss for `>= 3s` before reacting: tilts head & ears with a white `"?"` bubble (`0–10s`), switching to `"..."` after `10s`.
   - Reconnects with a perk-up hop (`!`).
3. **Download Finished (`download_done`)**:
   - Watches Downloads read-only, ignores `.crdownload`/`.part`/`.tmp`/`.download`/`.opdownload`/`.partial`, waits 2s for size stability, and debounces multi-file batches into one reaction.
   - Cat trots in carrying a tiny white package with thin black outline & ribbon, sets it down, and the package fades out after ~4s. Toggleable in **Settings** (`Downloads reaction`).

## Manual Test Checklist

### Context Modes
- [ ] **Meeting Mode**: Join a mic call (Zoom/Teams/Google Meet/Discord voice) or open a Google Meet tab → cat sits upright, calm half-closed eyes, `"shhh"` + `"quiet"` bubble once for ~3s, then near-zero still motion (`~4 fps`). Wait 5+ min idle to confirm Sleep Santa cap still overrides Meeting. End the call → cat stretches quietly and returns to normal. *(Or click **Meeting** / **End Ctx** in Settings debug row.)*
- [ ] **Gaming Mode**: Launch a game (e.g. `cs2.exe`/`valorant.exe`), make an app fullscreen, or sustain `>= 65%` 3D GPU load for 10s → white headset (band between ears, ear cup, mic boom), focused eyes, tail twitch. Spike CPU/GPU load → rapid nervous tail twitch (`gaming_stress=1`), escalating to sweat drop under heavy load (`gaming_stress=2`). Close game → removes headset and relaxes. *(Or click **Gaming** / **Game Lag** / **End Ctx** in Settings debug row.)*

### System Reactions
- [ ] **Battery & Charging**: On a laptop, unplug the charger below 20% → tired posture + 1-bar battery (`<= 10%` shakes); plug charger back in → hugs white plug + glowing lightning bolt; charge to 99–100% → happy stretch. *(Or click **Plug In** / **Full Bat** in Settings debug row; desktop PCs skip battery reactions.)*
- [ ] **Wi-Fi / Internet Drop**: Turn Wi-Fi off in Windows Quick Settings for >3 seconds → cat tilts head & ears with `"?"`, then `"..."` after 10 seconds. Turn Wi-Fi back on → perk-up hop (`!`). *(Or click **Net Drop** / **Reconnect** in Settings debug row.)*
- [ ] **Download Finished**: Download any file to your Windows `Downloads` folder (or save a test file there and wait 2s) → cat trots in with a white ribboned package, sets it down, and it fades out after ~4s. Toggle **Downloads reaction** off in Settings and verify no reaction triggers.

### Interactions, Behaviors, Moods & Stats
- [ ] **Feed (`files` drop)**: Drop an image onto the open page → white fish treat (`+10` mood); drop `.txt` → plain food (`+5`); 6th drop in 3 min → belly rub & refusal.
- [ ] **Play**: Click the yarn ball (or **Yarn**) for 2D bounce & pounce (`+8` mood, tired panting after ~60s); hold **`L`** (or click **Laser**) for mouse-following laser dot.
- [ ] **Pet & Hold**: Click cat (`+5` mood, hearts); hold **`Space`/`P`** on the open page (or double-click / **Purr**) for half-closed eyes, vibration lines, `+1 mood/sec`, and 300 ms release ease.
- [ ] **Stats & Name Tag**: Hover cursor into top-center notch → white rounded name tag with thin black text (`3s` duration, `0.6s` fade); click name tag or `chart-bar` icon → opens Stats card (`name`, `stage`, `age_days`, `total_focus_minutes` in hours, `current_streak` / `longest_streak`, `mood`, `total_pets`, `treats_fed`, `play_sessions`, and 2-step **Reset stats**).
- [ ] **Fake Date / Time for Streak Testing**: Quit or disable Notch Pet (or stop plugin dev reload momentarily), edit `%APPDATA%\Fenn\plugin-data\notchpet\state.json` (or Windows system date), e.g. set `"birth_date"` to 5 days ago, `"today_date"` to today, `"today_active_minutes": 9.8`, `"last_qualified_date"` to yesterday (`YYYY-MM-DD`), and `"current_streak": 2`. Re-enable/save a file to reload and stay active for ~15s until `today_active_minutes >= 10.0` → streak increments to `3`. Setting `"last_qualified_date"` to 2+ days ago resets `current_streak` to `0` on reload (while keeping `longest_streak`).
