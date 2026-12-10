# TheModFoundry World and Particles Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Natively integrate Project2DFX, Vice City Neons, and ParticleEx while preserving stock behavior when disabled or assets are absent.

**Architecture:** New `vcmod*` modules own policy, registration, loading, diagnostics, and reset. Engine changes remain gated hook calls. Neons uses the existing overlay/import pipeline; TimeModels overflow is allocated only when required. ParticleEx selects exactly one data profile and coordinates screen droplets with SkyGFX.

**Tech Stack:** C++98, reVC/librw GL3 and D3D9, RenderWare, Python 3 `unittest`, existing `vcmod_test_support.run_cpp`, CMake/premake.

**Spec:** `docs/specs/2026-11-29-themodfoundry-integration-design.md`

## Global Constraints

- Engine baseline: `reVC` branch `vcmods`, HEAD `1fc71479`, with unrelated dirty files. No checkout, reset, clean, stash, commit, tag, push, or branch operation.
- Planning is offline. Execution may acquire only the exact approved source snapshots into `local-sources/`; it must not substitute newer or older code without a new review. Git mutations are forbidden in `reVC`; exact source-snapshot clones/checkouts under `local-sources/` are allowed.
- Feature-off means stock defaults, timing, allocations, logging, renderer state, and update order.
- Main agent owns shared engine hooks. Feature agents own only their new module and harness.
- Project2DFX Windows configuration must retain `[VCLIMITS] MemoryAvailable=auto`; never `2048`. Do not add LimitAdjuster to native reVC.
- Imported assets remain local overlays/loose mod files; never rewrite stock archives or saves.
- Every takeover saves/restores state. Missing assets disable only the affected feature with one named diagnostic.
- `foundry-world` is the only asset group used here. ParticleEx profile data lives under `mods/foundry-world/particles/`; no fifth manifest entry is added.
- New Python tests that import `scripts` must insert `Path(__file__).resolve().parents[2]` into `sys.path` before the import, so direct-file and discovery runs both work.
- Shared files are serialized: `re3.cpp`, registry, `Game.cpp`, `Particle.cpp`, and `custompipes.cpp` are edited only by the main agent after the owning feature module is reviewed.

## File Structure

Create:

- `reVC/src/extras/vcmodproject2dfx.h`
- `reVC/src/extras/vcmodproject2dfx.cpp`
- `reVC/src/extras/vcmodneons.h`
- `reVC/src/extras/vcmodneons.cpp`
- `reVC/src/extras/vcmodparticleex.h`
- `reVC/src/extras/vcmodparticleex.cpp`
- `scripts/foundry_neons.py`
- `reVC/utils/test_vc_project2dfx.py`
- `reVC/utils/test_vc_neons.py`
- `reVC/utils/test_vc_particleex.py`
- `local-sources/Project2DFX/`, `local-sources/ViceCityNeons/`, `local-sources/ParticleEx/` as untracked execution-only source snapshots.

Modify only through main-agent ownership:

- `reVC/src/core/FileLoader.cpp`
- `reVC/src/core/Streaming.cpp`
- `reVC/src/core/Game.cpp`
- `reVC/src/core/re3.cpp`
- `reVC/src/modelinfo/ModelInfo.cpp`
- `reVC/src/vehicles/Heli.cpp`
- `reVC/src/renderer/Coronas.cpp`
- `reVC/src/renderer/Shadows.cpp`
- `reVC/src/renderer/ParticleMgr.cpp`
- `reVC/src/renderer/Particle.cpp`
- `reVC/src/weapons/Weapon.cpp`
- `reVC/src/entities/Explosion.cpp`
- `reVC/src/extras/custompipes.cpp`
- `reVC/src/extras/vcmodpanelregistry.cpp`
- `gta-vc-dream-mod/UPSTREAM.md`

## Public Interfaces

