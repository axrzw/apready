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
