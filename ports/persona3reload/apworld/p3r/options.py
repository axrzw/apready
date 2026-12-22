from dataclasses import dataclass

from Options import Choice, DeathLink, OptionSet, PerGameCommonOptions, Range, Toggle, DefaultOnToggle

from .data_tables import TRAPS, WORKING_TRAPS


class Goal(Choice):
    """What ends your game.
    full_moons: defeat this many Full Moon bosses (full_moon_count).
    tartarus_floor: reach the top floor you chose (tartarus_top_floor).
    nyx: finish the story.
    Mod P3RAP 0.1 can only detect tartarus_floor; the others need a later version."""
    display_name = "Goal"
    option_full_moons = 0
    option_tartarus_floor = 1
    option_nyx = 2
    default = 1


class FullMoonCount(Range):
    """Full Moon bosses to defeat when the goal is full_moons."""
    display_name = "Full Moon Count"
    range_start = 1
    range_end = 9
    default = 6


class TartarusTopFloor(Range):
    """The highest Tartarus floor that has checks (and the goal floor when the goal is tartarus_floor).
    Passes are only shuffled for blocks that start at or below it."""
    display_name = "Tartarus Top Floor"
    range_start = 10
    range_end = 264
    default = 120


class TartarusFloorStep(Range):
    """A check every this many floors you reach. 0 = no floor checks (guardians still count)."""
    display_name = "Tartarus Floor Step"
    range_start = 0
    range_end = 20
    default = 5


class FullMoonChecks(Toggle):
    """Full Moon bosses as checks (always on when the goal is full_moons). Not detected by mod P3RAP 0.1 yet."""
    display_name = "Full Moon Checks"


class SocialLinkChecks(Choice):
    """Social Link rank-ups as checks: off, ranks 4/7/10, or every rank (2-10). Not detected by mod P3RAP 0.1 yet."""
    display_name = "Social Link Checks"
    option_off = 0
    option_every_three = 1
    option_every_rank = 2
    default = 0


class StartingFusionArcana(Range):
    """Arcana you can fuse from the start; the rest come as items. 22 = all (mod P3RAP 0.1 can't lock fusion yet)."""
    display_name = "Starting Fusion Arcana"
    range_start = 0
    range_end = 22
    default = 22


class PartyLocks(Toggle):
    """Party members can't join you in Tartarus until their item arrives (story fights keep their party).
    Mod P3RAP 0.1 can't lock the party yet."""
    display_name = "Party Locks"


class CheckMarkers(DefaultOnToggle):
    """In-game help: the mod marks what still has checks (floors, Social Link partners) and shows what's there."""
    display_name = "Check Markers"


class TrapPercentage(Range):
    """Percent of filler items replaced with traps."""
    display_name = "Trap Percentage"
    range_start = 0
    range_end = 50
    default = 10


class EnabledTraps(OptionSet):
    """Which traps can appear.
    Yen Loss / Heavy Yen Loss: lose 10% / 25% of your money.
    Fear / Poison / Panic / Charm: the whole party gets that ailment when the next battle starts.
    HP Drain / SP Drain: at the next battle the party loses 40% of max HP (never lethal) / half its SP.
    Missing Member: a random teammate leaves the party for 5 minutes (in Tartarus).
    Not done by the mod yet (they arrive and do nothing): Fatigue and the mini-game traps (math, arrows, memory,
    reaction)."""
    display_name = "Enabled Traps"
    valid_keys = frozenset(TRAPS)
    default = frozenset(WORKING_TRAPS)


class DeathLinkMode(Choice):
    """What a Death Link from someone else does: damage (party loses death_link_damage percent of max HP,
    never lethal) or kill (game over)."""
    display_name = "Death Link Mode"
    option_damage = 0
    option_kill = 1
    default = 0


class DeathLinkDamage(Range):
    """Percent of max HP a received Death Link takes in damage mode."""
    display_name = "Death Link Damage"
    range_start = 10
    range_end = 90
    default = 30


class DeathLinkAmnesty(Range):
    """Game overs that don't send a Death Link before one does."""
    display_name = "Death Link Amnesty"
    range_start = 0
    range_end = 10
    default = 0


@dataclass
class P3ROptions(PerGameCommonOptions):
    goal: Goal
    full_moon_count: FullMoonCount
    full_moon_checks: FullMoonChecks
    tartarus_top_floor: TartarusTopFloor
    tartarus_floor_step: TartarusFloorStep
    social_link_checks: SocialLinkChecks
    starting_fusion_arcana: StartingFusionArcana
    party_locks: PartyLocks
    check_markers: CheckMarkers
    trap_percentage: TrapPercentage
    enabled_traps: EnabledTraps
    death_link: DeathLink
    death_link_mode: DeathLinkMode
    death_link_damage: DeathLinkDamage
    death_link_amnesty: DeathLinkAmnesty
