# Handoff — 2026-12-05 — Neons verified installed

## Scope

The user asked to keep Vice City Neons and to record where installed mods live. This session
verified the Neons asset actually installed in the `foundry-world` pack and corrected a stale
note in the 2026-12-03 handoff. No engine code was changed, no build was run, and the game was
not launched.

## Verification result: Neons is installed

Source archive: `~/Downloads/Private & Shared/ViceCityNeons.zip` (123 files: 120 under
`gta3.img/`, plus `neons.ide`, `neons.ipl`, `neons.col`).

Installed pack: `~/Games/VC/mods/foundry-world/`.

- `mods/foundry-world/overlay.img` / `overlay.dir`: 1,556 entries, 1,334,641 sectors
  (2,733,344,768 bytes). All 120 Neons streamed names are present.
- The 120 overlay members are the zip's DFF/TXD files, sector-padded to 2,048 bytes. Comparing
  the zip bytes as a prefix of each overlay member and requiring zero padding: **120/120 match,
  0 missing, 0 content mismatches**. The zip payload is 1,492,287 bytes (729 sectors at 2,048),
  stored across 120 members occupying 790 sectors after per-member sector padding.
- `mods/foundry-world/data/neons.ide` and `neons.ipl` are byte-identical to the zip.
- `mods/foundry-world/models/coll/neons.col` is byte-identical to the zip.
- `mods/foundry-world/data/gta_vc.dat` contains the Neons directives:
  `DATA\NEONS.IDE`, `DATA\NEONS.IPL`, and `MODELS\COLL\NEONS.COL`.
- `mods/mods.ini` contains `foundry-world` (8 active packs). No new pack or slot was needed.

Method: `scripts/foundry_neons.plan_neons_import` over the zip's real member map; then
`scripts/mk-overlay.read_overlay` for the installed pair; compare every streamed name's
SHA-256/size and the raw byte ranges, with the 2,048-byte sector padding allowed; compare the
three loose text files byte-for-byte; check the data file and `mods.ini`. The focused
`reVC/utils/test_vc_neons.py` harness is 23/23 OK.

## Correction to the 2026-12-03 handoff

The 2026-12-03 handoff says "No neon assets were installed (release archive absent locally), so
the importer was not run against the real package." That note was stale. The archive is present
at `~/Downloads/Private & Shared/ViceCityNeons.zip`, and the `foundry-world` overlay already
contains all 120 Neons models. The importer was run against the real package now, for
verification only; no files were changed. The `2026-12-03-world-task2-neons.md` text should be
read as a pre-install snapshot, not as current status.

The runtime capacity code (`reVC/src/extras/vcmodneons.{h,cpp}`) was built and installed in a
previous session. This turn verified the data path behind it; it did not rebuild or reinstall
anything.

## Not verified / remaining

- No play check. The user has deferred play-checks and asked that the game not be launched in
  this environment. With the Neons content present, the real overlay path has no in-game
  coverage yet: signs, buildings, LODs, Malibu entrance, and `DualPass=1` behavior are unplayed.
- `VCModNeonsUsesSinglePass` is declared and implemented in `vcmodneons.cpp`, but the consumer
  in `reVC/src/extras/custompipes.cpp` is still untouched. The plan places that hook after
  rendering Task 3 is stable. Rendering Task 3 is wired, but its backface/dual-pass behavior
  has no play check yet.
- `VCModNeonsOnIdeLoaded` claims the Neons IDE by basename; the stock/neon ID and name sets are
  harness-checked. The real archive's 119 time models and the 64-slot overflow were validated by
  the importer, not in-game.
- Menu Map remains a separate slice, blocked on approval of the v0.120 gap list.

## Next steps

1. Play-check the real Neons overlay through the Dock-pinned app: signs/buildings, LODs, the
   Malibu entrance, and `DualPass=1`. Do this in a play session; do not launch from this agent.
2. After rendering Task 3 is stable, wire `VCModNeonsUsesSinglePass` in `custompipes.cpp` so a
   single-pass Neons model is not run through SkyGFX's dual pass.
3. World Task 3 (ParticleEx): profile pair validation, manager load path, TXD selection,
   droplet suppression, reset of `numWaterDropOnScreen`, then fire/flamethrower/molotov parity.
4. Menu Map: resolve the v0.120 gap list with the user before writing code.

## Files not to touch

- `~/Games/VC/` game data, `~/Library/Application Support/reVC/` saves/settings.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/`.
- `local-sources/*` are untracked snapshots; keep them out of commits.

## Paste-ready next-session prompt

Continue mod integration in `vc-mod` (`reVC/` branch `vcmods`, HEAD `1fc71479` plus the
uncommitted integration tree). Neons is verified installed in `mods/foundry-world`: all 120
streamed models are in the overlay with content matching the zip (sector-padded), the IDE/IPL/COL
are byte-identical, `gta_vc.dat` carries the three Neons lines, and `mods.ini` has
`foundry-world` (8 packs). No engine code changed and no build/install was run this session.
Next: play-check signs/buildings/LODs/Malibu with `DualPass=1` in a play session (do not launch
from the agent); then wire `VCModNeonsUsesSinglePass` in `custompipes.cpp` once rendering Task 3
is stable; then World Task 3 (ParticleEx profiles, droplets, fire/flamethrower/molotov). Menu
Map is blocked on the v0.120 gap-list approval. Do not commit/mutate git, install while a
session runs, or alter stock game data.