# Handoff — 2026-12-03 — Neons data-file fix + World Task 3 started

## Repo state
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the uncommitted integration tree.
- No git action taken: no commit, stage, branch, tag, push, reset, checkout, clean, or stash.
- `local-sources/*` snapshots remain untracked; the Neons release archive and ParticleEx profile data
  are present locally after all (see the asset locations below); the earlier "not present" note was wrong.

## Neons planner fix (completed)

`scripts/foundry_neons.py`:
- Every IDE member now gets an `IDE DATA\<STEM>.IDE` directive in the merged data file; previously
  only the first IDE was referenced.
- The planner exposes `DATA_FILE = "data/gta_vc.dat"` and `IDE_NAME = "neons.ide"` and returns them
  as `plan["data_file"]` / `plan["own_ide"]`. `vcmodneons.cpp` probes the same relative path
  (`VCMOD_NEONS_DATA_FILE`) and claims the same IDE basename (`VCMOD_NEONS_IDE_NAME`); the old
  `data/neons.dat` probe never matched the file the importer actually writes.
- An import that ships IDE files but no `neons.ide` is refused (`MissingOwnIde`), because the
  runtime would otherwise never claim or register those models.

`reVC/utils/test_vc_neons.py` (21 tests):
- New cross-check test reads both runtime literals out of `vcmodneons.cpp` and asserts they equal the
  planner constants and the plan fields.
- New tests: every IDE directive appears in `dat_lines` and in the merged text; missing own IDE is
  refused.

## World Task 3 started — ParticleEx profiles, wiring, droplets

### Profile validation — `src/extras/vcmodparticleex.{h,cpp}`
- `VCModParticleExLoad(root, profile)` checks `particles/<pc|ps2|xbox|xbox_iii>/particle.cfg` and
  `particle.txd` through `CFileMgr::FindModFile` before setting anything. A missing pair leaves
  `bLoaded` false, logs the profile through `VCMOD_DIAG`, and keeps stock data active.
- `VCModParticleExActive()` is the switch AND a validated pair. New path getters
  `VCModParticleExConfigPath()` / `VCModParticleExTxdPath()` return nil unless active.
- `VCModParticleExTick()` loads on switch/profile change and re-probes only after a change; a failed
  pair is remembered per profile rather than stat-ed every frame.
- Deactivation removes live water drops (`CParticle::RemovePSystem`), clears `clearWaterDrop` and
  `numWaterDropOnScreen`.

### ReloadConfig / TXD wiring
- `cParticleSystemMgr::LoadParticleData` loads the validated profile config as a root-relative path
  (resolved through the mod overlay); the stock `DATA/PARTICLE.CFG` branch is unchanged otherwise.
- `CGame::LoadTextures` calls `VCModParticleExInit()` and loads the validated TXD into the stock
  `particle` slot, falling back to `MODELS/PARTICLE.TXD`.
- `VCModParticleExTick()` runs with the other mod ticks; `VCModParticleExShutdown()` runs with the
  RenderWare shutdown hooks.

### Droplet ownership
- `VCModParticleExDropletDecision(active, skyGfxOwns, type)` is true only for
  `PARTICLE_WATERDROP` when active and SkyGFX owns the droplets; blood drops are never touched.
- `Particle.cpp` uses it in the water-drop update loop (removes live drops) and in the spawn
  condition. No hook near blood drops.

### Harness
- `reVC/utils/test_vc_particleex.py` (13 tests): registry/config, validation-before-replacement,
  failed pair leaves stock, Active gate, four profile dirs, reset clearing drops/counter, tick
  change detection, manager config wiring and stock fallback, Game TXD/init/tick/shutdown wiring,
  water-only suppression, and a compiled droplet-rule test.
- Full harness from the workspace root: **`Ran 1007 tests … OK`**; `git diff --check` silent.

## Build / install
- **`vcmods build 952`**, built and installed into `~/Games/VC/reVC.app`.
- Built and installed UUIDs match: `13323CD0-248A-39C6-A8ED-F18293B7FBB2`;
  `codesign --verify --deep --strict` OK. No game session was running during install.

## Not done / not verified
- Fire, flamethrower and molotov parity hooks are still stubs (`VCModParticleExHandleFlameThrower`,
  `VCModParticleExHandleMolotov` return active; no call sites wired).
- Profile content itself is not parsed/validated, only the pair's presence; a malformed cfg still
  reaches the stock parser.
- The profile assets exist on disk (see below) but are not staged under
  `mods/foundry-world/particles/...`, so the active path has no in-game coverage; with the switch off
  or the pair missing, stock play is unchanged (harness-only coverage).
- No play check for any of 949/952, Project2DFX Task 1 included.

## Asset locations (corrected)
- Neons v5 release, extracted: `~/Downloads/Private & Shared/ViceCityNeons/Vice_City_Neons_v5/`
  (119 DFF, 1 TXD, `data/maps/neons/neons.{ide,ipl,col}`). The same payload sits untracked in
  `local-sources/ViceCityNeons/modloader/`, but its IDE/IPL/readme differ from the release copy; use
  the Downloads copy.
- ParticleEx VC, extracted: `~/Downloads/Private & Shared/VC.ParticleEx/` (`ParticleEx/PS2|XBOX|XBOX2`
  cfg+TXD pairs, `VCParticleEx.asi`, `VCParticleEx.ini` with `Particle=PS2`).
- Neither is installed into the game: `~/Games/VC/mods/mods.ini` lists only the five foundry/base
  mods and no `modloader.asi` exists in the install, so nothing of either reaches the running game
  until it is staged under `foundry-world`.

## Next steps
1. Acquire/import real Neons assets, write `mods/foundry-world/data/gta_vc.dat` from the planner and
   play-check signs/LODs/DualPass.
2. World Task 3 remaining: port fire/flamethrower/molotov parity and wire their call sites; parse
   the profile config enough to reject malformed data; play-check each profile and SkyGFX droplet
   transitions.
3. Wire `VCModNeonsUsesSinglePass` in `custompipes.cpp` once rendering Task 3 is stable.

## Files not to touch
- `~/Games/VC/` game data, `~/Library/Application Support/reVC/` saves/settings.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/`.
- `local-sources/*` are untracked snapshots; keep them out of commits.

## Paste-ready next-session prompt
Continue mod integration in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus the uncommitted
integration tree. Build **952** is built, codesigned, and installed; UUIDs match. Full harness
**1007 tests OK**. Done this session: fixed the Neons planner so every IDE is referenced in the
merged data file, it exposes `data/gta_vc.dat` + `neons.ide` matching the runtime probe, and a
cross-check test pins both; started World Task 3 — ParticleEx profile pair validation, manager
config path in `LoadParticleData`, particle TXD slot selection in `Game::LoadTextures`, tick/init/
shutdown wiring, and water-only droplet suppression with reset clearing live drops and
`numWaterDropOnScreen`. Still open: fire/flamethrower/molotov parity and call sites, malformed
profile rejection, real Neons/particle assets, and all play checks (Project2DFX Task 1 included).
Next: import real Neons assets and play-check, then finish ParticleEx fixes, then wire
`VCModNeonsUsesSinglePass`. Do not commit/mutate git, install while a session runs, or alter stock
game data.
