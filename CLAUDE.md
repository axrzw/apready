# My Ready AP (was APReady / AP جاهز)

One Windows program that lets a group of friends play an Archipelago multiworld without
fiddly setup. Each player opens the app, picks their game, presses Play. The host presses
one button to generate the seed. UI is Arabic (RTL); talk to the owner in Saudi Arabic.

## Hard rules
- **Death Link is a first-class feature.** Every game that supports it shows the big
  Death Link toggle, default ON. The toggle always wins over anything typed in the
  advanced box (`build_yaml` enforces this; a test covers it). Never remove or hide it.
  A game with no Death Link at all (checked in the apworld AND the mod) keeps the toggle on
  screen, greyed out and locked, with a short note (owner's choice).
- Two levels of options: basic (shown) and advanced (`"advanced": true`, inside the
  collapsible "خيارات متقدمة"), plus a free `key: value` box for any other option.
- Never download, bundle or share game files. Only mods / apworlds / tools from their
  official release pages.
- Only install apworlds from the repos written in the recipes. An .apworld is Python
  code that runs on the player's PC. Don't add "install from any URL".
- Recipes come only from the app itself and from this project's own repo
  (`app/updates.py`, default axrzw/apready@main). Never let users add a recipe or repo URL.
- Friends never see YAML, ports or folder paths unless they open the advanced section.

## The goal (owner, Nov 2026)
"When we feel like playing, we play": from deciding to everyone in-game in under 15 minutes, no prep the day
before, no reports, no files to pass around. Fixes reach everyone as an update, not a new download.
The fast path: host page «جولة سريعة» (names + games, one button: writes everyone's YAML, generates, uploads to
archipelago.gg and opens the room, link copied) -> friends paste the link in «عندك رابط روم؟» and press يلا (the
app reads room_status players, finds their slot by name or asks once, opens their game and presses Play).

## How it works
- `ui/index.html` (one file, no framework): sidebar (المكتبة / الروم / أنا المستضيف, name box, room dot). Library:
  official store art per game (Steam `library_600x900` / `library_hero`, `art_appid` overrides; a drawn tile when
  there's none), search, filters from recipe `length`/`genres`/`beginner`, a "first time?" card and ready-made
  packs (PACKS in the page). Game page: hero art, 3 steps, tips + Death Link fit. Room page: hints first, a quiet
  log, chat, quick commands, status (watcher + MY GAME), trackers, progress, deaths. No emoji anywhere (drawn SVG
  icons; `clean()` strips symbols from recipe/log texts) and no alert()/confirm(): toasts and dialogs. Note: this
  sandbox's tooling turns `\u` escapes typed in commands into literal characters; build backslashes with chr(92).
- `app/server.py`: stdlib HTTP server on 127.0.0.1. Opens the browser to `ui/index.html`.
  No third-party dependencies, so the PyInstaller exe stays small.
- `app/window.py`: the app's own window: Edge (else Chrome/Brave) with `--app=` and its own profile in
  `%APPDATA%/APReady/window`, so it looks like a program (icon, no address bar) and the app quits when
  that window closes (process exit; or no `/api/ping` from the page for 150 s without the window process,
  10 min while it still runs; a clock jump = PC woke from sleep, not silence). One copy at a time
  (`running.json` + `/api/ping`); a second double-click just opens another window. If no such browser
  exists it opens a normal tab.
- `app/install.py`: a downloaded exe run from anywhere copies itself to
  `%LOCALAPPDATA%/Programs/MyReadyAP/MyReadyAP.exe` (no admin), makes "My Ready AP" shortcuts on the
  Desktop and in the Start menu pointing there, starts that copy (PYINSTALLER_RESET_ENVIRONMENT=1) and
  exits. A newer download does the same and first asks a running copy to quit (`/api/quit`, which also
  closes its window), so updating = download + run. The same file run again from Downloads just opens the
  installed copy (sha256 compare) and closes nothing. A copy older than v0.5.1 can't be asked to quit, so
  the new one shows a message box asking to close it. Shortcuts are made once per exe path
  (`shortcuts_for`), so a deleted shortcut stays deleted. Links from the page go through `/api/link` to the player's own browser
  (`/api/open` is the open-folder buttons).
  Version: `app/_version.py` says "dev"; the build writes the release tag there (step "Write version"),
  shown in the page's corner and in `/api/state` + `/api/ping`.
  The exe is built `--noconsole --icon app/icon.ico`; startup errors show a message box and
  `%APPDATA%/APReady/error.log`. Icon: `python -m tools.make_icon` (needs Pillow, dev only).
- `app/recipes.py`: loads `recipes/*.json`, adds common advanced options, builds the YAML.
- `app/runner.py`: runs recipe steps in a background thread. The UI polls `/api/task/<id>`.
  Each step must be safe to run again (idempotent).
- `app/steam.py`: finds Steam libraries from the registry and libraryfolders.vdf, and a game
  folder from its appid. Steam Family games are found the same way.
- `app/updates.py`: at start, syncs `recipes/*.json` from the project repo into
  `%APPDATA%/APReady/recipes_remote` (GitHub contents API + sha index). Each file is validated;
  one the app can't read (bad id, unknown step type) is skipped and the shipped one kept.
  Offline = nothing changes. The sync runs after the window opens, so the server bumps `RECIPES_REV` when
  the recipes really changed; `/api/ping` carries it and the page redraws the list and the open game by
  itself (before v0.6.3 the new options only showed after reopening). The notice lists only games that
  are really new or changed compared with what was loaded (a first sync re-downloads all of them).
- `tools/new_recipe.py` (dev tool, not in the exe): `--sheet "Game"` or `--repo o/r` writes a
  recipe draft: reads the apworld with `ast` (never imports it) for game name, options, the
  Death Link key and whether `true` is a valid value, client components; classifies mod zips;
  Steam appid from store search; prints the TODO list a human must check.
- `app/roomfeed.py`: the 📡 tab. The log drops server chatter (Join/Part/TagsChanged/Tutorial); the page's default filter
  «⭐ المهم» and it doesn't redraw while the reader is scrolled down (a «⬆ N رسائل جديدة» button). A read-only Archipelago client (tags TextOnly + DeathLink, items
  handling 0) on the player's own slot, with a stdlib WebSocket (wss, then ws). It never plays,
  sends checks or sends deaths; it shows every PrintJSON (items sent/received, hints, goals) and
  every DeathLink bounce, counts deaths per player, and shows progress: everyone's from the
  archipelago.gg tracker API (static_tracker totals + tracker checks/status), else only your own
  (Connected / RoomUpdate). Started by Play or by the tab. `parse_room` takes the archipelago.gg
  room link: it opens the room page (wakes it) and reads the port from /api/room_status.
- `app/dlproxy.py`: free deaths for every Death Link game. Each recipe with live Death Link gets the app-only
  option `free_deaths` (0-25, inside the Death Link box; not for Cuphead, whose mod has
  `deathlink_grace_count`: `"free_deaths_native": true`). With it above 0 and Death Link on, Play starts a
  local WebSocket relay (127.0.0.1:47281, else a free port) and gives the game that address instead of the
  room's ({host}/{port}/{address}). It passes everything through byte for byte except the game's own
  DeathLink Bounces: with N free deaths only every (N+1)th is sent. Deaths sent to the player are never
  touched. 0 = no relay, the game connects straight to the room. TLS attempts are closed so clients fall
  back to ws. The app stays alive (no window) after the window closes while a game is connected through the relay, for
  30 min after Play or after the game left (Terraria connects only when a world loads; v1.3.4 quit before that), and while
  the recipe's `exe` process runs (`dlproxy.busy`).
  The bar under the tabs shows the address to type (games where the player types it: Brotato, Buckshot,
  Content Warning, Cult of the Lamb, Elden Ring, Lethal Company, R.E.P.O., Sekiro, Stardew; Stardew and
  Sekiro also remember it), whether a game is connected through the relay, and a warning when a death
  of mine reached the room without passing the relay (`dlproxy.status`: the game is connected straight
  to the room, so free deaths can't work). The upstream socket has no read timeout (was 15 s: a quiet
  room dropped the game). CI `relay-check.yml` runs the real Archipelago.MultiClient.Net 6.7.1 through it.
- Death counter: the bar under the tabs (from `/api/ping`) shows everyone's deaths: Death Link messages
  heard in the room, and real totals My Ready AP apps share with a Bounce tagged `MyReadyAP`
  ({"kind": "deaths", "source", "deaths"}; "deaths?" asks the others). Shown = max of both per player;
  a remote app can't set my own number. Kept per seed in `%APPDATA%/APReady/deaths.json` (last 20).
- Progress: everyone from the archipelago.gg tracker (every slot in static_tracker totals, also players with no checks
  yet), mine merged live from Connected/RoomUpdate; `progress_why` (no_link/loading/error) tells the page why it
  only has my numbers. Each RoomFeed has an `id`: Play on another room = a new feed whose events restart at 0, the
  page resets its log when the id changes (before, it kept asking for old numbers and showed nothing).
- My game connected? `roomfeed` follows the server's Join/Part PrintJSON for my slot (a game's Part says "has left
  the game", the watcher's "stopped viewing"): `game_link` {state unknown|playing|lost, since}. Lost = red banner,
  sound, blinking title, Windows notification. Hints and items carry item/location/sender/receiver so the page
  says them in Arabic; CommandResult -> kind "cmd". `/api/say`: chat + SAFE_COMMANDS (!hint, !missing, !status...).
- Host upload (`host.upload_and_open_room`): POST the seed zip to archipelago.gg/uploads (302 /seed/<id>), then
  GET /new_room/<id> with the same session cookie (302 /room/<id>), like the website's buttons; on any refusal it
  falls back to opening the upload page. `explain_failure` names the friend whose file broke generation.
- `/api/join` {room}: finds my slot and game in the room (room_status players); `/api/host/quick` writes YAMLs.
- «متصلة ومخلوطة»: roomfeed counts my checks after my game joins (`game_link.checks`; checks also reveal a game
  that connected before the watcher). 8 min connected with 0 checks -> warning (the "connected but not
  randomized" Cuphead case). «وش خرب؟» (`/api/report`): one text for Discord, password masked.
- «إنهاء الجلسة» (room page head, shown while watching; `/api/session/end`): stops the watcher and the free-deaths relay
  (a game connected through it drops; the dialog says so), clears the room/password boxes and the log. The game stays open.
- App updates (`updates.check_app_update`, exe only): the latest release of DEFAULT_REPO (never a setting),
  newer semver, real MZ exe, downloaded to %APPDATA%/APReady/update; the sidebar offers «حدّث الحين», which
  starts that exe (install.relocate closes this copy and installs it). Recipes keep updating without that.
- `app/groupcheck.py`: the host page's "فحص المجموعة" from the players' YAMLs (name, game, Death Link): a harsh
  Death Link game (`dl_fit` 1) next to others, short next to long, two Minecraft files, no recipe; co-op lobbies.
- `app/stores.py`: where the game is: a folder the player picked (`game_dirs`, checked with recipe `exe`), Steam,
  "standalone" (a copy with no launcher: itch.io, Humble, the developer's site, GOG; the player picks its folder, GOG
  installs are also found in the registry), Epic (launcher manifests) for recipes with `stores`. Owner: nobody uses
  GOG as a launcher, so the page talks about «نسخة بدون لانشر». Not found -> the task asks to install it or
  pick the folder (PowerShell folder picker). Launch: Epic via its launcher link, GOG/folder via `exe`.
- Hints (الروم page card): the feed reads the room's hint storage `_read_hints_<team>_<slot>` (Get + SetNotify):
  «أغراضك وين» and «لازم تجيبها للشباب», found ones struck through; `/api/hint` sends `!hint <item>`
  (suggestions from `/api/hint_items`, my game's item names); points from Connected/RoomUpdate, cost =
  hint_cost % of my locations.
- «مستوى التحدي» (Dec 2026, owner): first question of every game with a `pool`: relaxed / normal / comfy («تحدي مريح»:
  harder game, key items in your own world) / challenge (key items at the friends', lots of traps). A level is a
  `preset` the page applies once (progression_balancing, mrap_traps, free_deaths, mrap_key_where + recipe `levels`
  {level: {option: value}}: the game's own knobs); the player can change anything after. Advanced: «وين أغراضك المهمة»
  random / local / friends and four item pickers from the pool (`pick`: datalist + chips): «تبدأ فيها» start_inventory,
  «خلها في عالمك» local_items, «خلها عند الشباب» non_local_items (max 15 from the level), «أبي أعرف مكانها» start_hints.
  `recipes.apply_challenge`: relaxed/comfy hint 3/1 key items, relaxed starts with the first curated `key_items` (every
  game with real gates, Dec 2026: region keys, level unlocks, movement first; key_items[0] must be a safe first key, never a
  goal or count item; none for card/song/roguelite-stat games like Balatro, osu!, StS, PlateUp); lists add up with the game's own (ER own_keys, start_mode easy), local wins over non-local.
  `levels` exist for 41 games (difficulty / amnesty / logic knobs, every value checked with clean_value; relaxed and
  challenge generated with the real apworlds). The host's «جولة سريعة» has a level per player (`level_choices`).
  «فحص المجموعة» names a player whose key items wait at the others (`friends_items` = non_local_items count), warns in a
  2-player room or next to a short game; a FillError is explained as «مستوى التحدي» / pickers in a small room.
- Hint cards (Dec 2026, owner): rows «عند / المنطقة / المكان / يعني» instead of one mixed Arabic+English sentence;
  «انسخ المكان» copies only the English place text, «وينه؟» searches it with the game's name. `app/places.py`: recipe
  `places` {areas: {abbr: area}, spots: {"AREA/X": landmark}} (Sekiro, DS3, Elden Ring from its en_region_guide, DSR)
  spells out "AC: ..." prefixes and inner landmark abbreviations; `gloss` gives a short Arabic meaning of the usual words
  (boss drop, chest, scarab, illusory wall, directions). Hint rows and log events carry `place`; the log names the area.
- «تشيكاتك / تشيكاته» (Dec 2026, owner): a small button on every player's progress row opens a panel (`/api/player?name=`,
  `roomfeed.player_view`): their game's pool items (progression + useful from the recipe) blurred while still out in the
  world and clear white once received (sent by anyone or found by themselves; counted items show k/c), plus their checked
  locations by area. Data: archipelago.gg tracker API (`player_items_received`, `player_checks_done`, needs the room link)
  merged with the ItemSend lines this watcher heard (`seen_items`), so it works a bit without the link too.
- Council ideas the owner picked (Dec 2026): «ليش أنا عالق؟» (hints card, `/api/stuck`, `roomfeed.stuck_help`): game not
  connected -> say so; an open hint for my important item -> who/area/place rows; else `!hint` the first recipe key item /
  one-of-a-kind progression item I don't have (when points allow), else how many points are missing. The sentence is Arabic
  only; English names go in rows like the hint cards (owner: never mix them in one line). «وزّع أغراضه» (player panel,
  `/api/release_for`, `roomfeed.release_for`): signs in for a moment as that friend's slot (TextOnly) and says `!release`, so
  a friend who left for the night doesn't keep everyone's keys; the room's release mode from «إعدادات الروم» must allow it.
  Every slot's Join/Part is followed (`links`) so the panel says when he left; Release lines mark `released`. Team bar on top
  of التقدّم («الفريق: نخلص لما يخلص آخر واحد»). Important items read «فلان أنقذك، عطاك …» / «أنقذت فلان، عطيته …» (toast
  + log; owner's wording, not «فكك»).
- Trackers (📡 tab): archipelago.gg's pages (`/tracker/<id>/<team>/<slot>` and `/tracker/<id>`; needs the
  room link so the tracker id is known) for every game, and `app/maptracker.py` for recipes with
  `map_tracker` {uid, variant, variant_if?, download}: PopTracker (black-sliver, portable, in
  %APPDATA%/APReady/tools/poptracker) + the pack, opened with --load-pack/--pack-variant/--ap-host/--ap-slot
  so it connects by itself. Packs (vetted: AP packs for the same mod; releases or tag zips of the pack's
  own repo): Hitman (BenDipp), TUNIC (SapphireSapphic), Terraria (SerpentAI), Cuphead (TheArcticFox42,
  var_dlc with use_dlc), Balatro (graygooglitch), RE2R/RE3R (TheRealSolidusSnake), Sekiro (vonTungsten).
  Content Warning's pack sits in a subfolder (not loadable as a tag zip); Stardew's is 2023 DEV; Brotato's
  has no versions. CI `map-check.yml` starts PopTracker with the app's arguments on Windows.
- `app/host.py`: installs the apworld for every game in `%APPDATA%/APReady/players`, copies
  the YAMLs to `Archipelago/Players`, runs ArchipelagoGenerate, and opens
  archipelago.gg/uploads. Most of these games are unofficial, so the website can't
  generate the seed itself. Local generation followed by an upload is the supported path.

## Recipe format (recipes/<id>.json)
```
id, name, name_ar, game (exact Archipelago game name), steam_appid, verified, notes_ar, sources[]
                 (the UI shows `name`: the game's own official name, owner's choice; name_ar is not shown)
guide_ar[]       short numbered steps shown under the game ("📖 كيف أشغّلها"): what the player does
                 after pressing Play (in-game menus, Steam settings). Every recipe needs one (test).
checks_ar        what counts as a check in this game and how it is sent ("🎯" section). Required (test).
avoid_ar[]       warnings: what to avoid (switching saves, worlds, teleports...). Required (test).
                 Death Link sub-settings are normal options with `"deathlink": true`: shown inside the
                 Death Link box only while it is on (Cuphead deaths-before-sending, BO3/PEAK triggers...).
death_link_key   (default "death_link"; null if the apworld has no Death Link option)
death_link_in_mod  true when the apworld has no option but the mod has Death Link itself
                 (TUNIC, Buckshot Roulette): the toggle stays live, connect steps use
                 {death_link} / {death_link_ar}. null key without this = toggle greyed out.
options[]        {key, label_ar, help_ar, default, choices?|min/max, advanced?}
                 app_only: a question for the player, never written to the YAML; if_off / if_on {key: value}:
                 written when that option is off / on (lists add up, also with the advanced box; a dict value is
                 written as a flow mapping, e.g. random_enemy_preset). Writing exclude_locations replaces the
                 apworld's default list, so repeat its defaults (Sekiro: Hidden, Headless; DS3: 5 groups). RE4R: "I own
                 Treasure Map: Expansion" off -> exclude_locations ["T.DLC"] (its 36 checks get filler).
                 A choice can carry `yaml` {apworld option: value}: written as is when picked (enemy shuffle modes).
                 A choice can carry `sets` {key: value}: picking it switches that option too (in the page
                 and in `effective_options`; Terraria's Calamity goals set calamity: true).
traps{}          «الأفخاخ» (none/some/lots, app-only, default some) + «أنواع الأفخاخ» (advanced multi), made by
                 `recipes.trap_options` and written by `apply_traps` (before the advanced box, which still wins):
                 {"amount": {level: {option: value}}, "types": [{value, label_ar, set {option: v | {"some","lots"}},
                 off {option: v}, default}], "types_key": option for OptionSet/List traps}; "a.b" = key b in dict
                 option a (Witness trap_weights). No type picked = no traps. 24 games; every key checked in its apworld.
not_equal [[a, b]] options the apworld refuses to see equal (Hitman goal/starting level): `a` moves.
fix_if [{"if": {key: [values]}, "set": {...}}] combinations the apworld refuses (DST boss goal + no caves).
build_yaml cleans every value (`clean_value`): numbers into min/max (empty = default), choices from the
list, multi lists only known values. Option names/values were checked against each apworld's source with
an ast reader (no import); RE3R 0.2.99 accepts only difficulty standard (fixed_options).
fixed_options{}  always written
apworld[]        steps the HOST needs (apworld install)
install[]        one-time steps on the player's PC
connect[]        per-session steps before launch (write configs with {slot} {host} {port})
launch[]         start the game / client
```
Step types: `github_release` (repo, asset glob or "__source__", to, extract,
strip_top_folder, pick = glob of one file inside the zip to copy flat, check = path that
proves it's installed, tag, prerelease, tag_prefix = only releases whose tag starts with it), `workshop` (workshop_id; done by itself once Steam
has downloaded it), `manual` (id, text_ar, url, every_time, done_if_exists = path/glob that
means it's already done, open_exe = launcher to open for the player,
open_folder = folder to show instead of printing its path), `copy`, `write_file`
(merge = keep the other keys of an existing JSON, ints = keys to write as numbers),
`save_slot_json` (dir, slots, file / game_file with {n}, values, ints: Cuphead keeps
Archipelago per save slot; a new YAML marks a new game, so Play enables a slot that has no game
save and is not enabled yet, and later Plays only update address/port of that slot; never
touches a played slot; sets {save_slot} for the launch hint), `thunderstore` (packages: ["Namespace-Name"] or "Namespace-Name-1.2.3" to pin; installs them and every dependency
from each package's manifest.json into the game the way r2modman does; `loader: "rom"` = Hell2Modding/ReturnOfModding
layout (Hades II): d3d12.dll in Ship/, mods in Ship/ReturnOfModding/plugins/<Ns-Name> + plugins_data/<Ns-Name>), `json_list_add` (path, items), `json_list_remove` (path, items), `github_file` (repo, path, branch, to, rename (installed file name; an apworld's name is its module name, so own ports with versioned release names install as `<module>.apworld`: before Dec 2026 p3r/gd/tboir/osu never loaded on a host, "No module named worlds.p3r-0"; test_apworld_names), extract,
check: a raw file the author ships in the repo), `ini_set` (path, section, values, quote: true for
MelonPreferences TOML, false for BepInEx .cfg), `open_url`, `steam_launch`, `run` (exe may be a glob,
optional_args only added when the value isn't empty; an .msi runs through `msiexec /i`; `after_process` = exe name: start it in the background once
that game process runs, for tools that attach to the game (The Witness randomizer); `wait`: block until it exits),
`apworld_builtin`, `room_file` (to, ext: my own file from the archipelago.gg room page, the row's /dl_patch link found by
my name, downloaded on every Play with archipelago.json `server` set to {address}, so the relay and a new port work;
later steps use `{room_file}`; needs the room link, offline = the last copy)), `minecraft_server` (path, name, ip: adds a server to Minecraft's servers.dat once), `host_yaml` (path, section, values,
forward_slashes: keys under one section of Archipelago's host.yaml, rest kept; Hades: hades_options.styx_scribe_path). `copy` takes `missing_ar` (the message when the game's own file, e.g. DOOM.WAD, isn't there).
Any step can have `skip_if_exists` (path/glob): if it exists the step is skipped (one-time installers).
Any step can have `when` {option: value}: it runs only if the player's choice matches (Terraria installs
and enables Calamity only with calamity on; `json_list_remove` turns it off otherwise). Setup uses the
choices on the page; Play uses the last YAML (what the host generated with).
`write_file` with `merge` merges nested JSON objects too.
Asset globs must match exactly one file of the release (a test rejects bare `*.zip`).
Clients inside an apworld (Archipelago Launcher components) are opened with
`ArchipelagoLauncher.exe "<Component>" -- --connect {address} --name {slot}`. Players get the
apworld too, because the setup and play buttons also run the `apworld` phase.
Placeholders: `{steam} {sourcemods} {game_dir} {ap_dir} {custom_worlds} {tools} {documents} {appdata}
{locallow} {localappdata} {workshop} (this game's Workshop content folder) {slot} {host} {port} {address} {password}
{has_password} (1/0) {death_link} (true/false) {death_link_ar} {slot_hex}` (the name as UTF-8 hex: APDOOM's
-applayerhex, so any letters survive the command line). `write_file` also takes
`bools` (keys to write as JSON true/false).

## Status (Nov 2026)
77 recipes, all `"verified": false`: nobody has played them on a real PC yet. `steam_appid` may be null
(Minecraft: Java edition, the card says «مو من ستيم»). The Nov 2026
work (PR #1, branch `claude/claude-md-recipes-review-j78ner`) did:
- Checked every recipe against its sources and the real release files: repo, asset globs,
  exact `game` string, option keys/values (from Options.py), Death Link key and type.
- Ran every recipe end to end on a fake Steam layout with the real downloads (GitHub and
  Thunderstore), twice (the second run downloads and asks nothing). Keep doing this for new
  recipes: see the dry-run approach in the commit history.
- Automated connect wherever the mod reads host/slot from a file. Still manual, and why:
  Sekiro
  connect (.NET user settings under a hashed path), RE4R per-seed patch (only the Wizard can),
  the non-RTX Steam beta for RE2/3/7, the one-time install button in the RE4R / Village / RE9
  launchers, typing the room in-game for games whose mod saves nothing (Buckshot, Brotato,
  R.E.P.O., Lethal Company, Content Warning, Cult of the Lamb, Valheim, Stardew first farm).

What to do next, in this order:
1. On Windows run `python -m app` and test Terraria end to end (official and simplest), then
   the others. Set `"verified": true` once someone has actually played a game with it.
2. Recipe updates need the repo to be readable without login: either make axrzw/apready
   public, or move recipes to a public recipes-only repo and change `DEFAULT_REPO` in
   `app/updates.py`. Until then friends only get the recipes inside their exe.
3. Build the first exe with the updater (`build.bat` or a `v*` tag) and give it to friends once.
4. New games: `python -m tools.new_recipe --sheet "<name>"`, then do its TODO list.

Notes kept from the review:
- Hitman: stock apworld from BenDipp/Archipelago (`hitman_woa.apworld`); launcher component
  "HITMAN World of Assassination Client" confirmed.
- Sekiro: apworld from yenix4/ArchipelagoSekiro, client `randomizerAP_windows_*.zip`
  extracted into the game folder. Game 1.06 + offline. Its `death_link` is a Choice with
  `alias_true` = full_death, so `true` works.
- Elden Ring: thefifthmatt/SoulsRandomizers, pinned tag eldenring-ap-0.2.0 (Dec 2026: was 0.1.4; every recipe option/choice generates on 0.2.0, same `randomizer/EldenRingArchipelagoRandomizer.exe` path, now self-contained with me3; hand-made YAMLs: `dlc_start` became true/false) (the repo also releases other
  randomizers; a pin keeps host and players on one version and works on old exes), game "EldenRing"
  (the Nexus 10334 mod by 4laric is a different implementation and its GitHub repo is private).
  `death_link_amnesty` and `boss_scaling_percent` exist but are marked "unsupported, till after first
  release" in options.py (v0.1.4), so the recipe leaves them out. Per-seed steps happen in its own app.
  Add-ons are plain basic switches «عندي إضافة ...», off by default (owner's choice): enable_dlc
  (Shadow of the Erdtree) and enable_tp_dlc (Tarnished Edition / Tarnished Pack, 28 locations).
- RE7 (Dec 2026): 0.5.0 world + client data have 15 locations in nonexistent regions and lose the Captain's Cabin
  Locker Key (ElGrenier/RE7_AP_World#7). Until upstream releases #8/#5, the recipe installs `ports/re7` (fixed world as
  residentevil7biohazard.apworld + the client's items.json/locations.json over the official 0.5.0 client, `always`). README there.
- RE4R: the Wizard wants Separate Ways and Treasure Map: Expansion. Separate Ways stays required
  (other players' items use its model). Treasure Map only adds 36 treasure checks (location group
  "T.DLC" in the apworld); without it the app excludes them and the player presses "Patch Anyway".
- Terraria + Calamity: the core apworld has `calamity` and Calamity goals (Rules.dsv flags them); the
  Seldom client supports CalamityMod (weakReferences). Workshop 2824688072 (CalamityMod) needs
  2824688266 (CalamityModMusic). The Seldom mod (Workshop 2.1) broke on Calamity 2.2.x (renamed items/NPC/config);
  fixed in `ports/terraria-calamity` (MIT fork, 2.2.2 now = Seldom `stable` 2.2 + upstream PR #25; 2.1.x was on `main` and needed slot_data `randomize_npcs` the core world never sends; README there; its "not connected" message says why), built by CI `terraria-calamity.yml` and
  installed into Mods/ only with Calamity on (tModLoader loads the newest version of a mod). Stardew's `mods` (SVE and ~25 more) is not added yet: those mods are
  on Nexus, so they'd need a manual download step.
- Cuphead DLC: `use_dlc` (switch «عندي إضافة The Delicious Last Course», off by default) and `mode` (goal;
  the dlc_* goals `sets` use_dlc, else the apworld picks a random base mode). Advanced: `dlc_chalice`,
  `dlc_kingsleap`. Field names = option names (the apworld's own test enforces it).
- Short games (Nov 2026): A Short Hike (BrandenEK: modding tools are a raw file in AShortHike.ModdingTools,
  step `github_file`; ModdingAPI/Randomizer/MapTracker releases into Modding/; no Death Link), Risk of Rain 2
  (Thunderstore Sneaki-Archipelago; connect fills BepInEx/config/com.Ijwu.Archipelago.cfg), Muse Dash
  (MelonLoader v0.7.0 per the official guide + DeamonHunter mod; connect writes UserData/ArchSaves/LastLogin.txt).
- Stardew: core apworld is world 7.4.x, so the mod glob is pinned to `StardewArchipelago.7.*.zip`.
- RE Village releases are on Snokay/Archipelago-RE-Village (the LiterallyMetaphorical copy has none).

### Death Link per game (owner decided, Nov 2026)
- Cuphead: the apworld's option is `deathlink` (no underscore), and its slot data sends
  `deathlink` = 0 unless that option is on, so the mod never enables Death Link. The recipe
  wrote `death_link`, so the owner's test (Nov 2026) sent no death. Fixed:
  `"death_link_key": "deathlink"`. Death Link in Cuphead only works inside levels.
  The same test showed the owner never enabled Archipelago on a save slot (C+Z menu), so the
  game ran unrandomized; the app now does that itself (`save_slot_json`).
- Hitman (docs: "Deathlink is not supported") and Valheim (no option, nothing in the mod
  DLL): `death_link_key: null`, toggle greyed out.
- TUNIC: no apworld option, but the mod has `DeathLinkEnabled` in Settings.json; the connect
  step writes it from the toggle. Buckshot Roulette: the mod has a DeathLink checkbox in its
  connect window (not saved anywhere), so the hint tells the player how to set it.
- Slay the Spire (`slay_the_spire`, Dec 2026): its `death_link` is a Range 0-100 (% of health lost), so `true` fails.
  Owner: the player picks, default half. Recipe field `death_link_on_from` names an app_only number option
  (`death_link_percent`, 1-100, default 50, inside the Death Link box): `recipes.death_link_value` writes it when the
  toggle is on and 0 when off (the toggle still wins over the advanced box); `host._dl_on` reads a number > 0 as on.
  The world left core AP: cjmang/StS-AP-World 2.3.5 `spire.apworld` + Workshop ModTheSpire, BaseMod, Archipelago
  (3488453081); Play With Mods, connect typed in the game's Archipelago menu. Base 4 characters only (Downfall not
  added). `min_app` "1.3.0": a recipe field `validate` refuses on an older exe (an older app would write `true`).

### Famous games added (Nov 2026, owner: "famous, longer games, and Minecraft")
Checked with CI because github.com is closed to this sandbox: `.github/workflows/release-info.yml` lists the
releases of the repos in `.github/release-repos.txt` and what is inside the files in `.github/release-assets.txt`
(`FILE:<path>` prints one file, e.g. an apworld's Options.py). `tools/dry_run.py` (+ `dry-run.yml`, ids in
`.github/dry-run.txt`, empty = all) runs recipes end to end with the real downloads twice and checks every map
pack's uid/variant against its manifest.json. Options were checked against the core worlds' source (ast).
- DOOM 1993 / DOOM II (both Steam 2280, base/DOOM.WAD, base/DOOM2.WAD) and Heretic (3286930, base/HERETIC.WAD):
  Daivuk/apdoom 1.2.0 (`LEGACY-APDOOM-*-Win32.zip`, the core worlds need 1.2.0), WAD copied next to it, started
  with `-game doom|doom2|heretic -apserver {address} -applayerhex {slot_hex}`: no typing at all.
- Hollow Knight: what Lumafly does, as github_release steps from hk-modding/modlinks: Modding API into Managed,
  Vasi, MenuChanger, ItemChanger, Benchwarp, QoL, Archipelago into Managed/Mods/<Name>. Connect writes
  LocalLow/Team Cherry/Hollow Knight/ArchipelagoMod.GlobalSettings.json (file = mod TYPE name). Its options are
  class names: `Goal`, `WhitePalace`, Death Link key `DeathLink`.
- Celeste (Open World): Everest stable `main.zip` + MiniInstaller-win64.exe (both skipped once everest-lib exists),
  mod zip into Mods/, connect writes Saves/modsettings-Archipelago Open World.celeste (Address/SlotName/Password;
  file name from Everest's Metadata.Name, not tested in game). Native `death_link_amnesty` (1-30).
- Subnautica: Berserker66 zip (has BepInEx) into the game; connect writes SNAppData/SavedGames/
  archipelago_last_connection.json (the mod's "last connection"; path from the mod source, not tested in game).
- The Witness: randomizer exe in tools, started by `after_process` witness64_d3d11.exe (it attaches at start-up and
  does not read the address from a file: the player types it). Native `death_link_amnesty` 0-5.
- A Hat in Time: Steam beta tcplink + workshop 3026842601 + developer console (manual once), "A Hat in Time Client"
  with --connect. Native `death_link_amnesty`. DLC goals `sets` EnableDLC1/EnableDLC2/EnableDeathWish.
- Dark Souls III: nex3 client v3.0.x (core world wants static randomizer >=3.0.0-beta.24 <3.1.0; fswap's newer
  clients are for their own apworld). DS3Randomizer.exe runs with `wait` (once per room), then launchmod bat.
- Inscryption, Bomb Rush Cyberfunk: Thunderstore packages (deps included). Noita: zip into mods/archipelago, the
  player allows unsafe mods and types the room in Mod Settings. Blasphemous: BrandenEK modding tools (raw
  win64.zip) + 9 mods from BlasphemousMods.json deps; Boots of Pleading / Double Jump only `when` their option.
  Timespinner: TsRandomizer into the game folder, started instead of the game.
- Minecraft: qixils/NeoForgeAP minecraft.apworld into custom_worlds (host and players); Play downloads the player's
  .apmc (`room_file`) and opens "Minecraft Client" with it (`-- <file>`: the client's positional apmc_file starts the
  server by itself, same world folder per seed+slot; it still asks the Mojang EULA once, the player says yes).
  Started through `{tools}/start_minecraft_client.cmd` (write_file): the client imports kivy before kvui.py sets
  KIVY_DATA_DIR, so from the command line it crashed with no window (`library.zip\kivy\data\style.kv`, owner Dec 2026).
  The same .cmd opens Minecraft Launcher (Store/Xbox package Microsoft.4297127D64EC6_8wekyb3d8bbwe via shell:AppsFolder,
  else the old MinecraftLauncher.exe); step `minecraft_server` (app/nbt.py) puts «My Ready AP» 127.0.0.1 first in
  %APPDATA%/.minecraft/servers.dat (other servers kept, once). The launcher takes no orders: the player presses Play + joins. Join
  localhost from Minecraft Java (Add Server once), /start. One slot per Minecraft world.
- Map trackers added: DOOM 1993 (Ozone31), The Witness (NewSoupVi), Noita (ScipioWright), A Hat in Time
  (Mysteryem), DS3 (TVV1GK).
- Not added: Mafia: The Old Country (no Archipelago support anywhere, Nov 2026); Overcooked! 2 (`deathlink` is a
  Choice, needs the per-recipe "on" value like Slay the Spire, plus an installer .bat); The Messenger (Courier
  install via the AP launcher); Raft (RML); Satisfactory (its mod manager); Factorio (separate copy + server).

### Known problems found in the mods' issues (Nov 2026, CI `issues-scan.yml` -> artifact report)
- Balatro: BalatroAP 0.1.9f breaks on Steamodded 26.x (BalatroAP #139/#144/#138: crash at deck select, stakes
  don't unlock): smods pinned to tag 1.0.0-beta-1814a with `clean` (github_release `clean`: wipe the mod's own
  folder before extracting, so a pinned older version doesn't sit on top of newer files).
- Enemy shuffle (owner: "keep it, bosses may change, but what they give stays"): Sekiro and DS3 have an app_only
  choice «خلط الأعداء» off / safe (bosses stay) / bosses (default), whose choices carry `yaml` {option: value}.
  The static randomizer moves a boss's defeat flag to its replacement (EnemyRandomizer.cs DefeatFlag), so the
  replacement gives the same reward and story progress. "bosses" protects what was reported: Sekiro DontRandomize
  Great Shinobi Owl; Owl (Father); Sword Saint Isshin; Isshin Ashina; Genichiro Ashina (Tutorial) (client #1: Owl
  replaced by Isshin = softlock; final bosses = goal) and RemoveSource Shichimen Warrior; Headless; Mist Noble
  (client #2); Folding Screen Monkey; Divine Dragon and Old Dragons. DS3 DontRandomize Lords of Cinder (goal);
  the apworld places Yhorm itself and its logic follows the Storm Ruler. Names checked in SoulsRandomizers
  dist(s)/Base/enemy.txt. fixed_options writes the shuffle off, so an older app (no choice `yaml`) never gets
  the apworld's default (on).
- Skipping bosses (owner, Nov 2026): a story boss can't be removed, but optional ones can be made worthless.
  Sekiro «تجاهل الـ Headless والـ Shichimen» (app_only, on): exclude_locations Headless group + the three
  Shichimen Warriors' drops and arena items; off = only Hidden. DS3 «الزعماء الاختيارية الصعبة ما يلزمونك» (on): Champion Gundyr, Nameless
  King, Friede, Demon Prince, Midir, Gael drops excluded (DLC names are fine without DLC: exclusion_rules skips
  valid names that aren't in the world).
- Blasphemous (#38): a room that slept comes back on a new port; the mod keeps the old one in its save.
  The app's room watcher now follows the room link to the new port after 2 failed reconnects (`room_id`,
  `_follow_room`), and moves the free-deaths relay there too.
- After Play the app watches the game's BepInEx/MelonLoader log (`watch_mod_load`): not written within 3 minutes
  = the game started without the mod (usually an antivirus) -> red banner with the fix. Room refusal codes
  (InvalidSlot/InvalidGame/IncompatibleVersion/InvalidPassword) are explained in Arabic.

### Room rules, free hints, commands (owner, Dec 2026, after the first real night)
First real session (2 friends, Elden Ring): stuck in Limgrave (region-lock items nowhere), "!release does nothing"
(Archipelago's default release/collect "auto" = only after your goal; the refusal was English in the log), alert
sounds too loud. Fixed:
- Sounds: `beep()` peak ~0.06 x (vol/100)^1.5, default 25% (`mrap.vol` in localStorage, sidebar slider), at most
  one sound per 4 s, Windows notifications silent.
- Host page «إعدادات الروم» (`host.ROOM_RULES`, settings `room_rules`, `/api/host/rules`): hint_cost (5%, AP's
  default 10), location_check_points, open_commands (release/collect "auto-enabled", remaining "enabled"), free
  hint numbers. `host.write_server_options` writes them into Archipelago's host.yaml `server_options` before
  Generate; the seed carries them and archipelago.gg runs the room with them (customserver `_load(..., True)`).
- `/api/say`: every command goes through except `!admin` (BLOCKED_COMMANDS); the page says the room's English
  refusals in Arabic (`CMD_AR`) and warns when a command gets no answer in 9 s (`waitReply`).
- Free hints (`roomfeed.FREE_RULES` start 2, per_boss 1, per_progress 5, stuck_minutes 12): each app scouts its own
  slot's locations (flags), then hints important unfound ones with LocationScouts create_as_hint=2 (no points,
  allowed for any client). Rules in data storage `MyReadyAP_rules_<team>` (first app: operation default; the
  host's app, for rooms in settings `hosted_rooms`: replace); given count in `MyReadyAP_free_<team>_<slot>` (add),
  so restarts give nothing twice. Bosses = checked location names matching `BOSS_RE`; stuck = game playing and no
  new check for stuck_minutes (`_stuck_tick` on every snapshot).
- Elden Ring: «البداية» easy (default: start_inventory Weeping Lock, important_at_priority_early 3, night_bosses
  always_on) / open (4 locks) / normal; «مفاتيح مناطقك في عالمك» (default on): local_items = the 13 base region
  locks + both Dectus halves, so two ER players don't wait on each other. The apworld already excludes "Dungeon"
  (default exclude_locations), so key items are at overworld bosses, churches, map pillars, seedtrees.
- Elden Ring full options (Dec 2026, owner: "add all of section one"): 69 options, all the ones the 0.2.0 randomizer really
  reads (`ExternalItemPreset.MakeEldenRingOptions`), in foldable sections (`group_ar`). «نوع الجولة» (`run_type`, presets):
  short (Godrick) / runes / bosses / dlc. New recipe fields: `group_ar`, choice `more` (behind «المزيد»), `into` + `counts`
  (a picker that feeds another option), `empty_ok`, `need_one` (a list that must keep one of some values), `refused`
  (keys the mod stops on: boss_scaling_percent, random_enemy_preset), `hint_ar`; hence `min_app` 1.3.8. host.yaml gets
  force_region_lock false + goal_bosses_allowed 215, or open world / all bosses stop a multiplayer generation.
  Every value generated alone (296) and 60 seeds per round type with the `er` branch world: no failure; wild random mixes
  fail ~4% ("misplaced prog": generate again). Not played in game yet. LICENSE of SoulsRandomizers forbids starting it from
  a distributed app or sharing modified builds without permission: the owner knows the author and will ask him.
- BO3 Zombies: the mod never locks doors/debris (by design: items are maps, perks, PaP, box/wall weapons, parts).
  «كم القفل» more (default): map_specific_machines, mystery_box_expanded, perk_limit_default_modifier -3,
  starting weapons 2/1/0 (names checked in the 0.5.12 apworld).

### Elden Ring Nightreign (owner, Dec 2026)
SplenectomY/nightreign-archipelago (NRAP), pinned v0.8.19: chosen over jacksonstubblefield/nightreign-ap (that one
reads/writes game memory with EAC turned off by hand; NRAP runs through Seamless Coop + me3, so friends play one
expedition together, each on their own slot, and no EAC). Steps: Seamless Coop is on Nexus only (manual step,
done when {game_dir}/Game/SeamlessCoop/nrsc.dll exists; never run nrsc_launcher.exe), me3 from its GitHub release
(`me3_installer.exe /S`, lands in %LOCALAPPDATA%/Programs/garyttierney/me3/bin/me3.exe, which NRAP finds by
itself), `NightreignArchipelago.msi` with `/passive INSTALLFOLDER=C:\NRAP\` (per-machine: one UAC prompt).
Connect writes [ap] host/slot/password in C:/NRAP/flags.toml (host is host:port, no scheme). Launch = C:/NRAP/nrap.exe,
the player presses Launch. Option names checked in the v0.8.19 apworld. Defaults: goal count 3, no DLC/Everdark,
Death Link percent 50.

### Every option of every game (owner, Dec 2026: "the same as Elden Ring, for all games")
- `tools/option_audit.py` (CI `option-audit.yml`) dumps every option each released apworld really has. About 1,540 missing ones
  were added in Arabic, `advanced` + `group_ar`, each with the world's own default, so a default game is unchanged.
- `tools/option_gen.py` (CI `option-gen.yml`, inputs ids/mix/seed) generates a real room for every value of every option,
  default rooms on ten seeds, and random mixes. Run it after changing options, and when a world updates: that is how
  Minecraft was found broken (its new release renamed `combat_difficulty` to `combat_logic` and made `required_bosses` a list).
- `host.generate` tries again by itself (up to 4 seeds) on unlucky-seed errors (`host.unlucky`; Nightreign fails about 1 in 5).
- «نوع الجولة» (`run_type`, 51 games besides Elden Ring): short / normal / long presets of the goal and length options; normal =
  the defaults, and it never touches a `levels` key. Also per player in «جولة سريعة» (`runs` in /api/state, `recipes.run_choices`).
- New recipe fields: `pairs` [[low, high]] (low never above high), `zeros` (with `into` + `counts`: unpicked weights written
  as 0), `max_picks`, `fix_if` `drop` {list option: [values]}. ULTRAKILL needs `drop`, hence `min_app` 1.3.9.
- Left out on purpose: options the authors mark unfinished, plando/override dicts, free text, custom bundles, modded
  characters, and values that always fail or need host.yaml permission.

### Persona (owner, Dec 2026)
- Persona 5 Royal (recipe `p5r`, alpha): LuigiARC/Archipelago-P5R `p5r-luigiarc.apworld` + LuigiARC/Persona5AP.Client
  `Persona.5.AP.zip`, both pinned V0.3.0 (they must match). Reloaded-II `Release.zip` into {tools}/reloaded with
  `portable.txt` (then Mods/, Apps/, User/Mods/ live next to Reloaded-II.exe: LoaderConfig portable mode). The mod
  goes to Mods/luigi.p5r.archipelago; connect merges Config.json in User/Mods/luigi.p5r.archipelago (ServerAddress,
  SlotName, ServerPassword, ConnectOnStartup), so no typing. One manual step: add P5R.exe in Reloaded-II, enable the
  mod and accept its dependencies (p5rpc.modloader, crifs.v2.hook, sharedlib hooks, BF emulator). Death Link is
  nonlethal damage (death_link_damage_percent). Maruki's palace end is known broken (author's note).
- Persona 3 Reload: no support anywhere, so we're building it with the archipelago-port skill in
  `ports/persona3reload/` (design.md; apworld draft `apworld/p3r`: Full Moons, Tartarus floors up to a chosen top
  floor + block guardians, Social Link ranks; passes per block, fusion per arcana, party, mini-game traps like SA2B,
  in-game check markers like the RE4R mod). CI `p3r-apworld.yml` runs its tests, Archipelago's general tests and real
  1/4-player generations on the latest Archipelago release (all pass). Recon done (Dec 2026, owner's PC): recipe
  `p3r_recon` (hidden, `no_room`) installs UE4SS 3.0.1 in `P3R/P3R/Binaries/Win64` + the Lua recorder
  `ports/persona3reload/recon` (0.2.0; never delete old zip names). Found: flags via `GWorkFlagChkValue(id, out)` (0 = on),
  counter 213 = highest Tartarus floor, story position `GetSequenceParam`; Social Links/calendar from rirurin's
  documented structures (no LICENSE: facts only). design.md "Reading the game without more test sessions" has it all.
  First playable (Dec 2026): recipe `p3r` = UE4SS 3.0.1 + mod `ports/persona3reload/mod/P3RAP` (Lua: counter 213, story,
  money; gives Yen/heal/Yen Loss by number per seed; notes game overs via UIGameOverPoem) + "Persona 3 Reload Client"
  (`apworld/p3r/client.py`, a Launcher component; rules in `bridge.py`: floor/guardian checks, a block's floors count
  once all its passes are in, goal tartarus_floor, Death Link sent only). They share text files in the mod folder.
  `python ports/persona3reload/build_release.py` -> `release/p3r-<v>.apworld` + `P3RAP-<v>.zip` (test checks they match;
  never delete old ones). CI p3r-apworld.yml also runs the client against a real MultiServer and the mod with UE4SS
  faked. Not yet: Full Moons, Social Links (need native GetCmmEntry: the later Reloaded-II C# mod), receiving Death
  Link, fusion/party locks. Block floor ranges in data_tables.py are unverified.
- osu! (recipe `osu`, Dec 2026, owner: "each player makes his own key"): the MultiworldGG world (GPL-3, LICENSE kept,
  commit in `ports/osu/UPSTREAM_COMMIT`) in `ports/osu/apworld/osu`, made to run on plain Archipelago: aiohttp ->
  `_http.py` (urllib), no ModuleUpdate/instance_name, archipelago.json without container keys, launcher args. First
  start asks in the client window for the OAuth Client ID/Secret + osu! name (resolved with /users/@name), saves them in
  `%LOCALAPPDATA%/APosu config/config` (the secret never goes to the app or the YAML), then watches every mode and
  downloads the next song by itself (beatconnect mirror). Recipe: app_only «وش تلعب» / «الصعوبة» choices with `yaml`
  (exclude_* and star ranges), no Death Link (the game has none: toggle locked). `python ports/osu/build_release.py`
  -> release/osu-<v>-mrap<N>.apworld (bump MRAP on every change). CI osu-apworld.yml: general tests, every
  mode x difficulty at 100 songs, the client against a real server with the osu! site faked.
  «أغانيك المفضلة» / «أغاني ما تبيها»: option type `text` (a textarea) with `ids` {re, to, valid | valid_from}:
  `recipes.ids_from_text` pulls beatmapset ids from pasted links and writes only ids in the world's own list (osu!'s
  include_songs/exclude_songs refuse anything else and one refused id stops the generation); the page says how many
  were understood. They are app_only, so an older app writes nothing for them.

- Geometry Dash (recipe `gd`, Dec 2026, owner: "our own, same idea, for the new version"): no usable AP support for GD
  2.2091 (matorblal's mod is for 2.2081; ThatOneGuy2369's new mod has no LICENSE and its apworld is private), so it is
  ours in `ports/geometrydash`: world `gd_mrap` (game "Geometry Dash MRAP", unique so it never clashes with another GD
  world): the 22 official levels + 3 coins each (88 checks), one Unlock per level, gamemodes cumulative by level
  (Ship at start), goal = N levels, No Practice Trap, Death Link with amnesty (default 20). The Geode 6 mod
  (`mod/src/main.cpp`, C++, no network) and the "Geometry Dash MRAP Client" share text files in
  %LOCALAPPDATA%/MyReadyAP/gd (bridge.py: inbox.txt / events.txt). CI gd-port.yml: world tests, general tests,
  generation, client e2e against a real server, and the mod built on Windows with geode-sdk/build-geode-mod (artifact
  gd-mod -> copy to release/myreadyap.archipelago-<v>.geode). Recipe installs Geode like its installer does
  (win.zip into the game folder, resources.zip into geode/resources/geode.loader). Not yet: demons, gauntlets; a new
  mod version must remove the old .geode (same mod id twice).

- The Binding of Isaac: Repentance (recipe `tboir`, Dec 2026): NaveTK/Archipelago world 0.4.3 (MIT fork, tag v0.4.3;
  game "The Binding of Isaac Repentance", not in core AP) + Workshop mod 3640861678 (the game copies it into
  {game_dir}/mods). Our copy in `ports/tboir` (UPSTREAM_COMMIT, LICENSE) only changes the Isaac Client: it takes
  --connect/--name/--password/--game-dir/--save-slot (it asked for all of them before), skips the tracker tab when
  headless, and logs to a file. The save file is the app_only choice `save_slot` ("1"/"2"/"3"): three launch steps
  with `when`. Goals are app_only `mrap_goal` with `yaml` (goals + goal_amount). The player needs Repentance(+) and a
  save with the endgame paths unlocked. `python ports/tboir/build_release.py` -> release/tboir-0.4.3-mrap<N>.apworld
  (bump MRAP on every change). CI tboir-port.yml: world + general tests, 4-player generation (~370 locations each),
  the client against a real server with the game folder faked (no prompts, save slot 2).

### Hades / Hades II (Dec 2026)
- Hades (`hades`): NaixGames/Polycosmos 0.16.3 (apworld + Polycosmos.zip pinned together), installed like the official
  PolycosmosInstaller: ModImporter 1.6.1 (modimporter.exe in Content), ModUtil 2.10.1 into Content/Mods/ModUtil,
  StyxScribeWithoutREPL 1.0.0 into the game folder, then modimporter --game Hades --no-input on every Play. The "Hades
  Client" reads StyxScribe's path from host.yaml hades_options (asks with a file picker when missing; splits at '/'),
  so connect writes it (`host_yaml`), and the client starts the game itself. The client takes no --name (argparse would
  stop it): the player types the slot once. Native death_link_amnesty 1-10 (default 3), ignore_greece_deaths.
- Hades II (`hades2`): BrittisH39/Hades2Archipelago 0.11.0: Thunderstore BrittisH39-Hades2RogueArchipelago pinned to
  the same version as the apworld (they must match), loader rom. The mod talks to "Hades 2 Rogue Client" on TCP
  127.0.0.1:43055, so no paths; client takes --connect/--name. Death Link key `deathlink`, amnesty 0-5, percent.
  include_zagreus_journey off (needs Hades 1 + NikkelM's mod).

### Wave 1: souls-likes, Nine Sols, Deep Rock Galactic (Dec 2026, owner: "add the good games")
Every option of each recipe generated locally with the real release apworld (Archipelago 0.6.8), plus one room with all five.
- Dark Souls Remastered (`dsr`): tathxo/DSAP v0.3.2 (apworld + `dsr-Windows-x64.zip` -> {tools}/dsap, pinned together).
  DSAP.Desktop.exe reads the game's memory; connect is typed in its hamburger menu (no CLI args). One-time manual: Start
  Offline (FromSoft bans online with AP saves). Death Link key `enable_deathlink`. Optional AP icon patch left out.
- Dark Souls II (`ds2`): WildBunnie v0.5.5-hotfix (last stable; 0.6.0 alphas ship zips), `dinput8_sotfs.dll` renamed
  dinput8.dll into {game_dir}/Game, `game_version: sotfs` fixed (Scholar only). The mod forces offline and opens a console:
  `/connect addr slot pw`. DLC toggles off by default.
- Lies of P (`liesofp`): Xtruh/LiesOfAP 0.1.7 (Unstable on the sheet), SteamVersion.zip strip_top_folder into {game_dir}
  (UE4SS + LiesOfAP + paks). In game: Enter, `/connect addr "slot" pw`; Death Link from slot_data `death_link`.
  Arlecchino goals `sets` dlc enable.
- Nine Sols (`nine_sols`): Ixrec 0.7.4: apworld + Thunderstore Ixrec-ArchipelagoRandomizer-0.7.4 (BepInExPack 5,
  NineSolsAPI, TeleportFromAnywhere, ConfigurationManager). No apworld Death Link: the mod's BepInEx config
  `[Death Link] Death Link` in BepInEx/config/ArchipelagoRandomizer.cfg (GUID = AssemblyName), written by connect
  (`death_link_in_mod`). Connection is a popup per save.
- Deep Rock Galactic (`drg`): Cousinit117 1.7.0 (prerelease = newest), the mod is on mod.io (manual subscribe once;
  mint is the non-mod.io route, not used). "DRG Client" (no --name) talks to the mod through files in FSD/Mods; connect
  writes host.yaml `deep_rock_galactic_options.root_directory` so it never asks. A save named after the slot (manual).
  Co-op lobbies work (death_link_all: one random dwarf or everyone).
- Not added: Raft (releases only on Discord).

### App ideas added (Dec 2026)
- «وش نلعب الليلة؟» (library, above the packs): three chip questions (time / mood / who plays), scores every visible
  recipe by genres, beginner, dl_fit and installed; top 6 open the game page. Answers kept in `mrap.tonight`.
  Owner (Dec 2026): "too static, and it measures nights as short". Now: recipe `hours` [lo, hi] (one player's whole AP
  run at default options, an estimate; test: every game has one, consistent with `length`), time question in real hours
  (2-3 h / long night 6 / till dawn 9 / a few nights / weeks); in one night, the more of it a game fills the better.
  Variety: a seeded jitter per visit (same mix while the page redraws), «غيّرها» = new seed, last shown games -1.5
  (`mrap.tonight_seen`), one game per series (FAMILY) and a penalty for six of one genre. Each pick shows its hours.
- «ملخص الليلة» (room page head, also mentioned in the «إنهاء الجلسة» dialog because ending forgets the log): from the
  watcher's events (items sent between players, important ones, deaths by `who`, hints) + progress, drawn on a canvas:
  copy image (ClipboardItem), save PNG, or copy as text.
- Items while your game is off: an item for me while the watcher is connected and `game_link` is not playing -> one
  toast + Windows notification per 2 minutes («محفوظة لك في الروم»), instead of the usual item toast.

### Wave 2: ULTRAKILL, PlateUp!, Spelunky 2, Ori (Dec 2026)
Every recipe option generated locally with the real apworlds (12 cases + one 4-game room); dry-run and item-pools CI pass.
- ULTRAKILL (`ultrakill`): TRPG0 3.5.7 apworld + Thunderstore TRPG-Archipelago-3.5.7 and TRPG-NoTutorial (no tutorial on a new
  save: it blocks connecting). Connect typed in PLUGIN CONFIG or F8 `connect`. Level choices (goal_level/start_level) are
  written as their NUMBERS (33 = 8-4): YAML 1.1 reads `8_4` as 84, so an older app's plain write broke generation.
  Native death_link_amnesty 1-10 (default 3).
- PlateUp! (`plateup`): CazIsABoi/Archipelago 0.2.7.3 plateup.apworld + Workshop 3484431423 (Steam asks for KitchenLib,
  PreferenceSystem, PlatePatch, HarmonyX). Connect merges LocalLow/It's Happening/PlateUp/PlateUpAPConfig/
  archipelago_config.json (address, port int, playername, password); Connect in Options > PreferenceSystem > PlateupAP.
  One slot per kitchen. death_link_behavior default reset_to_last_star.
- Spelunky 2 (`spelunky2`): DDR-Khat 0.5.1 apworld + Spelunky2-Archipelago.zip into Mods/Packs/Archipelago; Playlunky
  v0.19.1 zip into the game folder (what Modlunky does), playlunky.ini use_playlunky_save=true (the mod overwrites saves).
  Connect writes Mods/Data/Archipelago/login.json (Overlunky io.open_data = Mods/Data/<pack folder>; port is a string);
  the player enables the mod (unsafe) in Playlunky's menu and presses Connect. Launch = playlunky_launcher.exe.
  Cross-Progress AutoSync must be off. Native amnesty + grace + bypass_ankh.
- Ori and the Blind Forest DE (`oribf`): c-ostic/Archipelago v0.4.2 oribf.apworld + c-ostic/OriBFArchipelago v0.4.1 into
  BepInEx/plugins; BepInEx win_x86 5.4.23.2 (x86 even on x64) with BepInEx.cfg [Preloader.Entrypoint] Type = Camera
  written before the first start. Connect typed in boxes on the save select screen. Death Link is the Choice
  `deathlink_logic` disabled/partial/full: `death_link_on_from` now also takes an app_only CHOICE (`mrap_dl_mode`,
  partial default) and `death_link_off` ("disabled") is written when the toggle is off; `min_app` 1.3.1.
- `_yaml_value` quotes strings YAML 1.1 would not read back as the same string (leading digit, on/off/yes/no/null);
  every existing recipe value affected ("off", TUNIC yes/no) is a Choice/TextChoice name, checked in each apworld.
- Not added yet: Pizza Tower (GameBanana + data.win xdelta patch), Keep Talking and Nobody Explodes (two-person
  defuser/expert with a web client).

### Wave 3: Undertale, Lingo, Overcooked! 2, shapez, Slime Rancher (Dec 2026)
15 option cases + one 7-player room generated locally; dry-run and item-pools CI pass.
- Undertale (`undertale`, core): the Undertale Client patches a COPY of the game in `{ap_dir}/Undertale`. The app makes
  that copy itself (step `copy` with new `exclude`: no steam_api.dll, or the copy starts the Steam one;
  skip_if_exists data.win so the patched file is never overwritten), then the player types `/patch` once (no path on
  screen: /auto_patch needs the game folder). The client ignores --connect/--name: the player types /connect. Death Link
  is the client's /deathlink (`death_link_in_mod`). min_app 1.3.2 (exclude came after the v1.3.1 build).
- Lingo (`lingo`, core): Workshop 3092505110; Settings > Level > Archipelago. fix_if: reduced checks need no door
  shuffle; no doors + no colors = no progression items (refused in a multiworld), so colors go on.
- Overcooked! 2 (`overcooked2`, core): oc2-modding v1.9.9 zip into {tools}, its install .bat run with
  `nopause "<game>\Overcooked2.exe"` (no file picker). `deathlink` Choice via `death_link_on_from` (death_only /
  death_and_overcook, off = disabled); min_app 1.3.1. Co-op guests sign in with the same slot.
- shapez (`shapez`, core; options identical to BlastSlimey 0.6.3): shapezipelago@0.6.3.js into %APPDATA%/shapez.io/mods.
  No Death Link in the game (toggle locked).
- Slime Rancher (`slime_rancher`): SWCreeperKing/Slimipelago v0.3.2.1 + MelonLoader v0.7.3 (the README's "7.3"); connect
  merges `{game_dir}/ApConnection.json` (AddressPort, SlotName, Password, DeathLink bool: Death Link lives in the mod).
- Not added: Vampire Survivors (needs a Steam downpatch since game 1.15), Dead Cells (own GUI installer + DCCM, author
  says it suits long async), Rain World (no releases on GitHub).

### Wave 4: Monster Hunter Rise, Slay the Spire 2, Outer Wilds, Rogue Legacy 2, Dead Rising DR, Stacklands (Dec 2026)
19 option cases + one 6-game room generated locally with the real apworlds (Archipelago 0.6.8).
- Monster Hunter Rise (`mhrise`): LittleLudroth 0.5.6 (needs Archipelago >= 0.6.7 to generate) + REFramework v1.5.9.1 MHRISE.zip;
  mhrise-client.zip mirrors the game folder. Its AP_REF reads reframework/data/AP_REF.json (APHost/APSlot/APPassword) like the
  RE clients, so connect writes it. «عندي إضافة Sunbreak» off by default (the apworld's default is on); the Sunbreak quest pool
  `sets` it, fix_if drops Risen without it. Death Link key `deathlink`. Author: offline/solo only.
- Slay the Spire 2 (`sts2`): dlueben1 2.3.0 spire2.apworld; Workshop RitsuLib 3747602295 + mod 3748826296. Connect typed in the
  main menu. death_link_damage_percent (0-100, 0 = only a Death Fragment curse) is a Death Link sub-option, default 50 (as StS1).
  Co-op runs supported by the mod. FAMILY "spire" with slay_the_spire.
- Outer Wilds (`outer_wilds`): Ixrec 1.4.3 (repo now IxrecsRandomizers, GitHub redirects) installed the way the Mod Manager does:
  OWML 2.16.3 zip into {tools}/owml, deps from the mod's manifest (xen.EnableMeditation 1.0.0, dgarro.CustomShipLogModes 1.2.1,
  URLs from ow-mods/ow-mod-db database.json) and the mod into owml/Mods/<uniqueName>. Connect writes OWML.Config.json gamePath;
  launch = OWML.Launcher.exe (Steam's Play would start it without mods). Connection typed in New Random Expedition (kept per
  save). `death_link` is a Choice off/default/all_deaths: death_link_on_from `mrap_dl_mode`, off "off", min_app 1.3.1.
- Rogue Legacy 2 (`rogue_legacy_2`): zaphim12 1.2.0, BepInEx 5.4.23.2 x64; connect writes
  BepInEx/config/RL2Archipelago/connection-data.json (Hostname, Port int, SlotName, Password; Paths.ConfigPath in Plugin.cs).
- Dead Rising Deluxe Remaster (`drdr`): Str8UpWHITE64 DRAP 1.1.1 zip (its own dinput8.dll = REFramework + lua-apclientpp) into the
  game folder; same AP_REF.json connect. Follow the client's Scoops tab, not the game HUD.
- Stacklands (`stacklands`): JammyGeeza 0.2.7 into LocalLow/sokpop/Stacklands/Mods/StacklandsRandomizer; connect merges the mod's
  config.json (Server, Slot Name, Password, Deathlink, Auto-Connect; keys from Mod.cs Config.GetEntry; format not tested in game).
  Death Link lives in the mod (`death_link_in_mod`). The goal is sent with the mod's Send Goal button.
- Looked at, not added yet: Baldur's Gate 3 (Script Extender + load order), Ori WotW (apworld only, client elsewhere), ANIMAL WELL,
  Oblivion Remastered, Psychonauts, DELTARUNE, SA2B, Skul, Dome Keeper.
- CRUEL (`cruel`, Steam 2689470, Godot 4.5.1, our own port in `ports/cruel`, README there): no AP support anywhere. Way in:
  override.cfg next to Cruel.exe adds an autoload; `res://CruelAP/*.gd` falls back to the exe folder. Recon (hidden recipe
  `cruel_recon`, owner's run) gave the names; the mod is a GDScript AP client + hooks (no game file changed). Floors 1-3
  open, Floor Key per floor above, 47 checks (floors, break-room perks, lifetime stats), goal = escape after floor 10.
  connect writes {game_dir}/CruelAP/connection.json. Death Link received: gentle (cans + half health) or die.
  Mod 0.2.1 keeps its save in {game_dir}/CruelAP/saves, never in user:// (Steam Cloud syncs that folder: a cloud
  conflict prompt blocked the game; 0.2.0's user://cruelap save is moved once and deleted).

### Games from the Archipelago games sheet still to add
Supermarket Simulator (BepInEx 6 bleeding-edge build is not on
GitHub releases), Silksong (.rar release), WEBFISHING (GDWeave, not BepInEx), TF2 MvM (server plugin).

## Adding a game
See ADDING_GAMES.md. For a game with NO Archipelago support yet, the project skill
`.claude/skills/archipelago-port` (engine detection, apworld + mod templates for any engine, wiring the recipe).
Recipe page fields: `pool` («وش يروح منك» card: what the apworld takes out of your game, by kind, at default
options; filled from CI `item-pools.yml` artifact (`tools/item_pools.py`, ids input), filler trimmed to 4 names +
`filler_total`; re-run it when a recipe's apworld or defaults change), `library_hidden` (off the main list, still found by search; owner, Dec 2026: A Short Hike, A Hat in
Time, Brotato, Bomb Rush Cyberfunk, Heretic, Muck, Noita, Muse Dash, Valheim, TUNIC, Timespinner, The Witness; keep them
out of PACKS too), `length` short|medium|long, `hours` [lo, hi], `genres` [action horror puzzle chill coop], `beginner`, `dl_fit` 1-3
+ `dl_fit_ar`, `tips_ar`, `art_appid`, `art_tile` / `art_hero` (exact image URLs, tall / wide: newer Steam games keep
their art under hashed paths, find them with IStoreBrowseService/GetItems include_assets; Minecraft and osu! use their
official sites; the page only loads hosts in ART_HOSTS), `stores` + `exe`. Copy the closest recipe, fill in the fields, run `pytest`, and test it.

## Commands
- Run: `python -m app`
- Tests: `python -m pytest -q`
- Build exe: `build.bat`, or push a tag `v*` (or run the workflow with `release_tag`) and GitHub Actions
  builds `MyReadyAP.exe` (also uploaded as `APReady.exe` so old links keep working).
  Internal names (`app/`, `%APPDATA%/APReady`) stay, so settings survive the rename.

## Wanted next (owner asked)
- More Resident Evil parts. RE9 (Requiem) is added from LechapelierHD/Re9-archipelago.
  No Archipelago support found for the RE1 / RE0 remasters (Nov 2026). Check again later.
- Portal 1: no Archipelago support found yet (Nov 2026). Check again later.
- osu!: added (see Persona section).
- Black Ops 4 Zombies: no Archipelago support (only an empty MordeyMay repo, Dec 2026); Battle.net only, no mod
  tools, anti-tamper, so no mod. Owner REJECTED the honor-system "challenges" idea (Manual-style check buttons,
  for BO4 / Valorant / Deadlock): don't propose it again. Online games with anti-cheat stay out.

## Second project in this repo: `guess-the-work/` («خمّن العمل»)
A separate private web game for the owner's friends (Next.js + TypeScript monorepo, its own pnpm workspace). Nothing in it
touches My Ready AP. Start with `guess-the-work/README.md` and `guess-the-work/docs/` (PLAN, DECISIONS, QUESTIONS,
BLOCKERS, MORNING_REPORT). Commands run inside `guess-the-work/`: `pnpm test`, `pnpm typecheck`, `pnpm build`.
It deploys on Vercel from THIS repo's root: `/vercel.json` + `/package.json` (owner's choice: Root Directory = root). Those two
files are for «خمّن العمل» only; My Ready AP (Python) ignores them. `npx vercel build` from a clean clone passes.
