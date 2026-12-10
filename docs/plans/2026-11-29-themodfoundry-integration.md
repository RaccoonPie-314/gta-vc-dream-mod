# TheModFoundry Integration Master Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development. The user explicitly selected subagent-driven implementation. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver all 19 requested TheModFoundry Vice City mods as native reVC behavior and local asset overlays, staged through ten verified slices.

**Architecture:** Four subsystem plans own disjoint feature modules, import tooling, and harnesses. The main agent owns shared engine hooks, registry wiring, build/install, cross-feature integration, and handoffs. Asset imports use four ordered overlays; code-heavy effects use isolated `vcmod*` modules with feature-off stock behavior.

**Tech Stack:** C++98, Python 3 `unittest`, RenderWare/librw GL3 and D3D9, OpenAL/EFX, RW TXD/IMG tooling, CMake/premake, shell build/install/package scripts.

**Spec:** `docs/specs/2026-11-29-themodfoundry-integration-design.md`

## Subplans

- `docs/plans/2026-11-29-themodfoundry-foundation-assets.md` — Tasks 1–6.
- `docs/plans/2026-11-29-themodfoundry-rendering.md` — Tasks 0–6.
- `docs/plans/2026-11-29-themodfoundry-world-particles.md` — Tasks 0–4.
- `docs/plans/2026-11-29-themodfoundry-frontend-audio.md` — Tasks 1–13.

Each subplan task retains its own TDD steps, interfaces, commands, and definition of done. This master plan controls order, ownership, and cross-plan gates.

## Global Constraints

- Engine baseline: `reVC` branch `vcmods`, HEAD `1fc71479`, with 45 modified and six untracked unrelated files. Preserve them.
- No checkout, reset, clean, stash, commit, tag, push, branch, amend, or broad staging operation in `reVC`.
- Game archives and save data are read-only. Imports write only new mod folders/overlays and the reviewed mod manifest.
- Use the newest compatible versions and exact source commits recorded in the spec; the gist is scope, not a version pin.
- Project2DFX Windows configuration remains `[VCLIMITS] MemoryAvailable=auto`; never `2048`.
- Feature-off means stock defaults, timing, allocations, filtering, pipelines, audio paths, UI, update order, and logging.
- Every takeover saves/restores state and clears owned resources on reset/shutdown.
- Unsupported or missing subfeatures fail individually with a named in-game/log reason; never silently substitute or no-op.
- Public source/assets are reused as the user directed, with credits/notices preserved. Downloaded third-party binaries and Rockstar-derived payloads remain local-only.
- The Dock launcher is the delivery target. No install runs while `reVC.app` is active.
- Windows portable `Play.bat` remains supported.
- Main agent owns all shared-file edits and final acceptance. Subagents never install, launch the game, or mutate `reVC` git state.
- New Python tests that import `scripts` insert `Path(__file__).resolve().parents[2]` into `sys.path` before importing, so direct-file and discovery runs both work.
- No slice is called fixed before build, install, Dock smoke, and the user's play confirmation.

## Shared-File Ownership

The following files are serialized through the main agent:

- `reVC/src/core/re3.cpp`
- `reVC/src/extras/vcmodpanelregistry.cpp`
- `reVC/src/extras/vcmodpanelinternal.h`
- `reVC/src/core/Game.cpp`
- `reVC/src/core/main.cpp`
- `reVC/src/core/FileLoader.cpp`
- `reVC/src/core/Streaming.cpp`
- `reVC/src/core/Frontend.cpp`
- `reVC/src/renderer/MBlur.cpp`
- `reVC/src/renderer/Particle.cpp`
- `reVC/src/renderer/ParticleMgr.cpp`
- `reVC/src/objects/ParticleObject.cpp`
- `reVC/src/extras/custompipes.cpp`
- `reVC/src/extras/screendroplets.cpp`
- `reVC/src/rw/TexRead.cpp`
- `reVC/src/audio/sampman_oal.cpp`
- `scripts/publish.sh`
- `scripts/package-win.sh`

No two subagents edit any file in this list concurrently. A subagent may propose an exact hook diff, but the main agent applies and reviews it.

## Dependency Graph

