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

## What we found in the P3R modding scene (Dec 2026)
- Game state lives in **UGlobalWork** (the save data): bitflag sections 0-5, 384 int counters, the calendar
  (days since April 1), money, the party, Social Link data (`pCommunityWork`). rirurin/p3rpc.nativetypes has the
  struct and `GetUGlobalWork` (sig `48 89 5C 24 ?? 57 48 83 EC 20 48 8B 0D ?? ?? ?? ?? 33 DB`); flag id =
  section << 28 | bit (e.g. 0x3000002e BTL_SHUFFLE_LOVERS_BONUS, 0x1000003f + arcana = Social Link reversed).
- Its field offsets drift between game builds (the `arcana` screen-reader mod measured the item bag 0x568 further
  on), so the mod should go through the game's own reflected functions: UE `GlobalWorkBpLib` (GWorkFlagChk,
  GWorkFlagChkValue, GWorkGetMoney, GWorkGetPartyID ... called by name, as `arcana` does), and `FldDungeonControlActor`
  for Tartarus. Those survive patches.
- UE4SS 3.0.1 works on P3R with `[EngineVersionOverride] MajorVersion = 4, MinorVersion = 27` (P3R-Coop, p3r-fast-forward).
- Phase 2 tool: `recon/P3RAPRecon` (UE4SS Lua, read-only): lists GlobalWorkBpLib's functions, sweeps all ~12.8k
  flags every ~3 s and logs changes with the date, logs the Tartarus controller's numbers, F7 = a numbered mark.
  Tested here in a fake UE4SS harness (flag change, floor change and mark all logged). My Ready AP installs it:
  recipe `p3r_recon` (UE4SS + ini + the zip from this repo).

## In-game look (mockups/: items in/out, mini-game traps, F9 "what's left", check markers)
P3R's own style: deep blue, cyan, slanted panels. In-game text stays short English (UE fonts can't shape Arabic);
the Arabic lives in My Ready AP's room page.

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
2. Flag discovery: `recon/P3RAPRecon` (UE4SS Lua, ready); the owner plays 20-30 minutes with F7 marks and sends the log.
3. The real mod: checks + grants first (sphere 1 playable: Thebel floors + social links), then the blocks.
4. My Ready AP recipe (Reloaded-II install, mod zip, connect file, launch) and a dry run.

## Findings from the owner's PC (Dec 2026, recorder 0.1.3-0.1.6)
- `UGlobalWorkBpLib` (from UE4SS's CXX header dump, `recon/findings_signatures_2026-12-09.txt`):
  `GWorkFlagChkValue(int32 Index, EGWorkOnOffEnum& OnOff)`, `GWorkFlagChk(FName, EGWorkOnOffEnum&)`,
  `GWorkFlagOnValue/OffValue(int32)`, `int32 GWorkGetCounterValue(int32 CntNo)`, `GWorkGetCounter(FName)`,
  `int32 GWorkGetMoney()`, `int32 GWorkGetPartyID(int32 Index)`, `GWorkIsPartyExists(int32 PCID)`. No world context.
- `UGlobalWork : UGameInstance` has `GetSequenceParam(EGWorkSeqType&, int32& major, int32& Minor, int32& mKfEvent)`:
  the story position.
- UE4SS 3.0.1 Lua: an out parameter takes a table and comes back as `t.<ParamName>`; a wrong argument count throws;
  a number passed as an FName crashed the game (0.1.4). The player controller class is `ItfController`.
- Recorder 0.1.7 on the owner's PC: `GWorkFlagChkValue(id, out)` works. `EGWorkOnOffEnum`: 0 = on, 1 = off (title
  screen: 12788 of 12800 read 1; loading a mid-game save set 1870 to 0). Ids section<<28|bit are accepted (sections 0-5).
- Story position `GetSequenceParam`: title screen type=1 major=101 minor=101; in the field after loading major=201
  minor=102 kf=-1. `GWorkGetCounterValue` 0..255 works; after load e.g. counter 94 = 54000, 155 = 113,
  115-132 = 3, 133-138 = 5 (meanings still unknown).
- Tartarus session (0.1.7, 17 min, F7 at many floors; 0.1.7 logged OnOff inverted, read "off" as on):
  - **counter 213 = highest Tartarus floor reached**: 14 -> 15 at the moment story minor became 239, -> 16 at
    minor 240. This is the floor check: send "Floor N" when counter 213 >= N.
  - story `major=299` = in Tartarus; `minor` = 224 + current floor (minor 239 = floor 15, 240 = floor 16; the
    player rode the teleporter to floor 6 = minor 230 and climbed). Back in the field: major 201.
  - counter 221 gained bit 15 then bit 16 at the same moments (a reached-floors bitmask, partly; bits 0-6 and 12
    were not set: unclear). Flags 0x2000072D + floor turned on when arriving at floors 12, 15, 16.
  - counter 90 (+9) and 89 (+6) rose during the climb: likely battles / shadows (to confirm).
  - leaving to the title screen: every counter back to 0 and the flags to their title values (the reader must
    ignore that, as 0.1.8 does for loads).
