# Terraria Archipelago mod, fixed for current Calamity

`SeldomArchipelago/` is Seldom-SE/archipelago_terraria_client (MIT, commit in `UPSTREAM_COMMIT`) with only the
changes needed for Calamity 2.2.x (Calamity's own `[LegacyName]` renames):
CorruptFlask -> UnholyTonic, CrimsonFlask -> ViciousTonic, AmidiasSpark -> IlmerisSpark,
AbyssalAmulet -> SeaSpiritAmulet, NPC Bumblefuck -> Dragonfolly, `CalamityConfig` -> `CalamityServerConfig`
(EarlyHardmodeProgressionRework). Version 2.1.1, so tModLoader prefers it over the Workshop 2.1.
The folder name is the mod's internal name (tModLoader uses it), keep it.

Built by CI `terraria-calamity.yml` (Workshop Calamity + latest tModLoader, headless `-build`), artifact
`seldom-calamity` -> `release/<version>/SeldomArchipelago.tmod`. The file name must stay exactly that. Never delete
an old version folder (old app versions point at it). The recipe installs it only with Calamity on.