```text
Foundation Task 1: live baseline
        |
        v
Foundation Task 2: source/archive locks
        |
        +--> Foundation Task 3: Map Fixes/VRTP conflicts
        |           |
        |           v
        |     Foundation Task 4: overlay/slot plan
        |           |
        |           +--> Foundation Task 5: world/model overlays
        |           |
        |           +--> Frontend Tasks 2-3: UI overlay
        |           |
        |           +--> World Task 2: Neons import
        |           |
        |           v
        |     Foundation Task 6: dry-run/apply installer
        |
        +--> Rendering Task 0: registry/source spikes
        |           |
        |           +--> Rendering Task 1: ViceMips
        |           +--> Rendering Task 2: Sharp Trails
        |           |
        |           v
        |     Rendering Task 3: SkyGFX pipeline/alpha
        |           |
        |           +--> Rendering Task 4: MatFX/water
        |           |           |
        |           |           v
        |           |     Rendering Task 5: Neo/post-FX/droplets
        |           |           |
        |           |           +--> World Task 3: ParticleEx droplets
        |           |
        |           +--> World Task 2: Neons single-pass compatibility
        |
        +--> World Task 0: exact source snapshots/config
        |           |
        |           +--> World Task 1: Project2DFX
        |
        +--> Frontend Task 1: UI/audio/Menu Map/EAX spikes
                    |
                    +--> Frontend Tasks 4-7: Menu Map/UI acceptance
                    |
                    +--> Frontend Tasks 8-11: PS2 banks/streams/EAX
                    |
                    v
              Frontend Tasks 12-13: Windows/release/final
```

Registry edits occur in this order: Rendering Task 0, World Task 0, Frontend Task 6. The main agent applies each set separately and runs `test_vc_panel_info.py` after each.

## Slice Plan

### Slice 0: Baseline and preflight

**Subplan work:**

- Foundation Task 1: recompute live manifest hash, overlay inventory, and image budget.
- Foundation Task 2: lock source URLs/versions/archive hashes and inspect archives without executing payloads.
- Frontend Task 1: UI/audio/Menu Map/EAX source spikes.
- World Task 0 source acquisition: exact local snapshots only; registry edits wait for their slice.

**Exit gate:**

- Baseline harness result recorded.
- Live manifest and stock archives remain unchanged.
- Every required archive/source has a verified version/hash or a named blocker.
- No unresolved path traversal, executable payload, duplicate archive, or slot-budget error.

**Deliverable:** preflight evidence only; no playable behavior change.

---

### Slice 1: Asset pipeline, ViceMips, and Chapter 4 packs

**Subplan work:**

- Foundation Tasks 3–5: conflict report, overlay plan, world/model overlays.
- Rendering Task 0: registry rows and source spikes.
- Rendering Task 1: ViceMips.
- Foundation Task 6: dry-run first; apply only after rendering dependencies are present.

**Exit gate:**

- Map Fixes/VRTP winners are explicit and reviewed.
- `foundry-world` and `foundry-models` pass offline checks.
- ViceMips harness proves feature-off stock and balanced repeated loads.
- Full harness/build/sign/install/Dock smoke passes.
- User confirms texture/model/map play checks.

**Deliverable:** playable Chapter 4 asset integration plus native mip support.

---

### Slice 2: Chapter 6 assets and Menu Map

**Subplan work:**

- Frontend Tasks 2–3: TXD merge and `foundry-ui`.
- Frontend Tasks 4–6: Menu Map module and frontend/registry hooks.
- Frontend Task 7: HUD/radar/font acceptance harness.
- Foundation installer updates the reviewed manifest to include `foundry-ui`.

**Exit gate:**

- UI overlay retains `chainsaw`, `bomb`, and `radardisc`.
- Menu Map adds only the approved v0.120 gap list.
- Feature-off uses stock frontend/HUD paths.
- Full harness/build/install/Dock smoke passes.
- User confirms map/radar/icons/fonts/fronten1 play checks.

**Deliverable:** playable Chapter 6 integration.

---

### Slice 3: Sharp Trails

**Subplan work:**

- Rendering Task 2: front-buffer trail port.
- Rendering Task 6 focused trail regression.

**Exit gate:**

- Ten-frame averaging and five-iteration trail behavior pass.
- `OverlayRenderFx` runs exactly once and water droplets remain.
- No raster leak across 100 open/close cycles.
- Feature-off is stock.
- User confirms trails/water/sniper/menu/resize play checks.

**Deliverable:** native Sharp Trails.

---

### Slice 4: SkyGFX pipeline and alpha

**Subplan work:**

- Rendering Task 3: default pipeline, transparent vertex-color correction, dual-pass alpha, backface policy.

