# TheModFoundry Rendering Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Natively integrate ViceMips v1.1 Fixed, Sharp Trails v2.0a, and SkyGFX v3.0b without changing stock behavior when disabled.

**Architecture:** Reuse reVC's existing custom pipelines, `CPostFX`, MatFX, GS alpha emulation, and `ScreenDroplets`. New `vcmod*` modules own policy, configuration, fallback, diagnostics, and reset; engine changes remain hook-only. SkyGFX is delivered as pipeline/alpha, MatFX/water, and Neo/post-FX tasks.

**Tech Stack:** C++98, reVC/librw GL3 and D3D9, RenderWare rasters/pipelines, Python harnesses using `vcmod_test_support.run_cpp`, CMake/premake, existing GLSL/HLSL shader flow.

**Spec:** `docs/specs/2026-11-29-themodfoundry-integration-design.md`

## Global Constraints

- Engine baseline: `reVC` branch `vcmods`, HEAD `1fc71479`, with 45 modified and six untracked unrelated files. No checkout, reset, clean, stash, commit, tag, push, or branch operation.
- Game data and save settings are read-only; imported assets remain local overlays.
- Feature-off means stock defaults, timing, allocation, filtering, pipelines, and logging.
- One config registry drives startup load/save, panel, and debug menu. Use the existing row schema; do not redesign the registry.
- Every takeover saves and restores state. Unsupported subfeatures fall back individually with one named diagnostic.
- Preserve upstream credits/notices and record source commits in `gta-vc-dream-mod/UPSTREAM.md`.
- Delivery is the Dock build/install flow plus portable Windows `Play.bat`; no install while `reVC.app` runs.
- Main agent owns shared engine hooks. Feature subagents own disjoint new module/harness files. Renderer subagents own only explicitly assigned renderer files.
- VRTP with Xbox Lightmaps v1.5.5 depends on ViceMips and SkyGFX MatFX at runtime; its local overlay is built by the foundation plan and validated in Rendering Task 4.
- Project2DFX Windows configuration remains `[VCLIMITS] MemoryAvailable=auto`; never `2048`.
- New Python tests that import `scripts` must insert `Path(__file__).resolve().parents[2]` into `sys.path` before the import, so direct-file and discovery runs both work.

## File Structure

Create:

- `reVC/src/extras/vcmodmips.h`
- `reVC/src/extras/vcmodmips.cpp`
- `reVC/src/extras/vcmodtrails.h`
- `reVC/src/extras/vcmodtrails.cpp`
- `reVC/src/extras/vcmodskygfx.h`
- `reVC/src/extras/vcmodskygfx.cpp`
- `reVC/src/extras/vcmodskygfxinternal.h`
- `reVC/src/extras/vcmodskygfxpipeline.cpp`
- `reVC/src/extras/vcmodskygfxmatfx.cpp`
- `reVC/src/extras/vcmodskygfxneo.cpp`
- `reVC/src/extras/vcmodskygfxpostfx.cpp`
- `reVC/utils/test_vc_mips.py`
- `reVC/utils/test_vc_trails.py`
- `reVC/utils/test_vc_skygfx.py`
- `reVC/src/extras/shaders/skygfxGrade.frag`
- `reVC/src/extras/shaders/skygfxGradePS.hlsl`
- Generated `reVC/shaders/obj/skygfxGrade_frag.inc`, `skygfxGrade_PS.inc`, and `skygfxGrade_PS.cso`

Modify only through assigned ownership:

