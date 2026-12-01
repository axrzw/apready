# HITMAN Co-op game test, 2026-12-02 01:18

**38 of 40 checks passed.**

| | Check | Seen |
|---|---|---|
| PASS | the mod reports this version | 0.15.0 |
| PASS | it knows the game version | 3.300.0 |
| PASS | the log opens with the build line | 2026-12-02 01:12:07.524 +258802.37  INFO  start   / settings: general.test_control = C:\hit-man\kit\HitmanCoop-TestKit\tools\gametest\results\20261202-011202\coop-cmd.txt, log.level = debug |
| PASS | the log names Windows and the hardware |  |
| PASS | the log names the mod loader | 2026-12-02 01:12:07.524 +258802.36  INFO  start   / mod loader ZHMModSDK.dll v4.2.1.0, dinput8.dll (no version) |
| PASS | every game patch applied | [7.0, 7.0] |
| PASS | log lines carry date, game time, level and category | 2026-12-02 01:12:07.523 +258802.36  INFO  start   / HITMAN Co-op 0.15.0 by Jordan Rodrigues, HitmanCoop build for game 3 |
| PASS | the log is at debug level for testing | {'level': 'DEBUG', 'path': 'C:\\Program Files (x86)\\Steam\\steamapps\\common\\HITMAN 3\\Retail\\mods\\HitmanCoop.log'} |
| PASS | the game starts with its settings file tuned for co-op, and the mod sees it | .524 +258802.37  INFO  start   / game files: thumbs.dat tuned for co-op (the game reconnects to IOI's servers by itself) |
| PASS | the online watch reads the game's online state and Steam | borrowed copy (Family Sharing), 0 sign-outs / changes: [258835] trigger flow; [258836] starting to connect; [258837] fetching configuration; [258838] online consent; [258854] offline;  / account known |
| PASS | hosting gives a join code | 82GPG8 |
| PASS | the bot joins and syncs | Connected |
| PASS | the game's Instinct colours took the partner colour |  |
| PASS | the log says they are together |  |
| PASS | standing together, every NPC is the host's | puppets 0, client owns 0, 83 npcs, 0 alert, nearest to partner 12.4 m, partner at -27.1 -24.1 0.5, 0 changes, spot -0.5 20.7 3.1 |
| PASS | a health line every 10 s | 2026-12-02 01:15:27.884 +259002.73  INFO  stats   / together / link rtt 7 ms (best 6), ping 6 ms, loss 0.0%, jitter 2 ms, out 634 kbps, in 25 kbps, 0 unacked, 0 held a frame, 0 dropped, 0 came late / npcs 83 listed, 83 ours, 0 puppets, 0 theirs without data / sent 16.0 snapshots/s (84 npcs/s), 191.1 |
| PASS | the sync check ran and found the games agree | {'at': 259008, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''} |
| PASS | NPCs near the bot are handed to it | puppets 8, client owns 8, 83 npcs, 0 alert, nearest to partner 0.1 m, partner at -0.5 20.7 3.1, 0 changes, spot -0.5 20.7 3.1 |
| PASS | they become puppets here once their positions arrive | {'puppets': 8, 'clientOwns': 8, 'guardPuppets': 8, 'skippedThinks': 5923, 'check': {'at': 259008, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''}} |
| PASS | the puppets' AI is skipped (more skipped with puppets than for the stand-in alone) | 166.0/s before, 1404.7/s with 8 puppets |
| PASS | puppets stay where they are put (drift under 0.3 m) | .1 snapshots/s (45 npcs/s), 0.0 poses/s, 0 waiting for a whole one, 0 puppets posed / 0 changed hands, puppets +0 -0 (0 for no data, 0 didn't stay put, 0 hit by our 47) / puppet drift avg 0.00 m, max 0.00 m / playback delay npcs 154 ms, partner 80 ms |
| PASS | the sync check finds them in place (but NPCs the mod flagged as not staying put) | {'at': 259028, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''} |
| PASS | no 'AI isn't being skipped' warning | .4 ms) / in a mission: yes, 8 puppets, their AI skipped 14850 times / pins: 8 NPCs, 825 poses put right (up to 35 deg; by angle <10:0 10-45:825 45-80:0 80-100:0 100+:0), 5453 already right, 0 unusable |
| PASS | pins: puppets are pinned, the engine's world matrix is recognised, few poses unusable (under 10%) |  ms a frame (the slowest 13.9 ms) / in a mission: yes, 9 puppets, their AI skipped 16420 times / pins: 9 NPCs, 1453 poses put right (up to 35 deg; by angle <10:24 10-45:1429 45-80:0 80-100:0 100+:0), 5423 already right, 0 unusable |
| PASS | pins: bodies put down turned by 90 degrees are turned back by 80-100 degrees (most corrections) | 5 ms a frame (the slowest 1.4 ms) / in a mission: yes, 9 puppets, their AI skipped 16510 times / pins: 9 NPCs, 6056 poses put right (up to 90 deg; by angle <10:0 10-45:843 45-80:0 80-100:5213 100+:0), 713 already right, 0 unusable |
| PASS | no crash with the pins |  |
| PASS | NPCs the partner stops sending get their own AI back | 9 -> 0 |
| PASS | the log says why |  |
| PASS | they become puppets again when the positions come back | {'puppets': 9, 'clientOwns': 9, 'guardPuppets': 9, 'skippedThinks': 114889, 'check': {'at': 259078, 'compared': 74, 'same': 74, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 9, 'worst': ''}} |
| PASS | NPCs return to the host when the bot comes back | puppets 0, client owns 0, 83 npcs, 0 alert, nearest to partner 10.0 m, partner at -27.4 -19.0 0.5, 9 changes, spot 1.1 20.7 3.1 |
| PASS | no flipping back and forth (under 12 hand-over messages) | 5 |
| **FAIL** | a body to move (knocked out, or killed) | None |
| PASS | restart: back in the mission and in sync | Connected |
| PASS | no crash on restart |  |
| PASS | the log has the restart |  |
| PASS | the game runs on after 47 picks an item up (SDK issue #362) |  |
| **FAIL** | 47 holds the item | None |
| PASS | still running 3 s after the pickup |  |
| PASS | the game closes cleanly | closed |
| PASS | no crash report |  |

## Measured

- AI thinks skipped per second (stand-in only / with puppets): (166.0, 1404.7)
- puppet drift (walking): [0.0, 0.0]
- sync check (bot runs NPCs): {'at': 259028, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''}
- perf:   perf    | 165 fps (frames 6.1 ms on average, the slowest 12 ms), the mod 0.24 ms a frame (the slowest 1.4 ms) | in a mission: yes, 8 puppets, their AI skipped 14850 times | pins: 8 NPCs, 825 poses put right (up to 35 deg; by angle <10:0 10-45:825 45-80:0 80-100:0 100+:0), 5453 already right, 0 unusable
- pins (walking):  ms a frame (the slowest 13.9 ms) | in a mission: yes, 9 puppets, their AI skipped 16420 times | pins: 9 NPCs, 1453 poses put right (up to 35 deg; by angle <10:24 10-45:1429 45-80:0 80-100:0 100+:0), 5423 already right, 0 unusable
- pins (bodies turned 90 deg): 5 ms a frame (the slowest 1.4 ms) | in a mission: yes, 9 puppets, their AI skipped 16510 times | pins: 9 NPCs, 6056 poses put right (up to 90 deg; by angle <10:0 10-45:843 45-80:0 80-100:5213 100+:0), 713 already right, 0 unusable
- sync check (standing): {'at': 259068, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''}
- hand-over messages: 5
- pickup: nothing picked up

## Notes

- game 3.300.0, installed files from C:\hit-man\kit\HitmanCoop-TestKit\_dist\HitmanCoop-0.15.0
- bot: y the host (puppets here), 0 by us; held paused: no. / [    8.67] Shared NPCs: 83 run by the host (puppets here), 0 by us; held paused: no. / [   37.56] Shared NPCs: 75 run by the host (puppets here), 8 by us; held paused: no. / [   62.20] Shared NPCs: 74 run by the host (puppets here), 9 by us; held paused: no. / [  108.14] Shared NPCs: 83 run by the host (puppets here), 0 by us; held paused: no.
- no body after 'lonely 0.7' + 'knockout 3 1'
- no body after 'lonely 0.7' + 'takedown 2 1'
- no body after 'behind 0.7' + 'takedown 2 1'
