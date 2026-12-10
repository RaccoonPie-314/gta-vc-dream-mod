# Handoff — 2026-12-03 — World Task 2: Neons importer and runtime capacity

## Repo state
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the uncommitted integration tree.
- No git action taken: no commit, stage, branch, tag, push, reset, checkout, clean, or stash.
- Untracked snapshots remain in `local-sources/Project2DFX|ViceCityNeons|ParticleEx`.
  The ViceCityNeons snapshot is repository docs only; the release archive is not present locally, so
  no neon asset was imported or installed this session.

## What shipped this session

### 1. Pure importer — `scripts/foundry_neons.py`
- `plan_neons_import(files, base_dat=None, stock_ids=None, stock_names=None,
  declared_replacements=None)` validates a `{name: bytes}` map and returns:
  `streamed` (DFF/TXD, upper-case), `loose` (COL), `ide`/`ipl`, `sections`, `time_models`,
  `dat_lines`, `dat` (merged text), `winners`, `ids`.
- Refuses: non-bare names and `..`, hidden files, case-folded duplicates, executables/archives,
  stock archives (`gta3.img`, `gta_vc.dat`, `cuts.img`, `ped.ifp`, …), unknown suffixes,
  duplicate model IDs or names, and replacements of stock IDs/names unless declared.
- The mod-owned data file is a merge: every stock `base_dat` line is preserved and the Neons
  `IDE`/`IPL`/`COLFILE` directives are inserted before `EXIT`. No stock archive is rewritten.

### 2. Runtime capacity — `reVC/src/extras/vcmodneons.{h,cpp}`
- Availability is the imported `mods/foundry-world/data/neons.dat`, or the module's own
  `neons.ide` being parsed; with neither present nothing is allocated, marked or shut down.
- `VCModNeonsOnIdeLoaded` claims the IDE by basename (case-insensitive); every other IDE clears it.
- `VCModNeonsRegisterModel` marks neon models (also the single-pass set);
  `VCModNeonsNoteTimeModel` counts TOBJ lines; capacity reports `{stock=TIMEMODELSIZE,
  required, overflow}`.
- `VCModNeonsAllocTimeModel` hands out one of 64 module-owned `CTimeModelInfo` slots, only after
  the stock 385-slot store is full and only when the content is present. Pure helpers
  `VCModNeonsCapacityFor` and `VCModNeonsOverflowAllowed` carry the rules and are compiled by the
  harness.
- `VCModNeonsShutdownTimeModels` shuts the overflow slots down after the stock store.

### 3. Engine hooks (hook calls only)
- `FileLoader.cpp`: `VCModNeonsOnIdeLoaded(filename)` at the top of `LoadObjectTypes`;
  `VCModNeonsRegisterModel(id, model)` after `MatchModelString` in `LoadObject` and
  `LoadTimeObject`; `VCModNeonsNoteTimeModel()` in `LoadTimeObject`.
- `ModelInfo.cpp`: `VCModNeonsInit()` in `Initialise`; `AddTimeModel` checks the stock store first
  and only then asks the module; `ShutDown` calls `VCModNeonsShutdownTimeModels()` after the stock
  TimeModel loop and before the stores are cleared.
- `custompipes.cpp` is untouched: the single-pass consumer belongs to rendering Task 3, per plan.

### 4. Harness
- `reVC/utils/test_vc_neons.py`: 17 tests — importer names/counts, time objects, case-fold
  duplicates, traversal, stock archives, executables, duplicate IDs, undeclared/declared
  replacements, merged data ordering and winners, loader/IDE hook placement, stock-before-overflow
  ordering, shutdown ordering, deferred single-pass wiring, and compiled capacity boundaries.
- Full harness from the workspace root: **`Ran 990 tests … OK`**.
- `git diff --check` silent.

### 5. Build / install
- **`vcmods build 949`**, built and installed into `~/Games/VC/reVC.app`.
- Built and installed UUIDs match: `E663889F-ABE4-3C9C-90F0-99B68C727658`;
  `codesign --verify --deep --strict` OK. No game session was running during install.

## Not verified / blocked
- No neon assets were installed (release archive absent locally), so the importer was not run
  against the real package and the runtime path has no in-game coverage.
- No play check. With no `data/neons.dat`, the module's presence probe fails and stock play is
  unchanged; that fallback is covered by the harness only.
- Project2DFX Task 1 still awaits its play check on 949 (switch off, then detail 1/2).

## Next steps
1. Acquire the exact ViceCityNeons v5 release archive, run `plan_neons_import` over it, write the
   merged `mods/foundry-world/data/gta_vc.dat` plus `data/neons.ide|ipl` and loose COL, then
   play-check signs/buildings/LODs/Malibu entrance with stock `DualPass=1`.
2. World Task 3 (ParticleEx): profile pair validation under
   `mods/foundry-world/particles/{pc,ps2,xbox,xbox_iii}/`, manager load path in `ReloadConfig`, TXD
   selection before `CParticle::Initialise`, droplet suppression hook, reset of
   `numWaterDropOnScreen`, then fire/flamethrower/molotov parity.
3. Wire `VCModNeonsUsesSinglePass` in `custompipes.cpp` once rendering Task 3 is stable.

## Files not to touch
- `~/Games/VC/` game data, `~/Library/Application Support/reVC/` saves/settings.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/`.
- `local-sources/*` are untracked snapshots; keep them out of commits.

## Paste-ready next-session prompt
Continue mod integration in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus the uncommitted
integration tree. Build **949** is built, codesigned, and installed; UUIDs match. Full harness
**990 tests OK**. Done this session: World Task 2 — pure Neons importer (`scripts/foundry_neons.py`,
validated DFF/TXD/COL/IDE/IPL members, duplicate/traversal/executable/stock-archive/undeclared-
replacement rejection, merged `gta_vc.dat` before `EXIT`) and runtime capacity
(`vcmodneons.{h,cpp}`: own-IDE claim, neon/single-pass marking, stock 385 TimeModels before 64
module-owned overflow slots, shutdown after the stock store, loader/ModelInfo hooks). The
single-pass consumer in `custompipes.cpp` is deliberately deferred to rendering Task 3. No neon
release assets are present locally, so nothing was imported and nothing is play-checked. Next:
import the real ViceCityNeons release and play-check signs/LODs/DualPass, then World Task 3
(ParticleEx profiles, droplet ownership, fire/flamethrower/molotov), then wire
`VCModNeonsUsesSinglePass`. Project2DFX Task 1 still awaits its play check. Do not commit/mutate git,
install while a session runs, or alter stock game data.
