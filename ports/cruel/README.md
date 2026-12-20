# CRUEL: Archipelago port (My Ready AP)

CRUEL (Steam 2689470, James Dornan) has no Archipelago support anywhere (sheet + GitHub, Dec 2026), so this is ours.

## Way in (Godot 4, no mod support in the game)
`override.cfg` next to `Cruel.exe` adds an autoload: `CruelAP="*res://CruelAP/mod.gd"`. Godot reads override.cfg
from the executable's folder, and a `res://` path that is not in the game's pack falls back to that folder, so the
`CruelAP/` scripts load as plain GDScript with no change to the game's files. Tested with Godot 4.3 on a fake game
(exported pack + our folder). Removing `override.cfg` turns the mod off.

## Phase 1: recon (`recon/CruelAPRecon-<v>.zip`, recipe `cruel_recon`)
`CruelAP/recon.gd` writes `CruelAP/recon/recon_<time>.txt`: engine version, autoloads, input actions, file NAMES in
res:// and user://, every script's property/method/signal names, how watched numbers change, every signal of the
interesting nodes (player, game, shop, dog, floor...) with its arguments, scene changes, nodes added/removed per script
(enemy deaths). F7 = MARK. Names and numbers only: no game code is copied. Never delete old recon zips.

## Phase 2: the mod + apworld (built Dec 2026 from the owner's recon run)
- World `apworld/cruel` (game "CRUEL", 47 locations): Reach Floor 2-10, a perk in each break room 1-9, lifetime stats
  (combo, kills, headshots, window kills, gamble wins, dog fed, perks in one run). 7 Floor Keys (floor N needs N-3),
  3 Starting Cans, filler Can of Soda / Full Heal, traps Can Thief / Combo Breaker / Half Health. Goal: escape
  (a final scene after floor 10). slot_data carries every location as [id, kind, n], so the mod has no ids.
- Mod `mod/CruelAP/ap.gd` (0.2.0): an Archipelago client in GDScript (WebSocketPeer, wss then ws; ws first for the
  app's local relay) + the game hooks from the recon: GlobalLogic (currentLevel, drinks, playerPerks, enemiesKilled,
  headshots, windowKills, times_won_gamble, fedDog/dog_fatness, playerHealth, getDrinkLimit/getMaxHealth),
  PlayerStats.currentCombo/clearCombo, /root/Level/Player (isDead, onDeath, checkDeath/hitPlayer),
  /root/BreakRoom (progress_button disabled + progressLabel while the next floor is locked), SceneLoader final
  scenes. Stats are per run in the game, so the mod adds them up per seed in CruelAP/saves/<seed>_<slot>.json in the game folder (0.2.1;
  0.2.0 used user://cruelap, which Steam Cloud syncs: Steam asked about a cloud conflict, owner Dec 2026; an old save is moved once)
  (with the last applied item index). Methods are called only after checking their argument count at runtime.
  In game: the top-left log, F9 = keys and what's left. recon.gd only loads with CruelAP/recon.on.
- `python ports/cruel/build_release.py` -> release/cruel-<v>.apworld + CruelAP-<v>.zip (tests/test_cruel_release.py;
  never delete old ones). `ci/e2e.py`: a real MultiServer + the mod in a fake CRUEL (same node names) under headless
  Godot 4.3: connect, checks, the locked break room, keys, cans, a trap, Death Link both ways, goal (passed).
