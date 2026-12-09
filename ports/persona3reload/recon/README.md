# P3RAPRecon (Persona 3 Reload)

A UE4SS Lua mod that only watches: it finds which game flags change when you beat a Full Moon boss, reach a
Tartarus floor or rank up a Social Link, so the Archipelago mod can detect those. It never changes the game.

## Install (My Ready AP does this; by hand:)
1. UE4SS 3.0.1 (https://github.com/UE4SS-RE/RE-UE4SS/releases, `UE4SS_v3.0.1.zip`) into
   `P3R\P3R\Binaries\Win64\` (the folder with P3R.exe).
2. In `Win64\UE4SS-settings.ini`, `[EngineVersionOverride]`: `MajorVersion = 4`, `MinorVersion = 27`
   (P3R's engine isn't detected by itself).
3. Copy `P3RAPRecon\` into `Win64\Mods\` and add `P3RAPRecon : 1` to `Win64\Mods\mods.txt`.

## Use
Play normally. Right after something worth a check (a boss down, a new floor, a Social Link rank), press **F7**.
Send back the `recon_*.txt` files in `Win64\Mods\P3RAPRecon\`.
0.1.4 also writes `recon_counters.txt` (game counters that change), `recon_hooks.txt` (flags/counters set by game
scripts) and `recon_flags_on_at_start.txt`, and in `recon_marks.txt` which way of reading flags works (0.1.3 read
nothing and said nothing).

## Versions
The recipe names a versioned zip (`P3RAPRecon-<version>.zip`) so a new version re-downloads. Never delete an older
zip: an app that synced the older recipe still asks for it. Older names are copies of the newest one.