```cpp
struct VCMod2DFXSample {
    uint8 type, flags, alpha;
    float size, range, dist, shadowSize;
    int32 hour;
    float wetRoads, brightness, lodScale, farClip;
};

struct VCMod2DFXPolicy {
    bool active;
    uint8 alpha;
    float radius, range, drawDist;
};

bool VCModProject2DFXEnabled(void);
int32 VCModProject2DFXDetail(void);
VCMod2DFXPolicy VCModProject2DFXEvaluate(
    const VCMod2DFXSample &sample, int32 detail);
bool VCModProject2DFXHandleLight(
    CEntity *entity, int32 effectIndex,
    const C2dEffect *effect, const CVector &pos);
bool VCModProject2DFXSearchlight(CHeli *heli);
void VCModProject2DFXOnEffectParsed(int32 modelId, const C2dEffect *effect);
void VCModProject2DFXOnModelParsed(
    int32 modelId, const char *name, const float *lodDistances);
void VCModProject2DFXOnModelUnloaded(int32 modelId);
void VCModProject2DFXInit(void);
void VCModProject2DFXTick(void);
void VCModProject2DFXReset(void);
void VCModProject2DFXShutdown(void);

struct VCModNeonsCapacity {
    int32 stock, required, overflow;
};

bool VCModNeonsAvailable(void);
VCModNeonsCapacity VCModNeonsCapacityReport(void);
bool VCModNeonsRegisterModel(int32 modelId, const char *name);
bool VCModNeonsUsesSinglePass(int32 modelId);
CTimeModelInfo *VCModNeonsAllocTimeModel(void);
void VCModNeonsShutdownTimeModels(void);
void VCModNeonsOnIdeLoaded(const char *filename);
void VCModNeonsInit(void);
void VCModNeonsReset(void);
void VCModNeonsShutdown(void);

enum eVCModParticleExProfile {
    VCMOD_PARTICLEEX_PC,
    VCMOD_PARTICLEEX_PS2,
    VCMOD_PARTICLEEX_XBOX,
    VCMOD_PARTICLEEX_XBOX_III
};

bool VCModParticleExConfigured(void);
bool VCModParticleExActive(void);
eVCModParticleExProfile VCModParticleExProfile(void);
bool VCModParticleExLoad(
    const char *root, eVCModParticleExProfile profile);
bool VCModParticleExDropletDecision(
    bool active, bool skyGfxOwns, tParticleType type);
bool VCModParticleExHandleFlameThrower(CVector pos, CVector dir);
bool VCModParticleExHandleMolotov(
    CVector &ground, bool &foundGround, bool &dontExplode);
bool VCModParticleExSuppressParticle(tParticleType type);
void VCModParticleExOnParticleAdded(
    tParticleType type, const CVector &pos, CEntity *entity);
void VCModParticleExInit(void);
void VCModParticleExTick(void);
void VCModParticleExReset(void);
void VCModParticleExShutdown(void);
```

Script interface:

- `plan_neons_import(files: dict[str, bytes]) -> dict` returns uppercased streamed names, loose COL/IDE/IPL/DAT outputs, time-model count, and rejected duplicates.

Reset contracts:

- Project2DFX unregisters only its corona IDs, frees matching static shadows, and clears model/pool/searchlight state.
- Neons clears registration/pass policy but never frees live model objects; overflow objects are shut down after `CModelInfo::ShutDown`.
- ParticleEx removes its live particle systems, restores the saved stock manager array/counters, clears suppression/fix state, deactivates runtime behavior, and queues a safe stock asset reload.
- Persisted configuration is unchanged by reset.

---

### Task 0: Acquire exact source snapshots and define configuration

**Files:**

- Create: `local-sources/Project2DFX/`, `local-sources/ViceCityNeons/`, `local-sources/ParticleEx/` as untracked source snapshots.
- Modify: `reVC/src/extras/vcmodpanelregistry.cpp`
- Modify: `reVC/src/core/re3.cpp`
- Modify: `gta-vc-dream-mod/UPSTREAM.md`
- Create: `reVC/utils/test_vc_project2dfx.py`

**Interfaces:**

- Consumes: exact approved commits, current registry schema.
- Produces: source snapshot hashes, `Project2DFX=1`, `Project2DFXDetail=1` clamped `0..2`, `ParticleEx=1`, and `ParticleExProfile=0` clamped `0..3`.

- [ ] **Step 1: Acquire or verify exact snapshots**

```bash
git -C local-sources/Project2DFX rev-parse HEAD
git -C local-sources/ViceCityNeons rev-parse HEAD
git -C local-sources/ParticleEx rev-parse HEAD
```

Expected: `0d16c6bb155f4a5fee55f9e82d03c9f343db2324`, `9839264a74c7822c5620a1089bca29acbc112773`, and `0f02ea63c09e5a07f92d5e05783e26249a917102`. If a snapshot is absent, acquire that exact commit before continuing:

```bash
mkdir -p local-sources
git clone --no-checkout https://github.com/ThirteenAG/III.VC.SA.IV.Project2DFX local-sources/Project2DFX
git -C local-sources/Project2DFX checkout --detach 0d16c6bb155f4a5fee55f9e82d03c9f343db2324
git clone --no-checkout https://github.com/ThirteenAG/ViceCityNeons local-sources/ViceCityNeons
git -C local-sources/ViceCityNeons checkout --detach 9839264a74c7822c5620a1089bca29acbc112773
git clone --no-checkout https://github.com/Fire-Head/ParticleEx local-sources/ParticleEx
git -C local-sources/ParticleEx checkout --detach 0f02ea63c09e5a07f92d5e05783e26249a917102
```

