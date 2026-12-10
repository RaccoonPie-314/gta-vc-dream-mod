# Handoff — 2026-12-03 — Project2DFX Task 1 finished (searchlight, static shadows, tick, invalidation)

## Repo state
- Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the uncommitted integration tree.
- No git action taken: no commit, stage, branch, tag, push, reset, checkout, clean, or stash.
- Untracked snapshots remain in `local-sources/Project2DFX|ViceCityNeons|ParticleEx`.

## What shipped this session

### 1. Helicopter searchlight wrap (`Heli.cpp`, module)
- `VCModProject2DFXSearchlight(CHeli*)` now returns true only when the feature is on, detail is above 0,
  and the heli's light is actually lit. It records that heli's own LOD distance as the ceiling.
- New `VCModProject2DFXSearchlightDistance(stock)` scales the stock shadow reach (50) and corona reach
  (60) by the shared detail factor and caps at the heli's LOD. It never returns less than stock.
- `CHeli::PreRenderAlways` computes both distances once inside the existing lit-block; with the
  feature off they are the stock 50/60 and both calls are byte-for-byte the old ones. The rear light
  and every other heli behaviour stay outside the wrap.

### 2. Static shadows
- `CShadows::StoreStaticShadow` multiplies `fDrawDistance` by the detail factor through
  `VCModProject2DFXShadowDistance`. This covers traffic lights, pickup lights and 2dfx light shadows
  in one place. Zero (the stock "always draw" sentinel) stays zero; off and detail 0 return stock.

### 3. Tick + invalidation ordering
- `CGame::Main` (via `CCoronas` block) calls `VCModProject2DFXTick()` after the mod ticks and camera
  processing and before `CCoronas::DoSunAndMoon()` / `CCoronas::Update()`. The tick clears the
  per-frame searchlight ceiling so a heli that stops lighting (or a switch turned off mid-game)
  cannot leave a stale cap.
- `CCoronas::Shutdown` and `CShadows::Shutdown` call `VCModProject2DFXInvalidate()` before the first
  `RwTextureDestroy`, dropping all model/searchlight references.
- `VCModProject2DFXInit()` runs at renderware init (`main.cpp`); `VCModProject2DFXShutdown()` runs in
  `CGame::ShutdownRenderWare`.
- `VCModProject2DFXOnModelUnloaded` now only decrements the model count for a model that was tracked,
  and clears its LOD entry.
- Parity guard: a far-clip (light) or LOD cap (searchlight) may never pull the reach below stock.

### 4. Harness
- `reVC/utils/test_vc_project2dfx.py`: 14 tests. New checks: shadow distance factors/clamps/zero,
  far-clip never shrinks stock, searchlight wrap placement (gate before shadow and corona, rear light
  outside), static-shadow distance applied before the cull, invalidation before texture destruction,
  tick ordering after the mod ticks/camera and before `CCoronas::Update`.
- Full harness from the workspace root: **`Ran 973 tests … OK`**.
- `git diff --check` silent.

### 5. Build / install
- **`vcmods build 948`**, built and installed into `~/Games/VC/reVC.app`.
- Built and installed UUIDs match: `2B26BD30-AC1E-3861-8FD5-D4B97D33640C`;
  `codesign --verify --deep --strict` OK on both.
- No game session was running during install.

## Not verified
- No play check was run. Searchlight reach, static-shadow reach, day/night/wet transitions, and the
  feature-off path still need the owner's play confirmation on 948.

## Still open
- World Task 2 (Vice City Neons) and Task 3 (ParticleEx profiles) untouched.
- SkyGFX pipeline switches still unwired (rendering Tasks 3–5).
- SkyGFX defaults match the gist; only env-map size, droplet ownership and YCbCr are live.

## Files not to touch
- `~/Games/VC/` game data, `~/Library/Application Support/reVC/` saves/settings.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/`.
- `local-sources/*` are untracked snapshots; keep them out of commits.

## Next steps
1. Play-check 948 with `Project2DFX` off (stock must be identical), then detail 1 and 2 at night, in
   rain and by day; watch heli searchlights and traffic-light/2dfx shadow reach.
2. Start World Task 2 (Neons importer + capacity) and Task 3 (ParticleEx profiles).
3. Separately, wire the SkyGFX pipeline switches (rendering Tasks 3–5) when the render plan reaches them.

## Paste-ready next-session prompt
Continue mod integration in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus the uncommitted
integration tree. Build **948** is built, codesigned, and installed; UUIDs match. Full harness
**973 tests OK**. Done this session: Project2DFX Task 1 finished — helicopter searchlight wrap with
detail-scaled reach capped by the heli's LOD, static-shadow reach through one `StoreStaticShadow`
hook, `VCModProject2DFXTick` before `CCoronas::Update`, invalidation before corona/shadow texture
destruction, init/shutdown wiring, and a stock-parity guard so caps never shrink stock reach. All of
it is behind `bVCModProject2DFX` (default off). Untracked snapshots are in
`local-sources/Project2DFX|ViceCityNeons|ParticleEx`. Next: play-check 948 with the switch off then
on at detail 1/2 (night, rain, day, heli searchlight, static shadows), then World Task 2 (Neons) and
Task 3 (ParticleEx). SkyGFX defaults match the gist but its pipeline switches are still unwired
(rendering Tasks 3–5). Do not commit/mutate git, install while a session runs, or alter stock game
data.
