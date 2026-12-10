from dataclasses import dataclass

from Options import DeathLink, OptionSet, PerGameCommonOptions, Range


class GoalLevels(Range):
    """How many of the 22 official levels you must beat (any of them)."""
    display_name = "Levels to beat"
    range_start = 3
    range_end = 22
    default = 15


class StartLevels(Range):
    """How many levels are open from the start (picked among the Ship-only levels 1-8)."""
    display_name = "Open levels at the start"
    range_start = 1
    range_end = 8
    default = 3


class TrapPercentage(Range):
    """Chance that a filler item is a trap instead."""
    display_name = "Trap percentage"
    range_start = 0
    range_end = 100
    default = 10


class EnabledTraps(OptionSet):
    """Which traps can appear."""
    display_name = "Enabled traps"
    valid_keys = {"No Practice Trap"}
    default = {"No Practice Trap"}


class DeathLinkAmnesty(Range):
    """Deaths (in normal mode, in a level of this seed) before one is sent: Geometry Dash dies a lot."""
    display_name = "Death Link amnesty"
    range_start = 0
    range_end = 100
    default = 20


@dataclass
class GDOptions(PerGameCommonOptions):
    goal_levels: GoalLevels
    start_levels: StartLevels
    trap_percentage: TrapPercentage
    enabled_traps: EnabledTraps
    death_link: DeathLink
    death_link_amnesty: DeathLinkAmnesty
