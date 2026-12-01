---
name: hitman-coop-verify
description: Verify a HITMAN Co-op mod source tree (JordanRodrigues021/hitman-coop or our fork) without the game - core tests under ASan/UBSan on Linux, relay tests, two nettest copies over real UDP on a clean link, a bad link (120 ms, 5% loss, 6 s outage), a 15 s drop with rejoin, a relay join code, plus the Windows build in CI. Use whenever a new upstream release or game update lands, before and after any change to the mod's core/plugin, and before telling the owner a version works.
---

# hitman-coop-verify

Checks everything about the co-op mod that can run without HITMAN. Owner rule: he has no second PC, so we prove what we can ourselves.

## When
- A new upstream release (`git fetch upstream`) or a game update (new ZHMModSDK).
- Before and after every Issue that touches the mod's code.
- Before saying "this version works".

## Steps
1. Get the source: the fork `axrzw/hitman-coop` (or upstream) checked out somewhere outside this repo, e.g. the scratchpad.
2. Linux: `hitman-coop/tools/verify.sh <source dir> [work dir]`. Every line must say PASS and the last line `0 failed`.
   It builds core with `tools/linux-shim` (test-only POSIX stand-ins for Winsock/Windows.h; never shipped) and
   drives bad networks with `tools/badnet.py` (no `tc` in the sandbox).
3. Windows: the fork's own CI, or `.github/workflows/hitman-coop-check.yml` here (workflow_dispatch with `ref` = full commit).
   It builds the mod for game 3.290 (SDK 4.2.1) and 3.280 (SDK 4.1.1), checks the DLL, and runs nettest.
   Read results with `gh api repos/<owner>/<repo>/actions/runs?branch=...` and the job logs.
4. Write what passed / failed into `hitman-coop/docs/VERIFICATION.md` (Arabic) with the commit tested.

## Gotchas
- `actions/checkout` needs the FULL commit sha, not a short one.
- In pwsh, quote `"-DCOOP_SDK=4.1.1"` or it reaches CMake as `4`.
- Upstream 0.15.0's `check-dll.ps1` rejects IPHLPAPI.DLL (stale allowlist, false alarm).
- nettest's `--seconds` is per side: a rejoin late in the host's run ends early with "host ended the session"; that's the test timer, not a bug.
- Nothing here proves in-game behaviour or Steam between two accounts. Say so; the in-game part is the owner's PC with `nettest bot`.
