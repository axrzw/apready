"""The P3RAP mod (UE4SS Lua) against a fake game: mod/test_mod.lua (items, state) and mod/test_traps.lua (traps that
wait for a battle or Tartarus, the test file). Needs lua 5.4 (skipped without it; the p3r-apworld workflow has it)."""
import shutil
import subprocess
from pathlib import Path

import pytest

MOD = Path(__file__).resolve().parents[1] / "ports/persona3reload/mod"
LUA = shutil.which("lua5.4") or shutil.which("lua") or shutil.which("lua54")


@pytest.mark.skipif(not LUA, reason="no lua executable")
@pytest.mark.parametrize("test", ["test_mod.lua", "test_traps.lua"])
def test_mod_with_the_game_faked(tmp_path, test):
    shutil.copytree(MOD / "P3RAP", tmp_path / "P3RAP")
    r = subprocess.run([LUA, str(MOD / test), str(tmp_path / "P3RAP")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "FAIL" not in r.stdout