- Main agent: `reVC/src/core/re3.cpp`, `reVC/src/core/Game.cpp`, `reVC/src/core/main.cpp`, `reVC/src/renderer/MBlur.cpp`, `reVC/src/renderer/Particle.cpp`, `reVC/src/objects/ParticleObject.cpp`, `reVC/src/rw/TexRead.cpp`, `reVC/src/extras/vcmodpanelregistry.cpp`, `reVC/src/extras/vcmodpanelinternal.h`.
- Renderer owner: `reVC/src/extras/custompipes.cpp`, `reVC/src/extras/screendroplets.cpp`, `reVC/vendor/librw/src/gl/gl3render.cpp`, `reVC/vendor/librw/src/d3d/d3d9render.cpp`, and corresponding public headers.
- Documentation owner: `gta-vc-dream-mod/UPSTREAM.md`.

## Public Interfaces

```cpp
bool VCModMipsEnabled(void);
enum eVCModMipsResult {
    VCMOD_MIPS_UNCHANGED,
    VCMOD_MIPS_PRESERVED,
    VCMOD_MIPS_GENERATED,
    VCMOD_MIPS_FALLBACK
};
eVCModMipsResult VCModMipsApplyTexture(RwTexture *texture);
void VCModMipsInit(void);
void VCModMipsReset(void);
void VCModMipsShutdown(void);

bool VCModTrailsEnabled(void);
bool VCModTrailsShouldRender(RwCamera *cam, int32 type);
void VCModTrailsRender(RwCamera *cam, uint32 r, uint32 g,
                       uint32 b, uint32 a, int32 type);
void VCModTrailsReset(void);

bool VCModSkyGfxEnabled(void);
bool VCModSkyGfxReplaceDefaultPipeline(void);
bool VCModSkyGfxDualPass(void);
bool VCModSkyGfxDisableBackfaceCulling(void);
bool VCModSkyGfxPs2Light(void);
bool VCModSkyGfxPs2Water(void);
bool VCModSkyGfxNeoWorld(void);
bool VCModSkyGfxNeoCars(void);
bool VCModSkyGfxOwnsDroplets(void);
int32 VCModSkyGfxDropletMode(void);
int32 VCModSkyGfxEnvMapSize(void);
rw::RGBA VCModSkyGfxMaterialColor(const rw::RGBA &material,
                                  bool vertexAlpha);
void VCModSkyGfxOnParticleAdded(tParticleType type,
                                const CVector &pos, CEntity *entity);
void VCModSkyGfxRegisterSplash(CParticleObject *object);
void VCModSkyGfxInit(void);
void VCModSkyGfxTick(void);
void VCModSkyGfxReset(void);
void VCModSkyGfxShutdown(void);
```

`Reset` restores saved stock state and clears runtime history/resources; it does not overwrite persisted configuration.

---

### Task 0: Preflight, source locks, and registry contract

**Files:**

- Modify: `reVC/src/extras/vcmodpanelinternal.h`
- Modify: `reVC/src/extras/vcmodpanelregistry.cpp`
- Modify: `reVC/src/core/re3.cpp`
- Create: `reVC/utils/test_vc_skygfx.py`
- Modify: `gta-vc-dream-mod/UPSTREAM.md`

**Interfaces:**

- Consumes: current registry schema, approved defaults, source commits.
- Produces: one registry row per new key, startup/save/debug parity, and source provenance records.

- [ ] **Step 1: Write failing registry tests**

```python
import unittest
from pathlib import Path


class RenderingRegistryTests(unittest.TestCase):
    def test_master_switches_have_one_reader_and_writer(self):
        registry = Path("reVC/src/extras/vcmodpanelregistry.cpp").read_text()
        startup = Path("reVC/src/core/re3.cpp").read_text()
        for key in ("Mipmapping", "SharpTrails", "SkyGfx"):
            self.assertEqual(registry.count(f'"{key}"'), 1)
            self.assertIn(f'"{key}"', startup)

    def test_skygfx_defaults_match_gist(self):
        registry = Path("reVC/src/extras/vcmodpanelregistry.cpp").read_text()
        for fragment in (
            '"DualPass", 1', '"DisableBackfaceCulling", 1',
            '"Ps2Light", 1', '"Ps2Water", 1', '"NeoWaterDrops", 1',
            '"EnvMapSize", 512',
        ):
            self.assertIn(fragment, registry)


if __name__ == "__main__":
    unittest.main()
```

