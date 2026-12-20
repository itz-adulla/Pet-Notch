# Notch Pet for Fenn

A smooth, Dynamic Island-style **pure white (`#FFFFFF`) vector cat** with `#000000` cut-out facial features that lives in your open Fenn notch (`wide` tile), reacts to local Windows state, has autonomous idle behaviors, lasting moods, and interactive feeding, play, and purr-hold mechanics.

> **Notes on API & Protocol Limits:**
> - **Closed pill & hover/drag/hold:** Fenn Protocol v1 only supports `ring`, `glyph`, and `pulse` badges in the collapsed pill, and only discrete `click` + `key` (when `keys=True`) events on canvases (no `pointerdown`/`pointerup`/`drag`/`hover`). Yarn flick uses clicks, Laser uses `L` key hold or toggle, Hold-to-purr uses `Space`/`P` hold or double-click/**Purr**, and Name Tag uses top-center cursor entry.
> - **Desktop PCs (no battery):** On desktops where `psutil.sensors_battery()` / `GetSystemPowerStatus` reports no battery, battery/charging reactions do nothing.
> - **Downloads watcher:** Uses Windows `SHGetKnownFolderPath` (read-only `os.scandir` polling every ~3.5s, ignoring partial extensions until size is stable for 2s) rather than adding a `watchdog` dependency.
> - **Wi-Fi/internet detection:** Uses `psutil.net_if_stats()` + Windows `INetworkListManager::GetConnectivity` via `ctypes` COM with zero pings and zero network traffic.

## System Reactions (Local Only, Priority: `sleep > meeting > reactions > behaviors`)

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

### System Reactions
- [ ] **Battery & Charging**: On a laptop, unplug the charger below 20% → tired posture + 1-bar battery (`<= 10%` shakes); plug charger back in → hugs white plug + glowing lightning bolt; charge to 99–100% → happy stretch. *(Or click **Plug In** / **Full Bat** in Settings debug row; desktop PCs skip battery reactions.)*
- [ ] **Wi-Fi / Internet Drop**: Turn Wi-Fi off in Windows Quick Settings for >3 seconds → cat tilts head & ears with `"?"`, then `"..."` after 10 seconds. Turn Wi-Fi back on → perk-up hop (`!`). *(Or click **Net Drop** / **Reconnect** in Settings debug row.)*
- [ ] **Download Finished**: Download any file to your Windows `Downloads` folder (or save a test file there and wait 2s) → cat trots in with a white ribboned package, sets it down, and it fades out after ~4s. Toggle **Downloads reaction** off in Settings and verify no reaction triggers.

### Interactions, Behaviors, Moods & Stats
- [ ] **Feed (`files` drop)**: Drop an image onto the open page → white fish treat (`+10` mood); drop `.txt` → plain food (`+5`); 6th drop in 3 min → belly rub & refusal.
- [ ] **Play**: Click the yarn ball (or **Yarn**) for 2D bounce & pounce (`+8` mood, tired panting after ~60s); hold **`L`** (or click **Laser**) for mouse-following laser dot.
- [ ] **Pet & Hold**: Click cat (`+5` mood, hearts); hold **`Space`/`P`** on the open page (or double-click / **Purr**) for half-closed eyes, vibration lines, `+1 mood/sec`, and 300 ms release ease.
- [ ] **Stats & Name Tag**: Hover into notch for 3s fading name tag; click tag/chart icon for `birth_date`, `age_days`, `total_focus_minutes`, 10m-threshold `current_streak` / `longest_streak`, and 2-step **Reset stats**.