Do not run upstream installers or execute binaries.

- [ ] **Step 2: Write failing registry/config tests**

```python
from pathlib import Path
import re


def test_switches_and_windows_limit():
    registry = Path("reVC/src/extras/vcmodpanelregistry.cpp").read_text()
    startup = Path("reVC/src/core/re3.cpp").read_text()
    for key in ("Project2DFX", "Project2DFXDetail", "ParticleEx", "ParticleExProfile"):
        assert registry.count(f'"{key}"') == 1
        assert f'"{key}"' in startup
    for ini in Path("gta-vc-dream-mod").rglob("*.ini"):
        text = ini.read_text()
        if "MemoryAvailable" in text:
            assert re.search(r"MemoryAvailable\s*=\s*auto", text, re.I)
            assert not re.search(r"MemoryAvailable\s*=\s*2048", text, re.I)
```

- [ ] **Step 3: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_project2dfx.py -v
```

Expected: registry assertions fail.

- [ ] **Step 4: Add rows and provenance**

Add the four rows with one reader, writer, panel row, and debug row each. Neons gains no redundant switch. Record all three source commits in `UPSTREAM.md`. Read the exact local source and record 2DFX night/radius/detail equations, pool-model/LOD table, searchlight policy, Neons `tobj` count/artifact model names/IPL coordinates, and ParticleEx profile hashes/manager differences/fire/flamethrower/molotov hunks.

- [ ] **Step 5: Run tests and review**

```bash
python3 reVC/utils/test_vc_project2dfx.py -v
python3 reVC/utils/test_vc_panel_info.py -v
```

Expected: all tests pass; source spike notes are complete and reviewed before Task 1.

---

### Task 1: Project2DFX native policy

**Files:**

- Create: `reVC/src/extras/vcmodproject2dfx.h`
- Create: `reVC/src/extras/vcmodproject2dfx.cpp`
- Create: `reVC/utils/test_vc_project2dfx.py`
- Main modifies: `reVC/src/core/FileLoader.cpp`, `reVC/src/vehicles/Heli.cpp`, `reVC/src/core/Streaming.cpp`, `reVC/src/renderer/Coronas.cpp`, `reVC/src/renderer/Shadows.cpp`, `reVC/src/core/Game.cpp`.

**Interfaces:**

- Consumes: native `C2dEffect` parsing, corona/shadow registries, model LOD data, helicopter searchlight block.
- Produces: all `VCModProject2DFX*` functions and owned corona/shadow/model/pool/searchlight state.

- [ ] **Step 1: Write failing hook/policy tests**

```python
from pathlib import Path


def test_hooks_are_gated():
    loader = Path("reVC/src/core/FileLoader.cpp").read_text()
    coronas = Path("reVC/src/renderer/Coronas.cpp").read_text()
    assert "VCModProject2DFXOnEffectParsed" in loader
    assert "VCModProject2DFXHandleLight" in coronas
    assert "VCModProject2DFXEnabled" in coronas