Adjust only the tuple formatting to match the existing row schema after reading it; the key counts/default values remain mandatory.

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_skygfx.py -v
```

Expected: registry assertions fail.

- [ ] **Step 3: Record source locks and add registry rows**

Record ViceMips v1.1 Fixed, Sharp Trails commit `a0297a77df70e958d4b2e7d666da28a6cb0b3654`, and SkyGFX commit `bfc5ab40899c5ea082859537ed6a545364ea97e9` in `UPSTREAM.md`. Add master switches `Mipmapping=1`, `SharpTrails=1`, and `SkyGfx=1`. Add supported SkyGFX rows with gist defaults: `ReplaceDefaultPipeline=1`, `DisableColourOverlay=0`, `CarPipe=1`, `WorldPipe=1`, `Ps2Loadscreen=0`, `TexblendSwitch=0`, `TexgenSwitch=0`, `Ps2Light=1`, `Ps2Water=1`, `DualPass=1`, `DisableBackfaceCulling=1`, `NeoRimLightPipe=0`, `NeoGlossPipe=0`, `NeoWaterDrops=1`, `EnvMapSize=512`, `SeamFix=0`, `DontNag=0`, `NoCarcolTex=0`, `YCbCrCorrection=0`, `LumaScale=0.8588`, `LumaOffset=0.0627`, `CbScale=1.22`, `CbOffset=0.0`, `CrScale=1.22`, and `CrOffset=0.0`. Clamp enum/range values and report unsupported keys explicitly rather than silently ignoring them.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_skygfx.py -v
python3 reVC/utils/test_vc_panel_info.py -v
```

Expected: all registry/default tests pass; every key has one reader, writer, panel row, and debug row.

- [ ] **Step 5: Complete source spikes and review**

Acquire and hash ViceMips v1.1 Fixed without executing it; inspect its filter/generation policy and memory-leak fix. Prototype the smallest new-renderer world dispatch hook that preserves deferred transparent ordering. Determine whether `ps2Water=0` has a real native distinction; if stock already matches PS2 water, retain stock and report the setting as already satisfied rather than inventing a regression. Review all three spike reports before Task 1.

---

### Task 1: ViceMips native mip policy

**Files:**

- Create: `reVC/src/extras/vcmodmips.h`
- Create: `reVC/src/extras/vcmodmips.cpp`
- Create: `reVC/utils/test_vc_mips.py`
- Modify: `reVC/src/rw/TexRead.cpp`

**Interfaces:**

- Consumes: `VCModMipsApplyTexture`, decoded `RwTexture`, backend raster capabilities.
- Produces: preserved/generated mip chains, stock filter snapshot, balanced reset/shutdown.

- [x] **Step 1: Write failing mip tests**

```python
import unittest
from pathlib import Path


class MipsSourceTests(unittest.TestCase):
    def test_texture_hook_is_gated(self):
        source = Path("reVC/src/rw/TexRead.cpp").read_text()
        self.assertIn("VCModMipsApplyTexture", source)
        self.assertIn("VCModMipsEnabled", source)

    def test_result_enum_is_complete(self):
        header = Path("reVC/src/extras/vcmodmips.h").read_text()
        for name in ("UNCHANGED", "PRESERVED", "GENERATED", "FALLBACK"):
            self.assertIn(f"VCMOD_MIPS_{name}", header)


if __name__ == "__main__":
    unittest.main()
```

The execution harness must extract the policy helper and test feature-off zero allocations, supplied chains, generated-chain memory growth, 1×1/unsupported-format fallback, texture replacement, and 100 load/unload cycles with balanced raster/texture counters.

