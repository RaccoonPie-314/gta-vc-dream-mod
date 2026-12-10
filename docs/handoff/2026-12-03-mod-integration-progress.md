# Handoff — 2026-12-03 — World Task 0 config + Task 1 Project2DFX light policy

## Repo state
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the uncommitted integration tree.
- No git action taken: no commit, stage, branch, tag, push, reset, checkout, clean, or stash.
- Upstream source snapshots live in **untracked** `local-sources/` at the workspace root (not in
  `reVC/`, not committed): `Project2DFX` (`0d16c6bb…`), `ViceCityNeons` (`9839264a…`),
  `ParticleEx` (`0f02ea63…`), each `git rev-parse HEAD` verified against the plan pins.

## What shipped this session

### 1. World Task 0 — registered switches as real, clamped, persisted config
- `reVC/src/extras/vcmodpanelregistry.cpp`
  - Globals: `bVCModProject2DFX` (false), `nVCModProject2DFXDetail` (1, clamp `0..2`),
    `bVCModParticleEx` (false), `nVCModParticleExProfile` (0, clamp `0..3`).
  - Four `VCMOD_SETTING(...)` rows at indices **28–31** (settings array now 32).
  - Two cycle defs + getters/setters/labels; four `VCMOD_PAGE_WORLD` rows; four debug entries.
- `reVC/src/extras/vcmodpanelinternal.h` — externs.
- `reVC/src/core/re3.cpp` — four `ReadIniIfExists("VC Mods", …)` startup readers.
- `vcmodproject2dfx.cpp` / `vcmodparticleex.cpp` — read registry values; no private statics.

### 2. World Task 1 (bounded) — Project2DFX native light policy, default off
- `reVC/src/extras/vcmodproject2dfx.{h,cpp}`
  - Real `VCModProject2DFXEvaluate`: feature-off early return; VC night window `hour > 18 || hour < 7`;
    `*_NIGHT` types gated on night (flicker-night also honours `WetRoads > 0.5`); detail clamps
    `0..2`; distance factors `{1.0, 1.5, 2.0}`; `farClip` caps; alpha falls back to 255 when the
    effect's colour alpha is 0.
  - `VCModProject2DFXHandleLight(..., VCMod2DFXPolicy *out)` fills a sample from `effect`,
    `CClock`, `CWeather`, `CTimeCycle`, and caps distance at the model's own LOD when known.
  - Per-model LOD storage (`aModelLod`), `OnModelParsed` / `OnModelUnloaded`, init/reset clearing.
- `reVC/src/renderer/Coronas.cpp` — the stock light-on decision, point light and fog are untouched;
  only inside `if(lightOn)` does the policy override corona size/distance/alpha. Feature off or
  detail 0 means the exact stock call.
- `reVC/src/core/FileLoader.cpp` — moved `VCModProject2DFXOnEffectParsed` to **after** the effect is
  fully parsed (it was called on an uninitialised effect), and calls `OnModelParsed` at the three
  `SetLodDistances` sites.
- `reVC/src/core/Streaming.cpp` — calls `OnModelUnloaded(id)` before `DeleteRwObject`.

### 3. SkyGFX finding (not changed, recorded)
- The SkyGFX panel defaults are exactly the gist's `skygfx.ini` (replaceDefaultPipeline=1,
  carPipe=1, worldPipe=1, ps2light/water=1, dualPass=1, backface=1, neoWaterDrops=1, envMapSize=512,
  seamFix=0, YCbCr/luma/Cb/Cr defaults, …). `MIPMAPPING`/`SHARP TRAILS` are the gist's separate
  ViceMips/Sharp Trails mods.
- **Copied ≠ applied:** only env-map size, Neo droplet ownership and YCbCr postfx are read by the
  renderer. `CAR PIPE`, `WORLD PIPE`, `REPLACE PIPE`, `PS2 LIGHT`, `PS2 WATER`, `DUAL PASS`,
  `NO BACKFACE`, `SEAM FIX`, `DONT NAG`, `NO CARCOL TEX`, MatFX blend/texgen are stored but no live
  path consumes them; reVC selects the vehicle pipe with its own `VehiclePipeSwitch`. Wiring them is
  rendering-plan Tasks 3–5 and needs a play check.

### 4. Harness + build
- `reVC/utils/test_vc_project2dfx.py` now has 10 tests: config surface + a compiled policy test that
  extracts the real `Evaluate`/helpers and pins night/detail/farClip/alpha rules, plus hook-placement
  checks (Coronas gating, effect parsed after fill, model hooks, feature-off early return).
- Full harness: **`Ran 969 tests … OK`**.
- Build **`vcmods build 945`**, installed into `~/Games/VC/reVC.app`. Built and installed UUIDs
  match: `AD3459D2-C2CE-3056-8AB8-192831441AE7`; `codesign --verify --deep --strict` OK.

## Not done in Task 1 (explicitly deferred)
- Helicopter searchlight wrap (`Heli.cpp`) and static-shadow policy (`Shadows.cpp`).
- Pool/LOD policy beyond the per-model distance cap; no `CPools` resize (none planned).
- Corona/shadow invalidation ordering before texture destruction, and `Tick` scheduling before
  `CCoronas::Update`.
- Everything above is behind `bVCModProject2DFX` (default **off**), so stock play is unchanged
  until the switch is turned on.

## Still open / blocked
- SkyGFX pipeline wiring (Tasks 3–5) — needs play check.
- Deep Project2DFX searchlight/shadows/pool policy; Neons import; ParticleEx profiles.
- Menu Map 8×8 tiles (needs gap approval + play check).
- `foundry-ui` overlay staged but not applied; HD Fonts/fronten1 downloads blocked.

## Files not to touch
- `~/Games/VC/` game data, `~/Library/Application Support/reVC/` saves/settings.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/`.
- `local-sources/*` are untracked snapshots; keep them out of commits.

## Next steps
1. Play-check build 945 with `Project2DFX` off (stock must be identical), then on at detail 1 and 2
   at night/wet/day to confirm only corona reach/alpha changes.
2. Finish Task 1: wrap the helicopter searchlight block and the static-shadow path; schedule
   `VCModProject2DFXTick`; add invalidation before texture destruction.
3. Then Task 2 (Neons) and Task 3 (ParticleEx profiles).
4. Separately, wire the SkyGFX pipeline switches (rendering Tasks 3–5).

## Paste-ready next-session prompt
Continue mod integration in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus the uncommitted
integration tree. Build **945** is built, codesigned, and installed; UUIDs match. Full harness
**969 tests OK**. Done this session: World Task 0 (Project2DFX/Detail/ParticleEx/Profile registered,
clamped, persisted, WORLD rows + debug entries) and a bounded Task 1 (native Project2DFX light
policy: night window, wet-road flicker, detail distance factors, alpha fallback, model-LOD cap,
Coronas widens only stock-lit lights, effect hook moved after parse, model unload hook). All of Task
1 is behind `bVCModProject2DFX` (default off). Untracked snapshots are in
`local-sources/Project2DFX|ViceCityNeons|ParticleEx`. Next: play-check 945 with the switch off then
on, finish Task 1 (Heli searchlight wrap, Shadows static shadows, Tick + invalidation ordering), then
Neons/ParticleEx. SkyGFX defaults match the gist but its pipeline switches are still unwired
(rendering Tasks 3–5). Do not commit/mutate git, install while a session runs, or alter stock game
data.