```

```cpp
VCMod2DFXSample s = {};
s.type = LIGHT_ON_NIGHT;
s.alpha = 128;
s.size = 2.0f;
s.dist = 100.0f;
s.hour = 20;
s.brightness = 1.0f;
s.lodScale = 1.0f;
s.farClip = 500.0f;
VCMod2DFXPolicy p = VCModProject2DFXEvaluate(s, 1);
assert(p.active && p.alpha == 128 && p.radius == 2.0f);
s.hour = 12;
assert(!VCModProject2DFXEvaluate(s, 1).active);
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_project2dfx.py -v
```

Expected: hook/policy assertions fail.

- [ ] **Step 3: Implement native 2DFX policy**

Observe native parsing after `Load2dEffect`; branch before stock `EFFECT_LIGHT` handling and preserve non-light effects. Use `effect->col.a`, `light.size`, pinned night rules, detail/distance policy, point lights, fog, and static shadows. Wrap only the helicopter searchlight block. Apply pinned pool/LOD policy through model-registration hooks; never resize `CPools`.

- [ ] **Step 4: Implement streaming/reset ordering**

Call `VCModProject2DFXOnModelUnloaded(id)` before `DeleteRwObject`; invalidate coronas/shadows before texture destruction. Tick after camera processing and before `CCoronas::Update`. Disabled hooks return before allocation/registration.

- [ ] **Step 5: Run tests and review**

```bash
python3 reVC/utils/test_vc_project2dfx.py -v
```

Expected: all tests pass, including 100 toggle/reload cycles, night alpha/radius, distance/detail, pool LODs, searchlights, streamed traffic, shadows, zero feature-off registrations, and `MemoryAvailable=auto`.

- [ ] **Step 6: Play checkpoint**

Check night coronas, distant light pools, searchlights, shadows, streamed traffic, day/night/rain transitions, and clean feature-off restoration.

---

### Task 2: Vice City Neons import and capacity

**Files:**

- Create: `reVC/src/extras/vcmodneons.h`
- Create: `reVC/src/extras/vcmodneons.cpp`
- Create: `scripts/foundry_neons.py`
- Create: `reVC/utils/test_vc_neons.py`
- Main modifies: `reVC/src/core/FileLoader.cpp`, `reVC/src/modelinfo/ModelInfo.cpp`, `reVC/src/core/Game.cpp`, `reVC/src/extras/custompipes.cpp`.

**Interfaces:**

- Consumes: Neons v5 assets, foundation `foundry-world` overlay/merge plan, stock TimeModels.
- Produces: all `VCModNeons*` functions, `plan_neons_import`, overflow TimeModels, and per-model single-pass policy.

- [ ] **Step 1: Write failing import tests**

```python
from scripts.foundry_neons import plan_neons_import


def test_ide_import_and_duplicate_rejection():
    files = {
        "neon.dff": b"dff",
        "neon.txd": b"txd",
        "neons.ide": b"objs\n1 neon.dff neon.txd 1 300 0\nend\n",
    }
    plan = plan_neons_import(files)
    assert plan["streamed"] == ["NEON.DFF", "NEON.TXD"]
    assert plan["time_models"] == 0
    try:
        plan_neons_import({"NEON.DFF": b"a", "neon.dff": b"b"})
    except ValueError:
        pass
    else:
        raise AssertionError("case-folded duplicate accepted")
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_neons.py -v
```

Expected: import failure because `scripts.foundry_neons` does not exist.

- [ ] **Step 3: Implement the importer**

DFF/TXD enter `foundry-world`; COL remains loose and is referenced by merged `COLFILE`; IDE/IPL directives merge into a mod-owned `data/gta_vc.dat` with recorded winners. Reject executables, traversal, whole `gta3.img`, duplicate case-folded names/IDs, and undeclared replacements.

- [ ] **Step 4: Implement runtime capacity and pass policy**

Register imported object/time-object names. Use stock 385 TimeModels first, then module-owned overflow only when Neons is available. Hook shutdown after stock TimeModels cleanup. Expose `VCModNeonsUsesSinglePass`; when true and SkyGFX `DualPass=1`, force one pass for that model only. The main agent applies this hook after rendering Task 3 is stable.

- [ ] **Step 5: Run tests and review**

```bash
python3 reVC/utils/test_vc_neons.py -v
```

Expected: all tests pass at capacity boundaries, with no overflow when assets are absent, no duplicate IDs, correct LOD transitions, and clean shutdown.

- [ ] **Step 6: Play checkpoint**

Check signs/buildings, LODs, roads/reflections, Malibu Club entrance, collision, day/night signs, `DualPass=1`, and no-overlay stock behavior.

---

### Task 3: ParticleEx profiles, fixes, and droplets

**Files:**

- Create: `reVC/src/extras/vcmodparticleex.h`
- Create: `reVC/src/extras/vcmodparticleex.cpp`
- Create: `reVC/utils/test_vc_particleex.py`
- Main modifies: `reVC/src/core/Game.cpp`, `reVC/src/renderer/ParticleMgr.cpp`, `reVC/src/renderer/Particle.cpp`, `reVC/src/weapons/Weapon.cpp`, `reVC/src/entities/Explosion.cpp`.

**Interfaces:**

- Consumes: ParticleEx 1.1b profile data, existing particle manager/config loader, `VCModSkyGfxOwnsDroplets`.
- Produces: all `VCModParticleEx*` functions, one active profile, validated manager replacement, fixes, and droplet suppression.

- [ ] **Step 1: Write failing exclusivity/ownership tests**

```python
from pathlib import Path


def test_single_profile_and_droplet_hook():
    header = Path("reVC/src/extras/vcmodparticleex.h").read_text()
    particle = Path("reVC/src/renderer/Particle.cpp").read_text()
    assert "VCMOD_PARTICLEEX_XBOX_III" in header
    assert "VCModParticleExSuppressParticle" in particle
    assert "VCModSkyGfxOwnsDroplets" in header