- [x] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_mips.py -v
```

Expected: source/interface assertions fail.

- [x] **Step 3: Implement native mip handling**

Hook `RwTextureGtaStreamRead` after native decode. Preserve supplied chains. Generate missing chains only where the backend supports them. Use linear-mip-linear sampling while preserving addressing. Store original filters in a texture plugin so reset can restore live textures safely. Name the texture/backend limitation on fallback. When disabled, return unchanged before any allocation or filter write.

- [x] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_mips.py -v
```

Expected: all tests pass; repeated load/unload has zero net raster/texture growth.

- [ ] **Step 5: Review and play checkpoint**

Review the exact `TexRead.cpp` hook. Build/install and check distant/oblique filtering, VRTP textures, texture replacement, and repeated reloads in play.

---

### Task 2: Sharp Trails front-buffer port

**Files:**

- Create: `reVC/src/extras/vcmodtrails.h`
- Create: `reVC/src/extras/vcmodtrails.cpp`
- Create: `reVC/utils/test_vc_trails.py`
- Modify: `reVC/src/renderer/MBlur.cpp`

**Interfaces:**

- Consumes: `CPostFX::pFrontBuffer`, `pBackBuffer`, current colour-filter shader, `CMBlur::OverlayRenderFx`.
- Produces: ten-frame RGBA history, trail composite, single overlay call, clean reset.

- [ ] **Step 1: Write failing trail tests**

```python
import unittest
from pathlib import Path


class TrailsSourceTests(unittest.TestCase):
    def test_blur_hook_precedes_postfx(self):
        source = Path("reVC/src/renderer/MBlur.cpp").read_text()
        self.assertIn("VCModTrailsShouldRender", source)
        self.assertIn("VCModTrailsRender", source)

    def test_overlay_fx_remains_single_call(self):
        source = Path("reVC/src/renderer/MBlur.cpp").read_text()
        self.assertEqual(source.count("OverlayRenderFx"), 1)


if __name__ == "__main__":
    unittest.main()
```

The execution harness must extract the averaging/composite helpers and test ten-frame averaging, first-frame seeding, stock fallback, pending water-drop preservation, `pBufVertCount == 0` afterward, sniper behavior, and 100 open/close cycles without raster leaks.

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_trails.py -v
```

Expected: source assertions fail.

- [ ] **Step 3: Implement the native trail pass**

Hook `CMBlur::MotionBlurRender` before its existing `CPostFX` dispatch. Reuse the front/back buffers and colour-filter shader. Port the pinned ten-frame RGBA averaging and five-iteration trail algorithm. Composite previous front buffer to current frame, copy back, then call `CMBlur::OverlayRenderFx` exactly once. Reset history on frontend entry, renderer change, disable, and resize.

```cpp
current = (current * 9 + previousFront) / 10;
trail = sharpenTrail(current, iterations = 5);
copy(frontBuffer, trail);
OverlayRenderFx();
```

The actual shader math and buffer barriers must match the pinned MIT source; the snippet above defines ordering, not a replacement algorithm.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_trails.py -v
```

Expected: all tests pass; no raster leak or duplicate droplet overlay.

- [ ] **Step 5: Review and play checkpoint**

Review buffer ownership and resize/reset paths. Check trails on/off, water, sniper, menu transition, resize, and combined SkyGFX droplets in play.

---

### Task 3: SkyGFX pipeline and alpha

**Files:**

- Create: `reVC/src/extras/vcmodskygfx.h`
- Create: `reVC/src/extras/vcmodskygfx.cpp`
- Create: `reVC/src/extras/vcmodskygfxinternal.h`
- Create: `reVC/src/extras/vcmodskygfxpipeline.cpp`
- Modify: `reVC/src/extras/custompipes.cpp`
- Modify: `reVC/vendor/librw/src/gl/gl3render.cpp`
- Modify: `reVC/vendor/librw/src/d3d/d3d9render.cpp`
- Modify: `reVC/utils/test_vc_skygfx.py`

**Interfaces:**

