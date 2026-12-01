# HITMAN Co-op game test, 2026-12-02 02:22

**48 of 50 checks passed.**

| | Check | Seen |
|---|---|---|
| PASS | the mod reports this version | 0.15.0 |
| PASS | it knows the game version | 3.300.0 |
| PASS | the log opens with the build line | 2026-12-02 02:16:17.543 +262652.38  INFO  start   / settings: general.test_control = C:\hit-man\kit\HitmanCoop-TestKit\tools\gametest\results\20261202-021612\coop-cmd.txt, log.level = debug |
| PASS | the log names Windows and the hardware |  |
| PASS | the log names the mod loader | 2026-12-02 02:16:17.542 +262652.38  INFO  start   / mod loader ZHMModSDK.dll v4.2.1.0, dinput8.dll (no version) |
| PASS | every game patch applied | [7.0, 7.0] |
| PASS | log lines carry date, game time, level and category | 2026-12-02 02:16:17.542 +262652.38  INFO  start   / HITMAN Co-op 0.15.0 by Jordan Rodrigues, HitmanCoop build for game 3 |
| PASS | the log is at debug level for testing | {'level': 'DEBUG', 'path': 'C:\\Program Files (x86)\\Steam\\steamapps\\common\\HITMAN 3\\Retail\\mods\\HitmanCoop.log'} |
| PASS | the game starts with its settings file tuned for co-op, and the mod sees it | .543 +262652.38  INFO  start   / game files: thumbs.dat tuned for co-op (the game reconnects to IOI's servers by itself) |
| PASS | the online watch reads the game's online state and Steam |  0 drops / Steam: NOT signed in, borrowed copy (Family Sharing), 0 sign-outs / changes: [262661] trigger flow; [262662] starting to connect; [262663] online consent; [262679] offline;  / account known |
| PASS | hosting gives a join code | ZTWYV8 |
| PASS | the bot joins and syncs | Connected |
| PASS | the game's Instinct colours took the partner colour |  |
| PASS | the log says they are together |  |
| PASS | standing together, every NPC is the host's | puppets 0, client owns 0, 83 npcs, 0 alert, nearest to partner 11.7 m, partner at -26.6 -23.7 0.5, 0 changes, spot -0.5 20.7 3.1 |
| PASS | a health line every 10 s | 2026-12-02 02:19:13.386 +262828.23  INFO  stats   / together / link rtt 5 ms (best 5), ping 5 ms, loss 0.0%, jitter 1 ms, out 621 kbps, in 27 kbps, 0 unacked, 0 held a frame, 0 dropped, 0 came late / npcs 83 listed, 83 ours, 0 puppets, 0 theirs without data / sent 16.0 snapshots/s (88 npcs/s), 185.3 |
| PASS | the sync check ran and found the games agree | {'at': 262833, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''} |
| PASS | NPCs near the bot are handed to it | puppets 8, client owns 8, 83 npcs, 0 alert, nearest to partner 0.1 m, partner at -0.5 20.7 3.1, 0 changes, spot -0.5 20.7 3.1 |
| PASS | they become puppets here once their positions arrive | {'puppets': 8, 'clientOwns': 8, 'guardPuppets': 8, 'skippedThinks': 7396, 'check': {'at': 262833, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''}} |
| PASS | the puppets' AI is skipped (more skipped with puppets than for the stand-in alone) | 208.3/s before, 1760.1/s with 8 puppets |
| PASS | puppets stay where they are put (drift under 0.3 m) | .0 snapshots/s (44 npcs/s), 0.0 poses/s, 0 waiting for a whole one, 0 puppets posed / 0 changed hands, puppets +0 -0 (0 for no data, 0 didn't stay put, 0 hit by our 47) / puppet drift avg 0.00 m, max 0.00 m / playback delay npcs 157 ms, partner 80 ms |
| PASS | the sync check finds them in place (but NPCs the mod flagged as not staying put) | {'at': 262853, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''} |
| PASS | no 'AI isn't being skipped' warning |  ms) / in a mission: yes, 8 puppets, their AI skipped 18747 times / pins: 8 NPCs, 1041 poses put right (up to 36 deg; by angle <10:0 10-45:1041 45-80:0 80-100:0 100+:0), 6897 already right, 0 unusable |
| PASS | pins: puppets are pinned, the engine's world matrix is recognised, few poses unusable (under 10%) | 26 ms a frame (the slowest 2.0 ms) / in a mission: yes, 9 puppets, their AI skipped 18991 times / pins: 9 NPCs, 1181 poses put right (up to 36 deg; by angle <10:0 10-45:1181 45-80:0 80-100:0 100+:0), 6843 already right, 0 unusable |
| **FAIL** | pins: bodies put down turned by 90 degrees are turned back by 80-100 degrees (most corrections) | s a frame (the slowest 14.7 ms) / in a mission: yes, 9 puppets, their AI skipped 20790 times / pins: 9 NPCs, 7429 poses put right (up to 90 deg; by angle <10:0 10-45:1733 45-80:0 80-100:5696 100+:0), 1125 already right, 0 unusable |
| PASS | no crash with the pins |  |
| PASS | NPCs the partner stops sending get their own AI back | 9 -> 0 |
| PASS | the log says why |  |
| PASS | they become puppets again when the positions come back | {'puppets': 9, 'clientOwns': 9, 'guardPuppets': 9, 'skippedThinks': 125700, 'check': {'at': 262893, 'compared': 74, 'same': 74, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 9, 'worst': ''}} |
| PASS | NPCs return to the host when the bot comes back | puppets 0, client owns 0, 83 npcs, 0 alert, nearest to partner 10.4 m, partner at -27.9 -18.8 0.5, 0 changes, spot 1.2 20.7 3.1 |
| PASS | no flipping back and forth (under 12 hand-over messages) | 5 |
| PASS | partnerdown: the partner's kill reaches our game | 2026-12-02 02:20:30.716 +262905.56  DEBUG npc     / client killed c174e1bfd2f4a861: killed here too |
| PASS | partnerdown: the NPC the partner killed lies dead here | 2026-12-02 02:20:37.217 +262912.06  DEBUG body    / Terry Norfolk at (-17.73, -15.36, 0.65), 12.7 m: dead=1 dragged=0 dumped=0 hidden=0 |
| PASS | partnerdown: after the kill both games agree who is down | 2026-12-02 02:20:38.415 +262913.25  DEBUG check   / sync check: 83 NPCs in both games: 83 in the same place, 0 1-5 m apart, 0 over 5 m; 0 only in the partner's game, 0 only in ours, 0 alive in one and down in the other |
| PASS | partnerdown: after the partner's knock-out both games agree who is down | 2026-12-02 02:20:58.414 +262933.25  DEBUG check   / sync check: 83 NPCs in both games: 82 in the same place, 1 1-5 m apart, 0 over 5 m; 0 only in the partner's game, 0 only in ours, 0 alive in one and down in the other. Worst: 1934f5b6b2ca2e21 1.8 m (a body) |
| PASS | partnerdown: no crash |  |
| PASS | a body to move (knocked out, or killed) | 2026-12-02 02:21:11.828 +262946.67  DEBUG body    / Ewan Roberts at (-39.61, 13.64, 0.66), 1.7 m: dead=1 dragged=0 dumped=0 hidden=0 |
| PASS | moved out of sight (the partner's word): it really moved (over 1 m) and lies where it was put (under 0.6 m off) | 2026-12-02 02:21:17.257 +262952.10  INFO  body    / Ewan Roberts lies where the partner left it (0.48 m off, pulled 1.5 m, moved 1.5 m, 0 hops, try 1) |
| PASS | pulled in sight: it really moved (over 1 m) and lies where it was put (under 0.6 m off) | 2026-12-02 02:21:20.063 +262954.90  INFO  body    / Ewan Roberts lies where the partner left it (0.18 m off, pulled 2.1 m, moved 1.9 m, 0 hops, try 1) |
| PASS | dragged (the partner's stream): it really moved (over 0.5 m) and lies where it was put (under 0.6 m off) | 2026-12-02 02:21:25.442 +262960.28  INFO  body    / Ewan Roberts lies where the partner left it (0.17 m off, pulled 1.8 m, moved 1.7 m, 0 hops, try 1) |
| PASS | dragged, it is pulled along |  |
| PASS | no crash through all of it |  |
| PASS | restart: back in the mission and in sync | Connected |
| PASS | no crash on restart |  |
| PASS | the log has the restart |  |
| PASS | the game runs on after 47 picks an item up (SDK issue #362) |  |
| **FAIL** | 47 holds the item | None |
| PASS | still running 3 s after the pickup |  |
| PASS | the game closes cleanly | closed |
| PASS | no crash report |  |

## Measured

- AI thinks skipped per second (stand-in only / with puppets): (208.3, 1760.1)
- puppet drift (walking): [0.0, 0.0]
- sync check (bot runs NPCs): {'at': 262853, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''}
- perf:   perf    | 208 fps (frames 4.8 ms on average, the slowest 18 ms), the mod 0.25 ms a frame (the slowest 15.3 ms) | in a mission: yes, 8 puppets, their AI skipped 18747 times | pins: 8 NPCs, 1041 poses put right (up to 36 deg; by angle <10:0 10-45:1041 45-80:0 80-100:0 100+:0), 6897 already right, 0 unusable
- pins (walking): 26 ms a frame (the slowest 2.0 ms) | in a mission: yes, 9 puppets, their AI skipped 18991 times | pins: 9 NPCs, 1181 poses put right (up to 36 deg; by angle <10:0 10-45:1181 45-80:0 80-100:0 100+:0), 6843 already right, 0 unusable
- pins (bodies turned 90 deg): s a frame (the slowest 14.7 ms) | in a mission: yes, 9 puppets, their AI skipped 20790 times | pins: 9 NPCs, 7429 poses put right (up to 90 deg; by angle <10:0 10-45:1733 45-80:0 80-100:5696 100+:0), 1125 already right, 0 unusable
- sync check (standing): {'at': 262883, 'compared': 83, 'same': 83, 'fewMetres': 0, 'outOfPlace': 0, 'onlyTheirs': 0, 'onlyOurs': 0, 'worst': ''}
- hand-over messages: 5
- moved out of sight (the partner's word): m off, m moved: [0.48, 1.5]
- pulled in sight: m off, m moved: [0.18, 1.9]
- dragged (the partner's stream): m off, m moved: [0.17, 1.7]
- pickup: nothing picked up

## Notes

- game 3.300.0, installed files from C:\hit-man\kit\HitmanCoop-TestKit\_dist\HitmanCoop-0.15.0
- bot: y the host (puppets here), 0 by us; held paused: no. / [    8.66] Shared NPCs: 83 run by the host (puppets here), 0 by us; held paused: no. / [   37.79] Shared NPCs: 75 run by the host (puppets here), 8 by us; held paused: no. / [   61.40] Shared NPCs: 74 run by the host (puppets here), 9 by us; held paused: no. / [   99.08] Shared NPCs: 83 run by the host (puppets here), 0 by us; held paused: no.
- partnerdown: killed c174e1bfd2f4a861
- partnerdown log:   victim  | Jordan Reeves knocked out, as on the partner's screen /   stats   | together | link rtt 6 ms (best 5), ping 5 ms, loss 0.0%, jitter 2 ms, out 640 kbps, in 26 kbps, 0 unacked, 0 held a frame, 0 dropped, 0 came late | 
- 2026-12-02 02:21:27.242 +262962.08  DEBUG bodymove| 0 being placed, 3 placed, 0 failed, 0 hops, 0 retries, mode 0
