# Terraria Archipelago mod, fixed for current Calamity

**2.2.2 (Dec 2026): rebased on Seldom's `stable` branch (2.2, the Workshop release).** 2.1.x was based on `main`, which
reads `randomize_npcs` from slot_data; the core Terraria apworld doesn't send it, so 2.1.x failed on every world load
on a real room (`WorldIOException ... randomize_npcs`). And the Workshop 2.2 the recipe also subscribes was newer than
2.1.x, so tModLoader picked it, and its Calamity 2.0.6.2 check failed. 2.2.2 = stable 2.2 + Seldom-SE/archipelago_terraria_client#25
(Calamity 2.2.x renames, BrimstoneElemental null guard, no version check) + the My Ready AP changes below (config
re-read on world load, the reason a connection failed in Status()). Tested on the owner's PC: tModLoader 2026.10.3.1 +
Calamity 2.2.4 + local Archipelago 0.6.8 server: connect, `Reward:` items received (Corrupt Flask, Amidias' Spark, Abyssal
Amulet), Desert Scourge kill sent. Version above the Workshop 2.2, so tModLoader prefers it.

2.2.3: a connection that never reached the room (My Ready AP closed, so the free-deaths relay at 127.0.0.1 is gone, or
the room asleep) showed "Index was outside the bounds of the array" (ErrorCodes[0] on an empty list); now it shows the
real reason and what to do.

Older notes (2.1.x):

`SeldomArchipelago/` is Seldom-SE/archipelago_terraria_client (MIT, commit in `UPSTREAM_COMMIT`) with only the
changes needed for Calamity 2.2.x (Calamity's own `[LegacyName]` renames):
CorruptFlask -> UnholyTonic, CrimsonFlask -> ViciousTonic, AmidiasSpark -> IlmerisSpark,
AbyssalAmulet -> SeaSpiritAmulet, NPC Bumblefuck -> Dragonfolly, `CalamityConfig` -> `CalamityServerConfig`
(EarlyHardmodeProgressionRework). 2.1.2: the type loop matched by name and Calamity's summon buff
`BrimstoneElemental` overwrote the boss's OnKill with null (load failed in the owner's game); a found method is kept
and a missing one skips only its own hook (`HookOrSkip` / `EditOrSkip`). Version above the Workshop 2.1, so
tModLoader prefers it.
The folder name is the mod's internal name (tModLoader uses it), keep it.

Built by CI `terraria-calamity.yml` (Workshop Calamity + latest tModLoader, headless `-build`), artifact
`seldom-calamity` -> `release/<version>/SeldomArchipelago.tmod`. The file name must stay exactly that. Never delete
an old version folder (old app versions point at it). The recipe installs it only with Calamity on.

2.1.3: a failed login was silent; now the chat says "Archipelago: connected to host:port as name" or why not (also in
the tModLoader log), and every world load re-reads `ModConfigs/SeldomArchipelago_Config.json`, because the app's Play
writes it and tModLoader only reads configs at start-up.

2.1.4: Terraria clears the chat when the world opens, so the 2.1.3 line never showed. The reason ("Tried host:port as
name: ...") is now a line of the mod's own "The world is not connected to Archipelago!" message.
