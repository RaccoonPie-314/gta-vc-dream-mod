# Handoff — 2026-12-03 — Neons staged in foundry-world, ParticleEx flames

## Repo state
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the uncommitted integration tree.
- No git action taken: no commit, stage, branch, tag, push, reset, checkout, clean, or stash.
- Installed: **`vcmods build 953`** in `~/Games/VC/reVC.app`; `codesign --verify --deep --strict` OK.
  No game session was running during install.

## Neons package staged (real release, not a fixture)

Source: `~/Downloads/Private & Shared/ViceCityNeons/Vice_City_Neons_v5/`
(119 DFF + `knackers.txd` under `gta3.img/`, `data/maps/neons/neons.{ide,ipl,col}`).

Written into `mods/foundry-world/`:
- `data/gta_vc.dat` — stock file plus `IDE DATA\NEONS.IDE`, `IPL DATA\NEONS.IPL`,
  `COLFILE 0 MODELS\COLL\NEONS.COL`. Nothing stock was edited; the mod file shadows it through
  `CFileMgr`.
- `data/neons.ide`, `data/neons.ipl` — the package's IDE/IPL, matching the planner's directive
  stems and the runtime's `neons.ide` probe.
- `models/coll/neons.col` — loose, as the COLFILE directive expects.
- `overlay.img` / `overlay.dir` — the 120 streamed members appended: 1436 → 1556 entries.
  `scripts/mk-overlay.py --check` reports `ok`.
- Backup of the pre-append pair: `.freebuff/backups/foundry-world-2026-12-03/` (dir + img size).

Planner fix found by running it on the real data: `_parse_ide` only accepted whitespace-separated
model lines, but released IDE data is comma separated (`6167, hash_f7770ac9, knackers, 1, …`).
It now splits on commas or whitespace and still rejects a line whose first field is not an id.
`test_vc_neons.py` gained the release-size overflow test (below); the comma form is covered by the
package itself plus the existing fixtures.

Time objects: the package carries 119 `tobj` entries and the stock 385-slot store cannot be assumed
to have room, so `VCMOD_NEONS_OVERFLOW_MAX` went 64 → 256 in `vcmodneons.cpp` (it must cover the
whole package on its own).

## Load crash and the COLFILE ordering fix

The first launch after staging crashed in `CFileLoader::LoadObjectInstance` → `CWorld::Add` →
`CEntity::GetBoundRect` on a nil `CColModel` (`operator*(CMatrix, CVector)` at `0x10`). Cause: the
planner emitted `IPL` before `COLFILE`, and the loader walks `gta_vc.dat` in order, so every neon
instance was added to the world before its collision model was attached. `neons.col` does carry all
119 models; nothing was missing from the package. Directive order is now `IDE` → `COLFILE` → `IPL`
(uppercase stems), with a test asserting `COLFILE` precedes `IPL`, and the staged
`mods/foundry-world/data/gta_vc.dat` was regenerated. No rebuild was needed for this fix.

## ParticleEx PS2 pair staged

`mods/foundry-world/particles/ps2/particle.cfg` + `particle.txd`, copied from
`~/Downloads/Private & Shared/VC.ParticleEx/ParticleEx/PS2/` (the packaged `VCParticleEx.ini`
selects `Particle=PS2`). The switch and profile still live in the panel/config registry; the game
reads `[VC Mods] ParticleEx=1` and `ParticleExProfile=1` (`0..3` = PC/PS2/XBOX/XBOX III).

## Flame thrower stub finished

`vcmodparticleex.cpp`:
- `VCModParticleExUsesSteppedFlames(profile)` — pure mapping: Xbox and XBOX+III use the stepped
  cone, PC/PS2 keep the stock chain.
- `VCModParticleExHandleFlameThrower(pos, dir)` — when active and the profile is Xbox/XBOX+III it
  emits the profile's ten fireballs (`dir *= 0.4f`, step `dir * 0.15f`, random rotation 0..360) and
  returns true; otherwise returns false and the stock five chained `dir *= 0.7f` fireballs run
  untouched. `CWeapon::GenerateFlameThrowerParticles` calls it first and returns when handled.

## Molotov stub closed as stock

`VCModParticleExHandleMolotov(ground, foundGround, dontExplode)` now resolves the profile and
returns false for every one: the documented Xbox molotov defect is an off-centre flame origin in the
Xbox *binary*, while this port's stock path already spawns the flame on the impact ground point, so
the fixed profile and stock agree. The hook is wired at the start of `EXPLOSION_MOLOTOV`'s
ground/water decision, and the stock `CWaterLevel` test and `gFireManager.StartFire` run exactly as
before (`test_molotov_keeps_the_stock_water_and_ground_decision`).

## Harness
- `test_vc_neons.py` 22 tests, `test_vc_particleex.py` 17 tests (new: flame mapping compiled,
  stock chain preserved, molotov contract, release-size overflow).
- Full harness from the workspace root: **`Ran 1012 tests … OK`**; `git diff --check` silent.

## Not verified
- No play check: sign/LOD/Malibu look, `DualPass=1` and TimeModel capacity for the 119 new time
  objects are unconfirmed in game. The module assumes 385 stock + 256 overflow is enough.
- ParticleEx: the PS2 pair is staged but the switch is off by default; nothing has exercised the
  active path in game. Xbox/XBOX+III flame cone is compiled and unit-tested only.
- The .asi/limit-adjuster installs the release packages expect are not used; this port reads the
  data directly, so no limit adjuster is present.

## Next steps
1. Play-check Neons: neon signs on the usual buildings, LODs, Malibu; watch the log for
   `VCMOD` capacity lines and `neons.ide` registration.
2. Play-check ParticleEx PS2 (panel: WORLD → PARTICLE EX, profile `[PS2]`), then Xbox profiles for
   the flame cone; check rain droplets with SkyGFX on/off.
3. Remaining ParticleEx parity work (smoke/steam/dust counts, dark spots, hydrant spray) is still
   unported — decide whether it is in scope before porting.

## Files not to touch
`anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`, stock `data/gta_vc.dat`, and anything else outside
`mods/foundry-world/`. Restore the overlay pair from `.freebuff/backups/foundry-world-2026-12-03/`
(plus truncating `overlay.img` to the recorded size) if the appended members must be removed.
