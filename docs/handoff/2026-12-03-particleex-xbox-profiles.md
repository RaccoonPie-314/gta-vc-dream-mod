# Handoff — 2026-12-03 — ParticleEx profiles staged, neons capacity line

## Repo state
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the uncommitted integration tree.
- No git action taken: no commit, stage, branch, tag, push, reset, checkout, clean, or stash.
- Installed: **`vcmods build 959`** in `~/Games/VC/reVC.app`; `codesign --verify --deep --strict` OK.
  No game session was running during install.
- Nothing outside `mods/foundry-world/` was touched in the game folder: `anim/*`, stock
  `data/gta_vc.dat` and the overlay pair are as the previous session left them
  (`mk-overlay.py --check … 1556 entries, 1334641 sectors, ok`).

## ParticleEx now has data for three profiles

`mods/foundry-world/particles/` (from `~/Downloads/Private & Shared/VC.ParticleEx/ParticleEx/`):

| profile (panel / ini) | directory | cfg | txd |
|---|---|---|---|
| `[PC]` = 0 | — (stock, see below) | — | — |
| `[PS2]` = 1 | `ps2/` | 17,559 | 676,312 |
| `[XBOX]` = 2 | `xbox/` ← `XBOX/` | 18,102 | 552,616 |
| `[XBOX III]` = 3 | `xbox_iii/` ← `XBOX2/` | 19,053 | 747,556 |

`XBOX2/` is the `XBOX+III` set: it differs from `XBOX/` only in the four `EXPLOSION_*` rows,
marked `;iiixb` in the file (the Xbox GTA3 explosions the ini describes).

### The one data edit: `CARFLAME_MOVING`

The released Xbox configs carry 84 particle rows; this engine's `tParticleType` has 83 slots and
no `CARFLAME_MOVING` (`src/renderer/ParticleType.h`). `cParticleSystemMgr::LoadParticleData` assigns
types positionally, so a live 84th row would shift every type after `CARFLAME` by one and put the
last row past `MAX_PARTICLES`.

In the two staged Xbox configs the row is kept, commented out, under a three-line note explaining
why. Verified after staging: all three configs are 83 rows and match the enum name-for-name in
order, no line reaches the 500-byte parser limit, and each still ends `;the end\r\n`.

The PC config the release ships for PS2 is byte-identical to stock `data/PARTICLE.CFG`, so the
`[PS2]` profile changes particle **textures only** — no counts change between `[PC]` and `[PS2]`.
Counts differ only in the Xbox profiles.

## `[PC]` is stock, not a failed profile

`VCModParticleExLoad` used to probe `particles/pc/` for every profile, including 0. The release
ships no PC pair — "PC" in its ini selects the vanilla manager — so with `ParticleEx=1` and
`ParticleExProfile=0` (the values in the live `reVC.ini`) every launch logged
`profile pc needs particle.cfg and particle.txd` and replaced nothing.

`VCMOD_PARTICLEEX_PC` is now resolved before the probe: it deactivates, leaves the stock manager in
place, and logs `profile pc is the stock data` instead of a missing pair. Nothing else about the
profile path changed. `[PC]` therefore also keeps the stock five-fireball flamethrower chain and
does not hide vanilla water drops.

## flame5 is a switch, off by default

The release's `bFixFlame5Bug` defaults off because the effect predates the texture, while this port
selected the `flame5` raster whenever a profile was loaded. That substitution is now the `Flame5`
switch (WORLD page, `[VC Mods] Flame5`, registry default `false`, index 32 in the settings array):

- `VCModParticleExUsesFlame5Raster()` — `VCModParticleExActive() && bVCModParticleExFlame5`.
- `CParticle::Initialise` picks `flame5` only through it; the other branch is still `flame1`, which
  is what a fresh config and a `ParticleEx=0` install both get.
- `test_vc_skygfx.py` carries the row in its `EXPECTED` settings table and the WORLD page count in
  `test_world_page_scroll_reaches_all_rendering_rows` went 40 → 41; the panel's total row count is
  pinned in two places (`test_vc_passenger`, `test_vc_streetwar`) and went 151 → 152.

## Interior water drops: only beside the mall's water feature

Stock hides every water drop inside an interior at two sites in `Particle.cpp` (removal in the
per-particle update, spawn in the drop counter). With a profile loaded, both defer to
`VCModParticleExAllowsInteriorWaterDrop()`, true only when a profile is loaded,
`CGame::IsInInterior()` holds, and a live `POBJECT_WATER_FOUNTAIN_VERT`/`_HORIZ` particle object is
within 20 m of the player.

The anchor is the fountain 2DFX: VC carries it in the mall model, `CEntity::AddSteamsFromGround`
spawns it as a particle object when the model is close, and the mall's pool is not in `water.dat`
(that file holds only the sea plane at z=6). So there is no coordinate and no stock data edit. One
proximity scan runs per frame (cached on `CTimer::GetFrameCounter()`) and is shared by every drop in
the update loop; the cache is dropped when the profile does.

