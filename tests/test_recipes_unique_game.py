"""Each Archipelago game name belongs to one playable recipe: the host matches a player's YAML to a recipe by its
game, and a hidden recon recipe with the same name made the host skip the apworld (CRUEL, owner Dec 2026)."""
import collections

from app import recipes


def test_game_names_unique():
    seen = collections.Counter(r["game"] for r in recipes.load_all().values())
    assert [g for g, n in seen.items() if n > 1] == []