```

```cpp
assert(!VCModParticleExDropletDecision(false, true, PARTICLE_WATERDROP));
assert(VCModParticleExDropletDecision(true, true, PARTICLE_WATERDROP));
assert(!VCModParticleExDropletDecision(true, true, PARTICLE_BLOODDROP));
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_particleex.py -v
```

Expected: interface/hook assertions fail.

- [ ] **Step 3: Implement profile loading**

One enum selects `mods/foundry-world/particles/{pc,ps2,xbox,xbox_iii}/particle.cfg` and `particle.txd`. Validate the complete selected pair before replacing the saved stock manager array. Hook TXD selection before `CParticle::Initialise` and manager loading in `ReloadConfig`. Malformed/missing profiles leave stock active and name the missing/invalid file.

- [ ] **Step 4: Implement fixes and droplet ownership**

Port pinned fire/flamethrower/molotov behavior behind `VCModParticleExActive`; keep stock call sites unchanged when off. Central droplet suppression returns true only for `PARTICLE_WATERDROP` when `VCModSkyGfxOwnsDroplets()` is true; blood droplets remain independent. Reset clears existing water drops and `numWaterDropOnScreen`.

- [ ] **Step 5: Run tests and review**

```bash
python3 reVC/utils/test_vc_particleex.py -v
```

Expected: all tests pass for each profile exclusively, malformed data, fire/flamethrower/molotov, water/blood droplets, SkyGFX ownership transitions, 100 reload cycles, and zero profile file access when disabled.

- [ ] **Step 6: Play checkpoint**

Check every profile, fire/flamethrower/molotov, water/blood droplets, SkyGFX ownership transitions, and stock fallback.

---

### Task 4: Regression, build, install, and Dock verification

**Files:**

- Modify: `reVC/utils/test_vc_project2dfx.py`
- Modify: `reVC/utils/test_vc_neons.py`
- Modify: `reVC/utils/test_vc_particleex.py`

**Interfaces:**

- Consumes: Tasks 0–3, rendering droplet contract, foundation overlays.
- Produces: full regression evidence, signed installed build, Dock smoke result, Windows status, and handoff.

- [ ] **Step 1: Run focused and full suites**

```bash
python3 reVC/utils/test_vc_project2dfx.py -v
python3 reVC/utils/test_vc_neons.py -v
python3 reVC/utils/test_vc_particleex.py -v
python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py' -v
git -C reVC diff --check
```

Expected: all harnesses pass; `git diff --check` is silent.

- [ ] **Step 2: Verify feature-off stock tests**

Confirm zero feature registrations/allocations, stock corona/shadow/particle counts, no Neons overflow, no profile file access, unchanged update order, and no extra logs.

- [ ] **Step 3: Build, sign, install, and compare**

```bash
scripts/build.sh
codesign --verify --deep --strict reVC/build/src/reVC.app
if pgrep -f "reVC.app/Contents/MacOS/reVC" >/dev/null; then exit 1; fi
scripts/install.sh
dwarfdump --uuid reVC/build/src/reVC.app/Contents/MacOS/reVC
dwarfdump --uuid "$GAME_DIR/reVC.app/Contents/MacOS/reVC"
codesign --verify --deep --strict "$GAME_DIR/reVC.app"
```

Expected: signatures verify, no game process is running, UUIDs match.

- [ ] **Step 4: Dock and Windows review**

Launch through `$GAME_DIR/Vice City Mods.app`; run the full day/night/rain/streaming/reload matrix. On Windows use the frontend/audio plan's Task 12 package command with `$WIN_EXE` and `$PACKAGE_OUT`, run packaged `Play.bat`, and inspect `reVC.log`. Confirm any Project2DFX Windows configuration retains `MemoryAvailable=auto`.

- [ ] **Step 5: Final checkpoint**

Record HEAD, dirty paths, installed UUID, test evidence, overlay hashes, open play checks, and files not to touch. Do not call gameplay fixed before user confirmation.

## Definition of Done

- Project2DFX coronas, distance/detail, pools, searchlights, shadows, and streaming pass automated and play checks.
- Neons assets, capacity, LODs, collision, and dual-pass compatibility pass automated and play checks.
- ParticleEx profiles, fixes, and droplet ownership pass automated and play checks.
- Feature-off paths allocate/register nothing and preserve stock update order/logging.
- Repeated toggles/reloads leave no corona, shadow, model, particle, or TimeModel leaks.
- The Dock launcher runs the signed installed build.
- No stock game archive or save data is modified.
- No unrequested git action is taken.
