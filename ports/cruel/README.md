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

## Phase 2: the mod + apworld (design in design.md)