## Neons: the capacity line now exists

`vcmodneons.cpp` had no log output at all and `VCModNeonsCapacityReport()` had no caller, so the
previous handoff's "watch the log's VCMOD capacity lines" had nothing to read. `VCModNeonsReport()`
is new and is called once at the end of `CFileLoader::LoadLevel` (after the whole data file was
walked, not inside an IDE/IPL parse). It prints, only when the imported content is present:

```
VCMOD neons: <N> single pass, <M> time models, overflow <X>/256 (stock 385)
```

It is a `VCMOD_DIAG` line, so it needs `Diagnostics=1` under `[VC Mods]` in
`~/Library/Application Support/reVC/reVC.ini`; the launcher sends stderr to `~/Games/VC/reVC.log`.
`X` at `256` or an `M` larger than the stock store can hold is the signal that
`VCMOD_NEONS_OVERFLOW_MAX` is still too small.

## Harness
- `test_vc_particleex.py` 24 tests (new: `[PC]` is stock and never reports a missing pair; the four
  profile directory names are pinned; the `Flame5` switch defaults off and the raster swap needs it
  plus a loaded profile; the interior-drop rule needs all three of profile, interior and feature,
  and the two stock gates still test the interior first).
- `test_vc_neons.py` 23 tests (new: the level walk calls `VCModNeonsReport()` once, after
  `CFileMgr::CloseFile`, and the report is quiet without the imported content).
- Full harness **`Ran 1020 tests … OK`**, run from the workspace root:
  `python3 -m unittest discover -s reVC/utils -t reVC/utils -p "test_vc_*.py"`. Run from inside
  `reVC/utils` instead, `test_vc_trails` fails on its `reVC/src/...` relative paths.
- `git diff --check` silent.

## Not verified
- No play check of anything in this handoff. Neons signs/LODs/Malibu and the capacity line, the
  PS2/XBOX particle textures and the stepped Xbox flame cone are compiled and unit-tested only.
- `particles/xbox/` and `particles/xbox_iii/` have not been loaded by the game once; the profile
  path resolves through `CFileMgr::FindModFile`, which is exercised statically, not in play.
- Rain droplets with SkyGFX on: the suppression rule (ParticleEx active **and** NEO WATER DROPS > 0
  hides vanilla water drops) is unchanged and unplayed.
- The `Flame5` switch and the interior-drop exception are compiled and unit-tested only; neither has
  been seen in game. The interior exception assumes the mall's fountain 2DFX object is in
  `CParticleObject::pCloseListHead` while the player stands in the mall — unconfirmed.

## Next steps
1. Play-check Neons with `Diagnostics=1`: signs on the usual buildings, LODs, Malibu, and the
   `VCMOD neons:` line's model/time-object/overflow numbers.
2. Play-check `[PS2]` (WORLD → PARTICLE EX), then `[XBOX]` for the stepped flame cone and the
   Xbox explosion rows; rain with SkyGFX on and NEO WATER DROPS 0 and 1.
3. Play-check the two follow-ups: `FLAME 5` off keeps `flame1` on the flamethrower and explosions,
   on shows `flame5`; in the mall with a profile loaded drops appear near the fountain and nowhere
   else indoors, and with `PARTICLE EX` off the mall stays dry.
4. Remaining parity scope, audited against this port's own code. Of the four items only one is
   still work, and it is not parity:
   - **Smoke/steam/dust counts**: already carried by the staged profile data; the manager reads the
     profile's `particle.cfg` row for row. Nothing to port.
   - **Hydrant water spray** (`bRestoreXboxHydrantWaterSpray`, release label "[Xbox]"): the port
     already has it. `CWorld::ProcessExplosion` spawns `POBJECT_FIRE_HYDRANT` when a hydrant breaks
     (`src/core/World.cpp:2152`), which sets `PARTICLE_WATER_HYDRANT` with a 5 s remove timer
     (`src/objects/ParticleObject.cpp:240`). The effect was removed in the Xbox binary, not by the
     data, so this is stock for this codebase — close it as stock, like the molotov.
   - **Water drops in interiors** (`bFixWaterDropsInInteriors`, "[ANY]"): **done**, see the
     interior-drop section above.
   - **Dark spots** (`bDarkSpotsBugFix`, "[ANY] Explosion Dark Spot Fix"): not parity. This port has
     no ground-scorch system at all — `bRenderScorched` is the charred model flag, unrelated — so
     porting it means adding a new ground effect with its own lifetime, not swapping data. Leave it
     out unless a new effect is wanted on its own merit.
   - **flame5**: **done**, see the flame5 section above — the swap is an explicit switch, off by
     default.

## Files not to touch
`anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`, stock `data/gta_vc.dat`, and anything else outside
`mods/foundry-world/`. Restore the overlay pair from `.freebuff/backups/foundry-world-2026-12-03/`
(plus truncating `overlay.img` to the recorded size) if the appended members must go.
