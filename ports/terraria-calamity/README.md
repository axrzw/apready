# Terraria Archipelago mod, fixed for current Calamity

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