- Consumes: existing custom pipeline callbacks, GS alpha emulation, driver default-pipeline callbacks.
- Produces: `VCModSkyGfxReplaceDefaultPipeline`, `VCModSkyGfxDualPass`, `VCModSkyGfxDisableBackfaceCulling`, `VCModSkyGfxMaterialColor`.

- [ ] **Step 1: Write failing alpha/pipeline tests**

```python
import unittest
from pathlib import Path


class SkyGfxPipelineTests(unittest.TestCase):
    def test_backface_state_is_restored(self):
        source = Path("reVC/src/extras/vcmodskygfxpipeline.cpp").read_text()
        self.assertIn("gBackfaceCulling", source)
        self.assertIn("restore", source.lower())

    def test_dual_pass_uses_existing_alpha_emulation(self):
        source = Path("reVC/src/extras/vcmodskygfxpipeline.cpp").read_text()
        self.assertIn("128", source)
        self.assertIn("zwrite", source.lower())


if __name__ == "__main__":
    unittest.main()
```

The execution harness must prove two draws only for alpha-blended/zwrite meshes, exact alpha-function/reference/zwrite restoration, one draw otherwise, vertex-alpha RGB correction without material-RGB double multiplication, master-off stock callbacks, and GL3/D3D9 fallback.

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_skygfx.py -v
```

Expected: pipeline assertions fail.

- [ ] **Step 3: Implement pipeline/alpha behavior**

Add backend default-pipeline callbacks implementing transparent vertex-color correction. Map `DualPass=1` to existing GS alpha emulation with threshold `128`. When `DisableBackfaceCulling=1`, save and clear `gBackfaceCulling` for the draw, then restore it before return. Map `ReplaceDefaultPipeline` to saved driver default-pipeline callbacks and restore them on reset.

```cpp
bool oldCull = gBackfaceCulling;
if (VCModSkyGfxDisableBackfaceCulling())
    gBackfaceCulling = false;
renderAtomic();
gBackfaceCulling = oldCull;
```

> **Decision (2026-12-04):** `REPLACE PIPE` stays named-inactive. The original
> switch clears `rpGEOMETRYMODULATEMATERIALCOLOR` around instancing and installs
> Xbox-style callbacks, because D3D8 baked material colour into vertex colours.
> librw never reads that flag and multiplies `u_matColor` once after the light
> clamp, so the corrected pipeline *is* this port's stock pipeline; swapping the
> driver pointer would only rename the same draw. `DUAL PASS` and `NO BACKFACE
> CULL` are live in the vendored backends; `CAR PIPE` / `WORLD PIPE` gate the
> custom pipes and fall back to that stock pipeline when off.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_skygfx.py -v
```

Expected: all tests pass; master-off leaves callbacks and raster state byte-for-byte stock.

- [ ] **Step 5: Review and play checkpoint**

Review new-renderer dispatch ordering. Check transparent objects, cars, weapons, cutscene objects, Neons with `DualPass=1`, and backface state after toggling off.

---

### Task 4: SkyGFX MatFX, water, and VRTP lightmaps

**Files:**

- Create: `reVC/src/extras/vcmodskygfxmatfx.cpp`
- Modify: `reVC/src/extras/vcmodskygfx.cpp`
- Modify: `reVC/src/extras/custompipes.cpp`
- Modify: `reVC/utils/test_vc_skygfx.py`

**Interfaces:**

- Consumes: existing MatFX lighting/blend/texgen, Neo world/gloss pipes, reflection targets, VRTP overlay.
- Produces: `VCModSkyGfxPs2Light`, `VCModSkyGfxPs2Water`, `VCModSkyGfxNeoWorld`, `VCModSkyGfxEnvMapSize`.

- [ ] **Step 1: Write failing MatFX/reflection tests**

