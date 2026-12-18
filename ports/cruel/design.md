# CRUEL: Archipelago design (Dec 2026)

Owner: "make it fun and good, without long tests". One short solo recon run (phase 1), then the real mod.

## The game, in short
Roguelite boomer shooter, one life per run. A run = 10 floors of a living building (fire chases you), enemies change
per floor (ghosts/cultists 1-3, crows 4, pig demons 5, riot shields 6, monkeys 7, spiders 8, goblins 9, chainsaw 10).
Soda cans = health + currency (carry 3, Hoarder/Juggler raise it). Shops between floors sell perks (rerolls cost
soda), the Luck TV gambles (win a can / Erik steals a perk). A dog you can feed. End of floor 10: Kill or Spare.
Modes: Murder (main), Endless (5 perks at start, no shops), Perfectionist, No Guns. Stats the game tracks (from the
achievements): combo, headshots, windows (defenestration), gambling wins, deaths.

## The idea: "the building is locked"
Each run you push higher, but floors above your keys stay sealed: the elevator/exit to floor N+1 only works with
enough **Floor Keys** (soft gate if the exit can't be blocked: floor checks above your keys don't count). Meanwhile
everything you do on the floors you CAN reach sends checks, so every run gives the group something, and every death
is just "another run" (fits a roguelite and Death Link).

## Locations (~60 at default)
| Group | Count | Needs |
|---|---|---|
| Reach floor 2..10 | 9 | Floor Keys (floor N needs N-3 keys; 1-3 open) |
| Shop on floor N: buy a perk | 9 | same keys as the floor |
| Escape: finish floor 10 (Kill / Spare) | 2 | all keys |
| Combo 25/50/100/150/200/300 | 6 | 100+ need 2 keys, 200+ 5 keys (logic) |
| Kills total 25/50/100/200/350/500/750/1000 | 8 | none (bigger ones logically later) |
| Out of a window 1/10/25/50/100 | 5 | none |
| Headshots 50/100/250/500/1000 | 5 | none |
| Gambling wins 1/2/3 | 3 | none |
| Feed the dog 1/3/5 | 3 | none |
| Perks in one run 3/5/7/10 | 4 | keys (more shops reached) |
Options turn groups off (any group the mod can't detect after recon is removed).

## Items
- **Floor Key** x7 (progression; goal needs all).
- **Extra Soda Slot** x2 (useful: +1 can capacity for every run), **Starting Soda** x3 (start each run with +1 can),
  **Starting Perk** x2 (a random perk at run start), **Sharp Eye** (aim assist bonus?) - only what the game exposes.
- Filler: **Soda** (one can now), **Ammo Box**, **Heal**.
- Traps (option): **Erik's Visit** (lose a random perk), **Fire Rush** (fire speeds up 30 s), **Can Thief**
  (lose all cans), **Dog Hungry** (dog eats a can).

## Goal
Escape: finish floor 10 holding all Floor Keys (choice: kill / spare / either). Alternative: Endless floor N.

## Death Link
A death ends your run (a new run starts at floor 1 with all received items). Receive options: **die** or
**lose all cans + half your health** (default: gentle; dl_fit 2). Sent on the player's death (cause from the game).
Free deaths (the app's relay) work as for other games.

## Client
All in GDScript inside the game: WebSocketPeer (wss, then ws), Connect / ReceivedItems (by index, kept per seed in
user://cruelap_<seed>.json) / LocationChecks / StatusUpdate / Bounce DeathLink. Connection from
`CruelAP/connection.json` (written by My Ready AP). Small in-game log (items in/out), F9 = what's left.

## Phase 1 recon tells us (names to fill in `adapter.gd`)
floor number + floor change, player health + death, cans (count/max) + how to add, shop purchase + perk list +
how to add/remove a perk, Luck result, dog feed, kills/headshots/windows/combo counters (or the signals), run start /
mode, end choice, the exit/elevator node (to block).
