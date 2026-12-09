# Persona 3 Reload: Archipelago design (draft, Dec 2026)

Status: design only. Nothing exists yet (checked: the Archipelago games sheet, GitHub search "persona archipelago",
"persona 3 archipelago": only Persona 5 Royal has a world, LuigiARC/Archipelago-P5R + Persona5AP.Client).

## Is it allowed / safe
- Single-player, no anti-cheat (Steam version). Mods are normal for this game (Reloaded-II, GameBanana).
- We never ship game files: only our apworld and our Reloaded-II mod.

## Way in
- Unreal Engine 4 (`P3R.exe`, `Content/Paks`). The P3R modding scene uses **Reloaded-II** C# mods with
  **Unreal Essentials** (pak/asset loading) and signature-scanned function hooks (Reloaded.Hooks). UE4SS also loads,
  but Reloaded-II is what players already use, so: one C# Reloaded-II mod + Archipelago.MultiClient.Net (the
  same stack as the Persona 5 Royal client).
- The game keeps progress in **flags** (event bitflags, like P5R) and counters (social link ranks, Tartarus floor,
  calendar). The mod reads them every frame / on change to detect checks. Finding the flag ids needs the game on a
  Windows PC: phase 2 ships a small "flag logger" mod the owner runs while playing.

## Locations (things done once, the game can see them)
| Group | Count | Detected by | Option |
|---|---|---|---|
| Full Moon bosses (Priestess ... Hanged Man) | 10 fights | boss-defeated flags | always |
| Tartarus guardians (block floor bosses) | ~25 | boss flags | always |
| Tartarus floors reached, every N floors | ~50 (N=5) | max floor counter | `tartarus_floor_step` (0 = off) |
| Social Link ranks 2..10, 18 arcana (not the automatic ones) | up to 162 | rank counters | `social_link_checks`: off / every 3 ranks / every rank |
| Elizabeth's requests | ~80 | request-done flags | `request_checks` on/off |
| Theurgy / Persona compendium | later | | |
Missable ones (time-limited requests, dated events) are marked missable and get filler only.

## Items
- **Progression**
  - `Tartarus Pass: Arqa / Yabbashah / Tziah / Harabah / Adamah` (5): the mod stops the climb at the block's first
    floor (the stairs/teleporter refuse) until the pass is received, even if the story opened the block.
  - `Fusion: <Arcana>` (22): the Velvet Room won't fuse a Persona of that arcana until received (start with 3).
  - `Party: Yukari / Junpei / Akihiko / Mitsuru / Aigis / Ken / Koromaru / Shinjiro` (optional): can't be picked
    for the Tartarus party until received; story fights keep their forced party.
- **Useful**: skill cards, accessories, weapons, Twilight Fragments, yen bundles.
- **Filler**: medicine, SP items, yen.
- **Traps** (option): Fatigue (party "Tired"), Fear status at battle start, lose 10% yen.

## Regions and logic (coarse)
Menu -> Dorm/School (social links, sphere 1) -> Thebel (floors 2-21, sphere 1) -> Arqa (Pass) -> Yabbashah (Pass) ->
Tziah (Pass) -> Harabah (Pass) -> Adamah (Pass) -> Goal. Fusion items gate nothing logically (QoL power), party items
gate nothing. The story calendar opens blocks by date: logic ignores dates (they always come), but late-calendar
locations are kept out of early spheres with progression balancing.

## Goal (option `goal`)
- `full_moons`: defeat N Full Moon bosses (default 6, about half the story).
- `tartarus_floor`: reach floor N.
- `nyx`: finish the game (very long).

## Owner's additions (Dec 2026)
- **Pick the floor where Tartarus stops** (`tartarus_top_floor`, 10-264): floor checks and passes only up to it; with
  goal `tartarus_floor` it is the goal.
- **In-game help like the RE4 Remake mod** (`check_markers`, on): the mod marks what still has checks: the floors left
  in the current block, the Social Link partners with a pending rank check (an icon on the map / town), and what
  item is there (from the room, LocationScouts without a hint). A small F9 list "what's left" per area.
- **Mini-game traps like Sonic Adventure 2 AP**: a short game over the screen that you must clear before you move on:
  Math Quiz (answer a sum), Arrow Sequence (press the arrows shown), Memory (repeat a short pattern), Reaction (press
  when the bar is in the zone). 10-20 seconds; failing just costs a bit of HP or yen. Plus party traps: Fatigue,
  Fear, Yen Loss. `trap_percentage` + `enabled_traps`.

## Death Link
- Send: game over (party wiped or the protagonist falls).
- Receive (option `death_link_mode`): `damage` (party loses 30% max HP, never lethal) / `kill` (game over).
- `death_link_amnesty` (Range 0-10).

## What the mod must do
1. Read `ap_connection.json` (host, port, slot, password, death_link) next to the mod; F9 opens a connect box.
2. Watch flags/counters -> `LocationChecks` (resend all on reconnect).
3. Block: Tartarus passes, fusion arcana, party members.
4. Grant received items by index (stored per seed in the save folder), show a small message in game.
5. Report the goal; Death Link both ways.

## Phases
1. apworld (Python): items, locations, regions, options, tests, 1- and 3-player generation. **Done as a draft:**
   `ports/persona3reload/apworld/p3r`, CI `p3r-apworld.yml` runs its tests and real generations on the latest Archipelago.
2. Flag discovery: a Reloaded-II "flag logger" mod; the owner plays 20-30 minutes and sends the log.
3. The real mod: checks + grants first (sphere 1 playable: Thebel floors + social links), then the blocks.
4. My Ready AP recipe (Reloaded-II install, mod zip, connect file, launch) and a dry run.