**Exit gate:**

- Two draws occur only for qualifying alpha/zwrite meshes.
- Alpha/reference/zwrite/backface state restores exactly.
- Master-off restores stock callbacks.
- GL3 and D3D9 fallbacks are explicit.
- User confirms transparent objects/cars/weapons/cutscene/Neons checks.

**Deliverable:** SkyGFX pipeline/alpha foundation.

---

### Slice 5: SkyGFX MatFX, water, Neo, and post-FX

**Subplan work:**

- Rendering Task 4: MatFX, water, reflections, VRTP Xbox lightmaps.
- Rendering Task 5: Neo pipelines, grading, droplets, ownership contract.
- Rendering Task 6 rendering regression.

**Exit gate:**

- Reflection targets allocate exactly 512×512 and restore to 128.
- VRTP lightmaps/mips/materials pass with stock fallback.
- Droplet ownership is singular and ParticleEx-compatible.
- No env-map/droplet/raster leaks after 100 reinitializations.
- User confirms water/reflections/rain/droplets/color/trails checks.

**Deliverable:** full supported SkyGFX behavior and console-style rendering.

---

### Slice 6: Project2DFX

**Subplan work:**

- World Task 0 registry/provenance portion.
- World Task 1: coronas, distance/detail, pools, searchlights, shadows, streaming.

**Exit gate:**

- Native 2DFX hooks allocate/register nothing when disabled.
- Night alpha/radius/detail/pool/searchlight/shadow tests pass.
- Model unload invalidates owned effects before resource destruction.
- Windows configuration check proves `MemoryAvailable=auto` wherever present.
- User confirms day/night/rain/streaming play checks.

**Deliverable:** native Project2DFX behavior.

---

### Slice 7: Vice City Neons

**Subplan work:**

- World Task 2: importer, `foundry-world` content, capacity, per-model pass policy.
- Main applies the `custompipes.cpp` single-pass hook after Rendering Task 3.

**Exit gate:**

- No duplicate IDs/names or whole-archive replacement.
- Stock TimeModels are used before overflow.
- LOD/building/road/Malibu/collision checks pass.
- `DualPass=1` remains the global default; only affected models use the documented compatibility path.
- User confirms neon/day/night/LOD play checks.

**Deliverable:** native Neons asset/runtime integration.

---

### Slice 8: ParticleEx

**Subplan work:**

- World Task 3: profiles, manager/data loading, fire/flamethrower/molotov fixes, droplet suppression.
- Main applies particle/weapon/explosion hooks after Rendering Task 5.

**Exit gate:**

- Exactly one profile is active.
- Missing/malformed profile data leaves stock active.
- Water droplets are suppressed only when SkyGFX owns them; blood remains independent.
- No profile file access when disabled.
- User confirms all profiles/fire/molotov/droplet checks.

**Deliverable:** native ParticleEx.

---

### Slice 9: PS2 audio, EAX, Windows, and final regression

**Subplan work:**

- Frontend Tasks 8–9: strict SDT/RAW validation and gated bank resolver.
- Frontend Task 10: VB stream verification.
- Frontend Task 11: EAX/EFX verification.
- Frontend Task 12: Windows package/public exclusions.
- Rendering Task 6, World Task 4, and Frontend Task 13 final regression.

**Exit gate:**

- Candidate bank matches 9,941 stock records or has a reviewed anomaly allowlist.
- Invalid banks fall back to stock with named errors.
- PS2 streams pass format/seek/loop/startup checks.
- EAX/EFX matrix is complete on each available platform.
- Windows package includes `Play.bat` and excludes local Foundry/Rockstar payloads in public mode.
- Full harness/build/sign/install/Dock smoke passes.
- User confirms audio/EAX/full regression play checks.

**Deliverable:** complete playable integration and release evidence.

## Subagent Dispatch Model

Use `superpowers:subagent-driven-development` after the user approves execution start.

### Main integration agent

Owns:

- Baseline and preflight review.
- Exact task prompts and dependencies.
- All shared-file hook edits.
- Registry ordering.
- Cross-feature contracts: `VCModSkyGfxOwnsDroplets`, `VCModNeonsUsesSinglePass`, overlay manifest order.
- Full builds, signatures, install, Dock smoke, Windows status, and handoffs.
- Acceptance or rejection of every subagent diff.

### Foundation subagent