- "Social Link" session (0.1.8, new save, early April, kf 150 -> 175): the owner's F7s were NOT rank-ups but
  right answers in class (Academics). So counters 152/154 are probably Academics points / class answers. No link rank yet.
  Around both rank-ups: flags 0x5000000D / 0x5000000E and 0x0000000D turn on for ~30 s (an event/UI state, not a
  rank); 0x4000014A, 0x4000018A/C/D/E, 0x000003E9, 0x20000146 turned on and stayed; counters 152 (0->1->2) and
  154 (1->2->3) rose a minute before each mark. Ranks are probably kept in their own structure: 0.1.9 copies the
  header dump's link/rank/calendar/boss classes into recon_classes.txt to find a reader.
- Header dump classes (recon_classes, 0.1.9): `UGlobalWork::pCommunityWork` (0x300D8) -> `UCommunityWork` (only
  `pCommunityHandle` is reflected; the ranks are native data, no reflected getter). Rank-up UI:
  `AUIRankUpDraw` -> `AUICmmRankUpDraw` -> `AUICmmRankUPAnimManager` (StartRankUpInAnime, PlaySE). Boss battles:
  `AFldBossBattleScript`; `ABtlActor::IsBoss()`. Tartarus: `AFldDungeonControlActor` (SetNextFieldFloor).
  0.2.0 logs when a rank-up screen / link-points screen / boss battle script object is created (NotifyOnNewObject).
  Fallback for the apworld if a link's arcana can't be read: count rank-up screens ("Social Link rank-up #N").

## Reading the game without more test sessions (Dec 2026, owner: "too hard to set up each test")
Source: rirurin's open P3R modding repos (rirurin/p3rpc.nativetypes `Xrd777.cs`, rirurin/p3rpc.slplus
`SocialLink/*.cs`). No LICENSE file in either: don't copy their code; use the facts, or depend on their published
Reloaded-II library mods. Their field offsets are from an older build (UGlobalWork::pCommunityWork 0x247D8 there,
0x300D8 in the owner's dump): never hard-code offsets, use signatures or reflection.
- Social Links: `UCommunityHandler::GetCmmEntry(handler, arcanaId)` returns `CmmPtr {u16 ArcanaId; CmmEntry* entry}`,
  `CmmEntry {u16 Rank; u16 Points}`; ids 0..0x16 are vanilla. Signature (call site, indirect):
  `E8 ?? ?? ?? ?? 48 63 AE ?? ?? ?? ?? 48 89 44 24 ??`. Handler = UGlobalWork -> pCommunityWork -> pCommunityHandle
  (+0x30, reflected). Rank-up screen: `AUICmmRankUpDraw` Rank +0x2B8, ArcanaId +0x2D4 (older build).
  => the real mod (C#, Reloaded-II like P5R's) reads every link's rank directly: no rank-up session needed.
- Calendar: `UGlobalWork.Calendar {u32 DaysSinceApril1; ECldTimeZone TimeOfDay; ...}` (TimeOfDay 1 EarlyMorning ..
  7 Night, 8 Shadow = Dark Hour, 9 Midnight). Full Moon bosses: a boss is beaten once the date is past its night
  (the story can't go on otherwise) -> no boss session needed either; `AFldBossBattleScript` marks the fight.
- Counters: 384 of them (the recorder watched 0..255). Flags sections 0-5 = 384/384/640/64/64/64 bytes (matches).
- Tartarus floor: counter 213 (highest floor), seen in the owner's session.
So the recon phase is done for the first playable version: floors (counter 213), Full Moons (date), Social Links
(GetCmmEntry), social stats (counters, Academics seen moving 152/154). Next: the real Reloaded-II mod.

## Mod 0.1 (Dec 2026): playable with what the recorder proved
Reloaded-II C# was the plan, but every reader it needs (GlobalWork, flags, counters) is unproven from C#, while UE4SS
Lua calls already work on the owner's PC. So 0.1 = `mod/P3RAP` (UE4SS Lua) + the "Persona 3 Reload Client" in the
apworld, talking through text files in the mod folder (`bridge.py` has the format and rules, tested without a game):
- mod -> `ap_state.txt` every second (loaded, floor = counter 213, story, money, moon age/time zone/season for later),
  `ap_events.txt` (gameover from `UIGameOverPoem`, boss from `FldBossBattleScript`).
- client -> `ap_inbox.txt` (`seed`, then `<n> <action> <value> <name>` per received item); the mod gives items n > the
  number in `ap_applied.txt` (per seed): money (GWorkAddMoney), heal (GWorkFullRecoveryAllPartyMember), yenloss.
- Checks: "Reach NF" every step floors up to the top floor + "<block> Final Guardian" when its last floor is reached;
  floors of a block count only once its pass and every pass below are in (the game can't stop the climb, so they wait).
- Defaults follow what 0.1 can do: goal tartarus_floor, no Full Moon/Social Link checks, all fusion, no party locks,
  Yen Loss Trap only. Receiving Death Link has no in-game effect yet (no reflected HP setter).
Next (0.2): Full Moons from the moon age/date the mod already writes (first real sessions show the values), Social Links
via the native GetCmmEntry (C#, or a UE4SS C++ mod), Death Link damage.