```python
import unittest
from pathlib import Path


class SkyGfxMatFxTests(unittest.TestCase):
    def test_env_map_default_is_512(self):
        source = Path("reVC/src/extras/vcmodskygfxmatfx.cpp").read_text()
        self.assertIn("512", source)

    def test_reflection_resize_restores_stock(self):
        source = Path("reVC/src/extras/vcmodskygfxmatfx.cpp").read_text()
        self.assertIn("128", source)
        self.assertIn("VCModSkyGfxReset", source)


if __name__ == "__main__":
    unittest.main()
```

The execution harness must test null-safe env-map creation, exact 512×512 allocation, restoration to 128, VRTP Xbox-native texture/mip/lightmap/material handling, day/night blending, missing-lightmap fallback, and 100 renderer reinitializations with balanced resources.

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_skygfx.py -v
```

Expected: MatFX assertions fail.

- [ ] **Step 3: Implement MatFX/water behavior**

Drive existing MatFX lighting, blend/texgen selection, Neo world/gloss pipes, and reflection sizing. Make env-map creation null-safe and recreate targets when `EnvMapSize` changes. Preserve the current native clear-water/MatFX path. Validate VRTP Xbox-native textures, mip levels, dual/lightmap materials, day/night blending, and missing-lightmap fallback on both renderers. Do not replace stock archives.

> **Decision (2026-12-04):** `PS2 LIGHT` stays named-inactive. In SkyGFX it
> picks between two MatFX vertex shaders: PC multiplies the material colour into
> every light term before the clamp, PS2 clamps the light sum and then applies
> the material colour. Every librw lighting shader (`gl3 default.vert`,
> `matfx_env.vert`, `d3d9 default_VS.hlsl`, `matfx_env_VS.hlsl`) already clamps
> before `*= matCol`, so PS2 response is the stock behaviour and the PC ordering
> is the only thing missing — a visual regression, not a feature.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_skygfx.py -v
```

Expected: all tests pass; reflection and droplet resources return to baseline after 100 reinitializations.

- [ ] **Step 5: Review and play checkpoint**

Check VRTP appearance, water/reflections, day/night, rain, missing-lightmap fallback, and `Ps2Water` on/off semantics.

---

### Task 5: SkyGFX Neo/post-FX and droplet ownership

**Files:**

- Create: `reVC/src/extras/vcmodskygfxneo.cpp`
- Create: `reVC/src/extras/vcmodskygfxpostfx.cpp`
- Create: `reVC/src/extras/shaders/skygfxGrade.frag`
- Create: `reVC/src/extras/shaders/skygfxGradePS.hlsl`
- Modify: `reVC/src/extras/screendroplets.cpp`
- Modify: `reVC/src/renderer/Particle.cpp`
- Modify: `reVC/src/objects/ParticleObject.cpp`
- Modify: `reVC/utils/test_vc_skygfx.py`

**Interfaces:**

- Consumes: existing Neo vehicle/world/rim/gloss pipelines, `ScreenDroplets`, particle events, post-FX buffer.
- Produces: `VCModSkyGfxOwnsDroplets`, `VCModSkyGfxDropletMode`, `VCModSkyGfxOnParticleAdded`, `VCModSkyGfxRegisterSplash`, YCbCr grading.

- [ ] **Step 1: Write failing ownership/post-FX tests**

```python
import unittest
from pathlib import Path


class SkyGfxPostFxTests(unittest.TestCase):
    def test_droplet_owner_is_explicit(self):
        header = Path("reVC/src/extras/vcmodskygfx.h").read_text()
        self.assertIn("VCModSkyGfxOwnsDroplets", header)

    def test_particle_hooks_exist(self):
        particle = Path("reVC/src/renderer/Particle.cpp").read_text()
        self.assertIn("VCModSkyGfxOnParticleAdded", particle)
        self.assertIn("VCModSkyGfxRegisterSplash", particle)


if __name__ == "__main__":
    unittest.main()
```

