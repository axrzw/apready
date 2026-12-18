from dataclasses import dataclass

from Options import Choice, DeathLink, OptionSet, PerGameCommonOptions, Range


class TrapPercentage(Range):
    """Chance that a filler item is a trap instead."""
    display_name = "Trap percentage"
    range_start = 0
    range_end = 100
    default = 15


class EnabledTraps(OptionSet):
    """Which traps can appear. Can Thief: lose every can you carry. Combo Breaker: your combo drops to 0.
    Half Health: lose half your health (never kills)."""
    display_name = "Enabled traps"
    valid_keys = {"Can Thief", "Combo Breaker", "Half Health"}
    default = {"Can Thief", "Combo Breaker", "Half Health"}


class DeathLinkMode(Choice):
    """What a Death Link from someone else does to you. gentle: lose every can and half your health.
    die: your run ends."""
    display_name = "Death Link received"
    option_gentle = 0
    option_die = 1
    default = 0


@dataclass
class CruelOptions(PerGameCommonOptions):
    trap_percentage: TrapPercentage
    enabled_traps: EnabledTraps
    death_link: DeathLink
    death_link_mode: DeathLinkMode
