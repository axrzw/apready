# HITMAN Co-op game test, 2026-12-04 06:39

**61 of 67 checks passed.**

| | Check | Seen |
|---|---|---|
| PASS | the mod reports this version | 0.15.0 |
| PASS | it knows the game version | 3.300.0 |
| PASS | the log opens with the build line | 2026-12-04 06:32:32.839 +450827.68  INFO  start   / settings: steam.played_with =, general.follow_host_mission = true, general.port = 47047, general.player_name = Agent, general.start_together = true, |
| PASS | the log names Windows and the hardware |  |
| PASS | the log names the mod loader | 2026-12-04 06:32:32.839 +450827.68  INFO  start   / mod loader ZHMModSDK.dll v4.2.1.0, dinput8.dll (no version) |
| PASS | every game patch applied | [7.0, 7.0] |
| PASS | log lines carry date, game time, level and category | 2026-12-04 06:32:32.837 +450827.68  INFO  start   / HITMAN Co-op 0.15.0 by Jordan Rodrigues, HitmanCoop build for game 3 |
| PASS | the log is at debug level for testing | {'level': 'DEBUG', 'path': 'C:\\Program Files (x86)\\Steam\\steamapps\\common\\HITMAN 3\\Retail\\mods\\HitmanCoop.log'} |
| **FAIL** | the game starts with its settings file tuned for co-op, and the mod sees it | .839 +450827.68  INFO  start   / game files: thumbs.dat tuned for co-op (the game reconnects to IOI's servers by itself) |
| PASS | the online watch reads the game's online state and Steam | ne, 0 drops / Steam: signed in, 0 sign-outs / changes: [450837] trigger flow; [450838] starting to connect; [450839] fetching configuration; [450840] online consent; [450855] offline;  / account known |
| PASS | hosting gives a join code | V36CNY |
| PASS | the bot joins and syncs | Connected |
| PASS | the game's Instinct colours took the partner colour |  |
| **FAIL** | the log says they are together |  |
| PASS | standing together, every NPC is the host's | puppets 0, client owns 0, 83 npcs, 0 alert, nearest to partner 14.8 m, partner at -30.1 -24.3 0.5, 0 changes, spot -0.5 20.7 3.1 |
| **FAIL** | a health line every 10 s |  |
| PASS | the sync check ran and found the games agree | {'at': 451020, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''} |
| PASS | NPCs near the bot are handed to it | puppets 0, client owns 8, 83 npcs, 0 alert, nearest to partner 0.1 m, partner at -0.5 20.7 3.1, 8 changes, spot -0.5 20.7 3.1 |
| PASS | they become puppets here once their positions arrive | {'puppets': 8, 'clientOwns': 8, 'guardPuppets': 8, 'skippedThinks': 9049, 'check': {'at': 451020, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''}} |
| PASS | the puppets' AI is skipped (more skipped with puppets than for the stand-in alone) | 197.5/s before, 1662.5/s with 8 puppets |
| **FAIL** | puppets stay where they are put (drift under 0.3 m) |  |
| **FAIL** | the sync check finds them in place (but NPCs the mod flagged as not staying put) | {'at': 451040, 'compared': 83, 'same': 82, 'fewMetres': 0, 'outOfPlace': 1, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': '28633b04272cae44 24.1 m (partner runs it; here positions arriving, not a puppet yet)'} |
| PASS | no 'AI isn't being skipped' warning | .8 ms) / in a mission: yes, 8 puppets, their AI skipped 18090 times / pins: 8 NPCs, 677 poses put right (up to 29 deg; by angle <10:0 10-45:677 45-80:0 80-100:0 100+:0), 6673 already right, 0 unusable |
| PASS | pins: puppets are pinned, the engine's world matrix is recognised, few poses unusable (under 10%) | .27 ms a frame (the slowest 2.0 ms) / in a mission: yes, 8 puppets, their AI skipped 18311 times / pins: 8 NPCs, 154 poses put right (up to 27 deg; by angle <10:0 10-45:154 45-80:0 80-100:0 100+:0), 7163 already right, 93 unusable |
| PASS | pins: bodies put down turned by 90 degrees are turned back by 80-100 degrees (most corrections) | 7 ms a frame (the slowest 14.3 ms) / in a mission: yes, 8 puppets, their AI skipped 18522 times / pins: 8 NPCs, 6341 poses put right (up to 90 deg; by angle <10:0 10-45:0 45-80:0 80-100:6341 100+:0), 1130 already right, 0 unusable |
| PASS | no crash with the pins |  |
| PASS | NPCs the partner stops sending get their own AI back | 8 -> 0 |
| PASS | the log says why |  |
| PASS | they become puppets again when the positions come back | {'puppets': 8, 'clientOwns': 9, 'guardPuppets': 8, 'skippedThinks': 132584, 'check': {'at': 451090, 'compared': 74, 'same': 74, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 9, 'worst': ''}} |
| PASS | NPCs return to the host when the bot comes back | puppets 0, client owns 0, 83 npcs, 0 alert, nearest to partner 10.0 m, partner at -27.5 -18.9 0.5, 9 changes, spot 2.0 20.7 3.1 |
| PASS | no flipping back and forth (under 12 hand-over messages) | 5 |
| PASS | partnerdown: the partner's kill reaches our game | 2026-12-04 06:37:05.799 +451100.64  DEBUG npc     / [1] client killed c174e1bfd2f4a861: killed here too |
| PASS | partnerdown: the NPC the partner killed lies dead here | 2026-12-04 06:37:12.314 +451107.15  DEBUG body    / Terry Norfolk at (-17.28, -16.74, 0.62), 12.5 m: dead=1 dragged=0 dumped=0 hidden=0 |
| PASS | partnerdown: after the kill both games agree who is down | 2026-12-04 06:37:14.792 +451109.63  DEBUG check   / [1] sync check: 83 NPCs in both games: 82 in the same place, 1 1-5 m apart, 0 over 5 m; 0 only in the partner's game, 0 only in ours, 0 alive in one and down in the other. Worst: c174e1bfd2f4a861 1.2 m (a body) |
| PASS | partnerdown: after the partner's knock-out both games agree who is down | 2026-12-04 06:37:34.797 +451129.64  DEBUG check   / [1] sync check: 83 NPCs in both games: 81 in the same place, 2 1-5 m apart, 0 over 5 m; 0 only in the partner's game, 0 only in ours, 0 alive in one and down in the other. Worst: 514bf3021077c225 2.3 m (a body); c174e1bfd2f4a861 1.2 m (a body) |
| PASS | partnerdown: no crash |  |
| PASS | a body to move (knocked out, or killed) | 2026-12-04 06:37:47.919 +451142.76  DEBUG body    / Ewan Roberts at (-39.52, 13.27, 0.66), 1.4 m: dead=1 dragged=0 dumped=0 hidden=0 |
| PASS | moved out of sight (the partner's word): it really moved (over 1 m) and lies where it was put (under 0.6 m off) | 2026-12-04 06:37:53.266 +451148.11  INFO  body    / Ewan Roberts lies where the partner left it (0.58 m off, pulled 1.4 m, moved 1.4 m, 1 hops, try 1) |
| PASS | pulled in sight: it really moved (over 1 m) and lies where it was put (under 0.6 m off) | 2026-12-04 06:37:56.127 +451150.97  INFO  body    / Ewan Roberts lies where the partner left it (0.24 m off, pulled 2.1 m, moved 1.9 m, 0 hops, try 1) |
| PASS | dragged (the partner's stream): it really moved (over 0.5 m) and lies where it was put (under 0.6 m off) | 2026-12-04 06:38:01.528 +451156.37  INFO  body    / Ewan Roberts lies where the partner left it (0.17 m off, pulled 1.6 m, moved 1.5 m, 0 hops, try 1) |
| PASS | dragged, it is pulled along |  |
| PASS | no crash through all of it |  |
| PASS | restart: back in the mission and in sync | Connected |
| PASS | no crash on restart |  |
| PASS | the log has the restart |  |
| PASS | the game runs on after 47 picks an item up (SDK issue #362) |  |
| **FAIL** | 47 holds the item | None |
| PASS | still running 3 s after the pickup |  |
| PASS | multi: hosting for up to 4 players (3 guests) | 3 |
| PASS | multi: three bots join and all are in sync | [('Test bot', True), ('Bot two', True), ('Bot three', True)] |
| PASS | multi: every guest's mod shows the others | [{'name': 'Test bot', 'synced': True, 'pingMs': 4.66241, 'seesOthers': True}, {'name': 'Bot two', 'synced': True, 'pingMs': 5.23716, 'seesOthers': True}, {'name': 'Bot three', 'synced': True, 'pingMs': 4.86513, 'seesOthers': True}] |
| PASS | multi: the partner's stand-in and two other players' name tags | (True, 2) |
| PASS | multi: Test bot sees the two other guests | [  229.91] Others: 2 shown, 0 poses, names: Bot two, Bot three |
| PASS | multi: Bot two sees the two other guests | [   11.59] Others: 2 shown, 0 poses, names: Test bot, Bot three |
| PASS | multi: Bot three sees the two other guests | [   10.19] Others: 2 shown, 0 poses, names: Test bot, Bot two |
| PASS | multi: the sync check with three guests finds every NPC in place | {'at': 451247, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''} |
| PASS | multi: Test bot agrees with the host on the NPCs | [  276.27] NPCs: 83 listed, 0 run by us, 83 puppets, 0 dropped. Last sync check: 83 compared, 83 same, 0 1-5 m, 0 over 5 m, 0 only the host's, 0 only ours. Worst: - |
| PASS | multi: Bot two agrees with the host on the NPCs | [   57.95] NPCs: 76 listed, 4 run by us, 72 puppets, 0 dropped. Last sync check: 76 compared, 76 same, 0 1-5 m, 0 over 5 m, 7 only the host's, 0 only ours. Worst: - |
| PASS | multi: Bot three agrees with the host on the NPCs | [   56.55] NPCs: 83 listed, 0 run by us, 83 puppets, 0 dropped. Last sync check: 83 compared, 83 same, 0 1-5 m, 0 over 5 m, 0 only the host's, 0 only ours. Worst: - |
| PASS | multi: still all in sync after 40 s | [{'name': 'Test bot', 'synced': True, 'pingMs': 5.36137, 'seesOthers': True}, {'name': 'Bot two', 'synced': True, 'pingMs': 5.36013, 'seesOthers': True}, {'name': 'Bot three', 'synced': True, 'pingMs': 5.36013, 'seesOthers': True}] |
| PASS | multi: a fourth guest is told the game is full | Co-op server: That session is full. |
| PASS | multi: the three are still in | [{'name': 'Test bot', 'synced': True, 'pingMs': 4.85711, 'seesOthers': True}, {'name': 'Bot two', 'synced': True, 'pingMs': 4.90866, 'seesOthers': True}, {'name': 'Bot three', 'synced': True, 'pingMs': 4.98557, 'seesOthers': True}] |
| PASS | multi: a guest leaves and two play on | [{'name': 'Test bot', 'synced': True, 'pingMs': 5.00678, 'seesOthers': True}, {'name': 'Bot two', 'synced': True, 'pingMs': 5.17094, 'seesOthers': True}] |
| PASS | multi: the one who left is gone for the others | [  282.03] Others: 1 shown, 0 poses, names: Bot two |
| PASS | multi: no crash |  |
| PASS | the game closes cleanly | closed |
| PASS | no crash report |  |

## Measured

- AI thinks skipped per second (stand-in only / with puppets): (197.5, 1662.5)
- puppet drift (walking): None
- sync check (bot runs NPCs): {'at': 451040, 'compared': 83, 'same': 82, 'fewMetres': 0, 'outOfPlace': 1, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': '28633b04272cae44 24.1 m (partner runs it; here positions arriving, not a puppet yet)'}
- perf:   perf    | 201 fps (frames 5.0 ms on average, the slowest 17 ms), the mod 0.27 ms a frame (the slowest 14.8 ms) | in a mission: yes, 8 puppets, their AI skipped 18090 times | pins: 8 NPCs, 677 poses put right (up to 29 deg; by angle <10:0 10-45:677 45-80:0 80-100:0 100+:0), 6673 already right, 0 unusable
- pins (walking): .27 ms a frame (the slowest 2.0 ms) | in a mission: yes, 8 puppets, their AI skipped 18311 times | pins: 8 NPCs, 154 poses put right (up to 27 deg; by angle <10:0 10-45:154 45-80:0 80-100:0 100+:0), 7163 already right, 93 unusable
- pins (bodies turned 90 deg): 7 ms a frame (the slowest 14.3 ms) | in a mission: yes, 8 puppets, their AI skipped 18522 times | pins: 8 NPCs, 6341 poses put right (up to 90 deg; by angle <10:0 10-45:0 45-80:0 80-100:6341 100+:0), 1130 already right, 0 unusable
- sync check (standing): {'at': 451080, 'compared': 83, 'same': 82, 'fewMetres': 1, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': '28633b04272cae44 2.6 m (partner runs it; here positions arriving, not a puppet yet)'}
- hand-over messages: 5
- moved out of sight (the partner's word): m off, m moved: [0.58, 1.4]
- pulled in sight: m off, m moved: [0.24, 1.9]
- dragged (the partner's stream): m off, m moved: [0.17, 1.5]
- pickup: nothing picked up
- multi mod cost per frame ms (max, mean): (0.34, 0.3)
- multi Test bot npcs: NPCs: 83 listed, 0 run by us, 83 puppets, 0 dropped. Last sync check: 83 compared, 83 same, 0 1-5 m, 0 over 5 m, 0 only the host's, 0 only ours. Worst: -
- multi Bot two npcs: NPCs: 76 listed, 4 run by us, 72 puppets, 0 dropped. Last sync check: 76 compared, 76 same, 0 1-5 m, 0 over 5 m, 7 only the host's, 0 only ours. Worst: -
- multi Bot three npcs: NPCs: 83 listed, 0 run by us, 83 puppets, 0 dropped. Last sync check: 83 compared, 83 same, 0 1-5 m, 0 over 5 m, 0 only the host's, 0 only ours. Worst: -

## Notes

- game 3.300.0, installed files from C:\Users\PC\Desktop\HitmanCoop-TestKit\_dist\HitmanCoop-0.15.0
- bot: y the host (puppets here), 0 by us; held paused: no. / [    8.67] Shared NPCs: 83 run by the host (puppets here), 0 by us; held paused: no. / [   48.10] Shared NPCs: 75 run by the host (puppets here), 8 by us; held paused: no. / [   60.66] Shared NPCs: 74 run by the host (puppets here), 9 by us; held paused: no. / [  117.74] Shared NPCs: 83 run by the host (puppets here), 0 by us; held paused: no.
- partnerdown: killed c174e1bfd2f4a861
- partnerdown log:   victim  | Matthew Warren knocked out, as on the partner's screen /   stats   | [1] together | link rtt 6 ms (best 5), ping 6 ms, loss 0.0%, jitter 2 ms, out 665 kbps, in 26 kbps, 0 unacked, 0 held a frame, 0 dropped, 0 came lat
- 2026-12-04 06:38:03.332 +451158.17  DEBUG bodymove| 0 being placed, 3 placed, 0 failed, 1 hops, 0 retries, mode 0