The execution harness must cover ownership transitions, splash registration, extended particle events, blood gating, frontend/cutscene suppression, shader failure fallback, and 100 init/shutdown cycles.

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_skygfx.py -v
```

Expected: ownership/post-FX assertions fail.

- [ ] **Step 3: Implement Neo/post-FX behavior**

Configure existing Neo vehicle/world/rim/gloss pipelines. Add YCbCr grading through the new shader, preserving stock output when `YCbCrCorrection=0` or shader creation fails. Make `ScreenDroplets` the sole SkyGFX owner; expose `VCModSkyGfxOwnsDroplets()` for ParticleEx de-duplication. Support modes `0–3`, clear moving-drop links and splash pointers on reset, and preserve Sharp Trails' separate `OverlayRenderFx` droplets.

- [ ] **Step 4: Generate shaders and run tests**

```bash
python3 reVC/utils/test_vc_skygfx.py -v
```

Expected: shader assets are generated by the existing build flow; all tests pass; stock output is restored when grading is off or shader creation fails.

- [ ] **Step 5: Review and play checkpoint**

Check Neo reflections, gloss/rim, rain, droplets, color correction, ParticleEx de-duplication, and combined Trails/SkyGFX behavior.

---

### Task 6: Cross-feature regression and delivery review

**Files:**

- Modify: `reVC/utils/test_vc_mips.py`
- Modify: `reVC/utils/test_vc_trails.py`
- Modify: `reVC/utils/test_vc_skygfx.py`

**Interfaces:**

- Consumes: Tasks 0–5, foundation overlays, world/particle droplet contract.
- Produces: full rendering regression evidence, signed installed build, Dock smoke result, Windows status, and handoff.

- [ ] **Step 1: Run focused suites**

```bash
python3 reVC/utils/test_vc_mips.py -v
python3 reVC/utils/test_vc_trails.py -v
python3 reVC/utils/test_vc_skygfx.py -v
```

Expected: all report `OK`.

- [ ] **Step 2: Run full regression**

```bash
python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py' -v
git -C reVC diff --check
```

Expected: all harnesses pass; `git diff --check` is silent.

- [ ] **Step 3: Build, sign, and install**

```bash
scripts/build.sh
codesign --verify --deep --strict reVC/build/src/reVC.app
pgrep -f "reVC.app/Contents/MacOS/reVC"
scripts/install.sh
dwarfdump --uuid reVC/build/src/reVC.app/Contents/MacOS/reVC
dwarfdump --uuid "$GAME_DIR/reVC.app/Contents/MacOS/reVC"
codesign --verify --deep --strict "$GAME_DIR/reVC.app"
```

Expected: `pgrep` prints nothing; build/install succeed; UUIDs match; signatures verify.

- [ ] **Step 4: Dock smoke and play matrix**

Launch through the Dock-pinned `Vice City Mods.app`. Verify mip filtering/VRTP, trails on/off/water/resize, transparent geometry, cars/world/water/reflections, Neons with dual-pass, droplets, color correction, feature-off stock behavior, and no renderer resource growth after repeated toggles.

- [ ] **Step 5: Windows and handoff checkpoint**

Run the Windows premake/Release build and portable package checks on a Windows host or record the platform blocker. Record branch/HEAD, installed build, overlay hashes, uncommitted files, test evidence, open play checks, and files not to touch. Do not call the work fixed before the user's play confirmation.

## Definition of Done

- ViceMips preserves/generates mip chains without leaks and keeps stock behavior when off.
- Sharp Trails removes motion blur while preserving water droplets and stock fallback.
- SkyGFX pipeline/alpha, MatFX/water, Neo/post-FX, and droplet ownership pass automated and play checks.
- Unsupported renderer subfeatures are named and individually disabled.
- Repeated toggles/reinitializations leave no raster, texture, env-map, or droplet leaks.
- The Dock launcher runs the signed installed build.
- No stock game archive or save data is modified.
- No unrequested git action is taken.
