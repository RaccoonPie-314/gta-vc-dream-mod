# Handoff — 2026-12-02 — Mod integration leftovers

## Repo state
- Branch: vcmods, HEAD `1fc71479` plus a large uncommitted dirty tree (45 modified, many untracked integration modules/tests).
- No git action taken: no commit, stage, branch, tag, push, reset, checkout, clean, or stash.

## What shipped this session
- Full build verified: `scripts/build.sh` → `vcmods build 938`, Release CMake, codesign OK.
- Full harness: `python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py'` → 959 tests, 2 pre-existing errors (adrenaline, character — harness warnings-as-errors, not regressions). `git diff --check` silent.
- Foundry harness: `python3 -m unittest discover -s reVC/utils -p 'test_vc_foundry_*.py'` → 247 tests OK.
- Installed into `~/Games/VC/reVC.app` via `scripts/install.sh` (no game process running). UUID `673F51DA-9E84-3705-B5EE-87A6EFE72087` matches build and installed; codesign `--verify --deep --strict` OK.
- Dock launcher (`~/Games/VC/Vice City Mods.app`) now starts build 938.

## Still open / blocked
- ParticleEx profile loading: no profile files/format documented; hooks remain policy-only. Fire/molotov flame5 raster restored when flag on.
- PS2 bank validation end-to-end + streams/EAX: bank files exist in `~/Games/VC/audio/` but game data is read-only; no FileMgr file-existence API; stream/EAX wiring waits on bank.
- Neo world/cars/rim/gloss and droplet ownership remain policy-only (tweaking tables present at `reVC/gamefiles/neo/*.dat`, already loaded by custompipes).
- Project2DFX coronas/pools/searchlights/shadows: policy hooks in `Coronas.cpp`/`FileLoader.cpp`; deep engine wiring pending.
- `foundry-ui` overlay (Chapter 6 UI TXD) staged but not applied; `foundry-models` metadata reports 136 vehicles (audit drift; current classifier gives 127 + 9).
- VRTP lightmap validation and YCbCr grading are policy hooks only (unused grading flag in `CPostFX::Render`).

## Files not to touch
- `~/Games/VC/` game data, `~/Library/Application Support/reVC/` saves/settings, `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- `.freebuff/foundry-real/output-final/` and VRTP staging (evidence).

## Next steps
1. Play-check build 938 from the Dock launcher (mips, trails, assets).
2. Regenerate `foundry-models` audit metadata (127 vehicles / 9 non-vehicles) if the audit matters.
3. Apply `foundry-ui` overlay when Chapter 6 play check passes.
4. Continue deep integration slices (VRTP, YCbCr, Neo gating, Project2DFX, ParticleEx, PS2 audio) per master plan.

## Paste-ready next-session prompt
Continue mod integration in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus uncommitted work. `vcmods build 938` is installed and codesign-verified. Full harness 959 tests (2 pre-existing errors: adrenaline, character); foundry 247 OK. Remaining deep-integration items are policy-only/blocked as listed above; start with Dock play check, then VRTP lightmap validation and YCbCr grading. Do not commit/mutate git, install while a session runs, or alter stock game data.