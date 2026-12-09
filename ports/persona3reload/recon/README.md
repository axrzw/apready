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
0.1.4 (counters, hooks, other call forms) crashed the game; 0.1.5 only makes the 0.1.3 call and writes what it
answers (or its error) in `recon_marks.txt`, plus `recon_flags_on_at_start.txt`.
0.1.6: `GWorkFlagChk(id)` always failed and `GWorkFlagChk(0, bit)` crashed reading 0xa, so the first parameter is a
WorldContextObject: it now passes the PlayerController. Once, it runs UE4SS's GenerateLuaTypes (else GenerateSDK) and
copies the GlobalWorkBpLib signatures into `recon_signatures.txt`.
0.1.7: flags through `GWorkFlagChkValue(id, out)`, counters 0-255 (`recon_counters.txt`), the story position
(`recon_story.txt`, UGlobalWork GetSequenceParam).
0.1.8: OnOff 0 = on; when a save loads (story major leaves 101) it re-reads everything quietly.

## Versions
The recipe names a versioned zip (`P3RAPRecon-<version>.zip`) so a new version re-downloads. Never delete an older
zip: an app that synced the older recipe still asks for it. Older names are copies of the newest one.