Owns `scripts/foundry_assets.py`, `scripts/foundry_overlay.py`, `scripts/install_foundry.py`, `scripts/install-foundry.sh`, `scripts/mk-overlay.py`, source/group/credit JSON, and `test_vc_foundry_*.py`. It does not edit engine code or install.

### Rendering subagents

- Mips agent: `vcmodmips.*`, `test_vc_mips.py`.
- Trails agent: `vcmodtrails.*`, `test_vc_trails.py`.
- SkyGFX policy agent: `vcmodskygfx*`, `test_vc_skygfx.py`, shader sources.
- Renderer agent: only assigned `custompipes.cpp`, `screendroplets.cpp`, and librw backend files, sequentially after the matching policy task.

Mips and Trails may run in parallel because their modules/harnesses are disjoint. SkyGFX renderer tasks are sequential.

### World subagents

- Project2DFX agent: `vcmodproject2dfx.*`, `test_vc_project2dfx.py`.
- Neons agent: `vcmodneons.*`, `scripts/foundry_neons.py`, `test_vc_neons.py`.
- ParticleEx agent: `vcmodparticleex.*`, `test_vc_particleex.py`.

The three modules may be implemented in parallel after Task 0; shared engine hooks are applied by main in slice order.

### Frontend/audio subagents

- UI agent: `scripts/import_foundry_ui.py`, `scripts/merge_txd.py`, `test_vc_ui_overlay.py`.
- Menu Map agent: `vcmodmenumap.*`, `test_vc_menumap.py`.
- Audio agent: `vcmodps2audio.*`, `scripts/validate_ps2_bank.py`, `test_vc_ps2audio.py`, `test_vc_ps2streams.py`, `test_vc_eax.py`.

UI, Menu Map, and audio modules may run in parallel when their inputs are ready; main serializes registry/frontend/audio hooks.

### Review subagents

Each implementation task receives two reviews:

1. Spec-compliance review against the exact task and approved design.
2. Code-quality review for correctness, state restoration, resource ownership, platform neutrality, and test quality.

Reviewers do not edit implementation files. Main resolves findings and reruns verification. No nested implementers or reviewers are spawned.

## Stop Conditions

Stop the current slice immediately if:

- The live manifest or stock archive hash changes unexpectedly.
- Required slots remain insufficient after approved consolidation.
- Any archive/source hash/version differs from the locked record.
- Map Fixes/VRTP or UI TXD conflicts remain unresolved.
- A renderer cannot preserve stock state or resource ownership.
- A PS2 bank fails layout/coverage/loop validation without a reviewed anomaly entry.
- A shared file would require concurrent edits.
- A harness regresses or the build/install/signature check fails.
- A game process is running during install.

The stop report names the exact file, command, observed value, expected value, and next decision. Do not bypass the gate.

## Global Verification Commands

```bash
python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py' -v
git -C reVC diff --check
scripts/build.sh
codesign --verify --deep --strict reVC/build/src/reVC.app
pgrep -f "reVC.app/Contents/MacOS/reVC"
scripts/install.sh
dwarfdump --uuid reVC/build/src/reVC.app/Contents/MacOS/reVC
dwarfdump --uuid "$GAME_DIR/reVC.app/Contents/MacOS/reVC"
codesign --verify --deep --strict "$GAME_DIR/reVC.app"
```

Expected: all harnesses pass; whitespace check is silent; `pgrep` prints nothing; build/install succeed; UUIDs match; signatures verify.

## Review Gates

- **G0 Baseline:** current dirty tree and harness result recorded.
- **G1 Sources/assets:** exact versions, commits, archive hashes, and inventories approved.
- **G2 Manifest/overlays:** slot budget, conflict winners, and before/after manifest approved.
- **G3 Module:** feature harness passes with feature-off stock coverage.
- **G4 Hooks:** main-agent shared-file diff passes spec and quality review.
- **G5 Build/install:** full suite, build, signature, UUID, and process guard pass.
- **G6 Play:** Dock smoke and user play checks pass.
- **G7 Handoff:** branch/HEAD, installed build, dirty paths, evidence, open checks, and do-not-touch list recorded.

A slice does not advance until G0–G6 for that slice pass. G7 is written before the next session or slice handoff.

## Execution Handoff

Execution mode is already selected: **Subagent-Driven**. The next action is Slice 0 with a fresh foundation subagent, followed by spec and code-quality review. No implementation begins until the user confirms the start.
