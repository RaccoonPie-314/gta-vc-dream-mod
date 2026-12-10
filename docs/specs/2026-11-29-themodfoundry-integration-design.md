# TheModFoundry Vice City integration design

- Date: 2026-11-29
- Status: approved for written-spec review
- Workspace: `vc-mod`
- Engine checkout: `reVC/`, branch `vcmods`, baseline HEAD `1fc71479` plus uncommitted cinematic/traffic work

## Purpose

Integrate the requested Vice City mods into the native reVC build used by the Dock launcher and the Windows portable package. The gist defines the requested inventory, not the version baseline. Each item uses the newest compatible upstream release or current source available on 2026-11-29.

The integration is staged. Every slice must build, install, and run through the Dock launcher before the next slice begins. Feature-off paths remain stock, and the existing uncommitted cinematic/traffic work is not rewritten or discarded.

## Approved direction

The user approved native staged integration and the use of implementation subagents. Public upstream source is reused with its credits and notices preserved. Forum-shared asset packs are imported locally for play. The tracked patch carries native code, configuration, manifests, import tooling, and documentation; it does not carry the imported third-party binary asset archives or extracted Rockstar payloads. Original mod-created source assets may be added only after inventory and attribution review.

## Requested inventory and treatment

| Item | Baseline | Treatment |
| --- | --- | --- |
| ViceMips | v1.1 Fixed, page updated 2025-05-11 | Native mip generation/sampling support; optional mipmapped texture data |
| VC Map Fixes | v2.3, 2026-11-18 | Local map/model/collision overlay with explicit VRTP conflict resolution |
| EAX Alchemy Fix | v2.0, 2017-04-28 | No binary port; verify reVC's existing OpenAL EAX3/EFX path |
| PS2 HD Sounds for PC | Prepared VC pack v1.4, 2021-07-12; VBDec 1.0 | Existing VB/VAG stream decoder plus local SFX-bank integration and validation |
| 4GB Patch | 1.0.0.1 | Not applicable to the 64-bit reVC executable |
| VRTP with Xbox Lightmaps | v1.5.5, updated 2022-02-04 | Local texture/lightmap overlay; requires ViceMips and the selected SkyGFX MatFX path |
| Fixed Xbox Vehicles | v1.3 | Local DFF/TXD overlay; do not replace the stock `gta3.img` wholesale |
| HD Tommy Clothes | Latest unversioned upload, 2017-01-16 | Local player/cutscene clothing and hand overlay |
| Upscaled Ped Textures | Latest unversioned upload, 2022-04-09 | Local pedestrian TXD overlay |
| Sharp Trails | v2.0a, commit `a0297a77df70e958d4b2e7d666da28a6cb0b3654` | Native port of the MIT-licensed trail post-processing |
| SkyGFX | v3.0b, source commit `bfc5ab40899c5ea082859537ed6a545364ea97e9` | Native rendering port, split into pipeline/alpha, MatFX/water, and Neo/post-FX slices |
| Project2DFX | Current master commit `0d16c6bb155f4a5fee55f9e82d03c9f343db2324` | Native 2DFX/corona/distance/light/searchlight integration; GPL-3.0 notices preserved |
| Vice City Neons | v5/current master commit `9839264a74c7822c5620a1089bca29acbc112773` | Local neon/model/IDE/IPL/COL integration plus capacity support if required |
| ParticleEx | 1.1b, commit `0f02ea63c09e5a07f92d5e05783e26249a917102` | Native particle-manager/profile port |
| Menu Map | v0.120, commit `5d61dcdb39fba5194750eab7f9b448e0218726ba` | Native frontend menu-map port |
| HQ Vice City Radar | v1.00, 2009-06-02 | Local radar texture overlay |
| HUD Map Icons & HD Weapon Icons | Current original releases: HUD icons updated 2025-06-10; weapon icons 2024-07-12 | Build/import the original current assets rather than relying on the gist's undated combined mirror |
| HD Fonts | Latest unversioned upload, 2013-07-24 | Local `fonts.txd` overlay with English/language fallback checks |
| fronten1 in High Quality | Fix release, 2018-05-24 | Local `fronten1.txd` overlay |

Project2DFX's Windows package must retain `[VCLIMITS] MemoryAvailable=auto`. It must never be changed to `2048`. Native reVC uses its own streaming pools and does not require the Windows LimitAdjuster setting.

## Source references

- ViceMips: https://www.mixmods.com.br/2016/11/vc-vicemips-mip-mapping-para-gta-vice-city/
- VC Map Fixes: https://gtaforums.com/topic/900869-vc-map-fixes/
- EAX Alchemy Fix: https://www.mixmods.com.br/2022/01/iii-vc-eax-alchemy-fix/
- PS2 HD Sounds: https://libertycity.net/files/gta-vice-city/160856-vc-vbdec-hd-sound-from-ps2-on-pc.html
- VBDec: https://github.com/CookiePLMonster/VBdec, tag `1.0`, commit `f5ee459900fe1bb1c9685b54263ee24893cda721`
- Audio Samples: https://github.com/CookiePLMonster/audio-samples, tag `1.0`, commit `943754f038831fa0751eed51f433490f886853de`
- 4GB Patch: https://ntcore.com/4gb-patch/
- VRTP: https://www.mixmods.com.br/2022/02/vc-vrtp-texturas-hd-gta-vice-city/
- Fixed Xbox Vehicles: https://gtaforums.com/topic/942192-vc-fixed-xbox-vehicles/
- HD Tommy Clothes: https://libertycity.net/files/gta-vice-city/101794-hd-tommy-clothes.html
- Upscaled Ped Textures: https://libertycity.net/files/gta-vice-city/173030-upscaled-ped-textures.html
- Sharp Trails: https://github.com/aap/sharptrails
- SkyGFX: https://github.com/aap/skygfx_vc
- Project2DFX: https://github.com/ThirteenAG/III.VC.SA.IV.Project2DFX
- Vice City Neons: https://github.com/ThirteenAG/ViceCityNeons
- ParticleEx: https://github.com/Fire-Head/ParticleEx
- Menu Map: https://github.com/gennariarmando/menu-map
- HQ Radar: https://www.gtagarage.com/mods/show.php?id=6585
- HUD Icons: https://gtaforums.com/topic/997766-iiivcsade-hud-icons/
- Weapon Icons: https://gtaforums.com/topic/997708-vc-weapon-icons/
- HD Fonts: https://libertycity.net/files/gta-vice-city/61413-hd-fonts.html
- fronten1 HQ Fix: https://libertycity.net/files/gta-vice-city/117389-fronten1-in-high-quality-fix.html

Sharp Trails, VBDec, and Audio Samples carry MIT notices. Project2DFX and Vice City Neons carry GPL-3.0 notices. Those notices travel with reused source. The public mirror's existing `UPSTREAM.md` records provenance and build-host information; no provenance field names an automation tool or model.

## Repository constraints

- `reVC/src/extras/vcmod<feature>.{cpp,h}` owns feature state and logic.
- Engine files receive hook calls or one-line branches only.
- The panel registry is the config home; startup, save, panel, and debug-menu consumers use the same row.
- Feature-off means stock: same defaults, timing, state, and logging.
- Every takeover saves and restores engine state.
- Game archives under the live install are read-only. Imports create new mod folders/overlays; they do not rewrite stock `gta3.img`, `cuts.img`, `ped.ifp`, or other original archives.
- The Dock launcher's build/install path is the delivery target. No install runs while `reVC.app` is active.
- The Windows portable `Play.bat` flow remains supported.
- The current `vcmods` tree has 45 modified files and six untracked files unrelated to this integration. No checkout, reset, clean, stash, or broad staging operation is part of this work.

## Architecture

### Native feature modules

The following new modules own runtime behavior:

- `vcmodmips`: mip generation, filtering state, texture-load integration, diagnostics, and reset.
- `vcmodtrails`: front-buffer/post-process trail smoothing, frame history, water-drop preservation, and reset.
- `vcmodskygfx`: SkyGFX settings, pipeline selection, MatFX/water state, dual-pass policy, reflection targets, droplets, color correction, and fallback state.
- `vcmodproject2dfx`: 2DFX scanning, corona registration, distance/detail policy, distant pools, searchlights, shadows, and teardown.
- `vcmodparticleex`: manager/profile selection, particle-data loading, vanilla fixes, and droplet de-duplication.
- `vcmodmenumap`: frontend map state, input, rendering, and return-to-menu behavior.
- `vcmodps2audio`: local sample-bank selection, validation, and diagnostics.
- `vcmodneons`: only the runtime capacity/registration support that the imported IDE/IPL/assets require.

Low-level renderer primitives may be added to the existing renderer/librw layer when they are generic engine capabilities. Feature policy and state remain in `src/extras/`. x86 ASI hooks and absolute original-executable addresses are not carried over.

### Engine hook boundaries

Expected hook sites are limited to:

- `src/core/FileMgr.cpp` and `src/core/Streaming.cpp` for mod-aware asset and sample-bank resolution.
- `src/core/FileLoader.cpp` for mip, 2DFX, and imported IDE/IPL processing predicates.
- `src/core/Game.cpp` for per-frame update/reset ordering.
- Existing renderer entry points for trail, pipeline, water, reflection, corona, shadow, and particle callbacks.
- `src/core/Frontend.cpp` and `src/renderer/Hud.cpp` for Menu Map and HUD integration.
- `src/audio/sampman_oal.cpp` and `src/audio/oal/stream.cpp` for bank selection and stream validation.
- `src/extras/vcmodpanelregistry.cpp`, `src/core/re3.cpp`, and the debug-menu registry for new settings.

The main integration agent owns shared hook edits. Feature subagents do not edit the same engine file concurrently.

### Configuration

New behavior switches use registry rows with explicit defaults, getters/setters, INI keys, pages, and debug-menu entries. Asset packs are data and do not gain redundant runtime switches.

SkyGFX defaults follow the gist:

- `replaceDefaultPipeline=1`
- `carPipe=1`
- `worldPipe=1`
- `ps2light=1`
- `ps2Water=1`
- `dualPass=1`
- `disableBackfaceCulling=1`
- `neoWaterDrops=1`
- `envMapSize=512`

Other exposed upstream values remain configurable where the native renderer can honor them. Empty/omitted upstream settings retain their "do not install that hook" semantics when that distinction is meaningful. Invalid values clamp to the documented default and emit one named diagnostic.

ParticleEx disables its vanilla water droplets when SkyGFX droplets are active. Neons is tested with the requested `dualPass=1`; if the known upstream conflict reproduces, the design uses a documented Neons compatibility path rather than silently changing the global default.

## Asset pipeline

### Acquisition and staging

1. Snapshot the live `mods/mods.ini`, live overlay list, and free image slots without changing game data.
2. Download the latest compatible archives into local staging outside tracked source.
3. Record archive name, source URL, release/version, byte size, and SHA-256.
4. Inspect inventories before extraction. Do not execute Windows EXE, ASI, or installer payloads.
5. Extract into local staging and classify every file as DFF, TXD, COL, IFP, IDE, IPL, DAT, audio, config, or documentation.
6. Reject path traversal, unexpected executables, duplicate model IDs, and undeclared whole-archive replacements.

### Overlay grouping

The integration uses at most four ordered overlays:

- `foundry-world`: VC Map Fixes, VRTP, Vice City Neons.
- `foundry-models`: Fixed Xbox Vehicles, HD Tommy Clothes, Upscaled Ped Textures.
- `foundry-ui`: HQ Radar, HUD icons, weapon icons, HD Fonts, fronten1.
- `foundry-audio`: local PS2-derived streams and sample banks.

Each overlay has a generated `.img`/`.dir` pair through `scripts/mk-overlay.py`. The overlay builder uppercases names, rejects duplicates, and uses the existing sector size. Manifest order is data; later entries win.

If the live manifest lacks enough free slots, related overlays are consolidated before installation. The initial integration does not raise the eight-mod/image-slot caps. Whole-file IDE/IPL/DAT replacements are merged explicitly, with the chosen base and winner recorded per file.

### Conflict policy

- Map Fixes and VRTP: inventory collisions first; DFF/COL/map-placement fixes and texture/lightmap replacements get an explicit per-file winner. A conflict report is produced before overlay generation.
- Fixed Xbox Vehicles: import the required DFF/TXD files into an overlay; do not carry a replacement `gta3.img`.
- Vehicle light textures: retain `lightson`/`servicelightson` entries or provide a deliberate fallback so imported vehicles do not become unlit.
- Tommy/ped assets: verify player, cutscene, worn-body, and NPC-mode paths.
- HUD icons: use the current original release, verify reVC's radardisc behavior, and check `chnsaw`/`bomb` weapon mappings.
- Fonts/fronten1: verify English and non-English fallback behavior at all supported aspect ratios.
- PS2 audio: keep derived banks local; the tracked patch carries import/validation tooling and configuration, not Rockstar audio payloads.

## Audio design

reVC already selects `CVbFile` for PS2 `.VB` streams and enables PS2 audio paths. No new VB/VAG decoder is added.

Streamed audio continues through `CStream::Open` and `FindModFile`. Sample banks currently bypass the mod resolver, so `vcmodps2audio` adds a gated bank-resolution hook. When disabled, the stock `fcaseopen` path is unchanged.

A local PS2 SFX bank is accepted only when:

- `sfx.SDT` offsets, lengths, sample rates, channel counts, and loop boundaries are valid.
- Every referenced sample resolves inside `sfx.RAW`.
- The bank's format matches the existing sample manager's expected PCM representation.
- Seek, loop, and startup behavior pass the audio harness.

Malformed or partial banks are rejected with the failing sample/offset named. Stock banks remain active.

EAX Alchemy Fix is verified rather than ported: provider detection, EAX3 listener properties, EFX reverb selection, indoor/outdoor transitions, and fallback behavior are exercised on macOS and Windows.

## Rendering design

### ViceMips

Native texture loading enables the mip chain and filtering required by ViceMips. Texture resources without mip data retain a defined fallback. The feature-off path preserves current filtering and allocation behavior. Tests cover mip selection, memory growth, texture replacement, and repeated reloads.

### Sharp Trails

The MIT implementation is adapted to reVC's front-buffer and blur timing. Ten-frame color smoothing replaces the motion-blur overlay while `OverlayRenderFx` water droplets remain intact. State is restored when trails are disabled, the frontend is active, or the renderer changes.

### SkyGFX

SkyGFX is delivered in three internal slices:

1. Default-pipeline replacement, transparent vertex-color correction, dual-pass alpha, and backface policy.
2. MatFX lighting, PS2 water, texture blending/texgen, and reflection-target sizing.
3. Neo vehicle/world pipelines, rim/gloss options, screen droplets, color correction, and remaining post-FX behavior.

The D3D8/D3D9 wrapper is not shipped. Equivalent behavior is implemented against reVC's active renderer abstraction. Unsupported subfeatures disable individually and report the renderer limitation; the master switch off restores stock pipelines and state.

### Project2DFX and Neons

Project2DFX uses reVC's existing IDE/IPL 2DFX parser. The feature module derives/registers coronas and owns distance, shadow, pool, and searchlight policy. It does not require Windows LimitAdjuster files. The portable Windows configuration retains `MemoryAvailable=auto`.

Neons imports its DFF/TXD/IDE/IPL/COL content and adds only necessary model/time-object capacity support. LODs, building/road textures, and the Malibu Club entrance receive explicit checks because upstream reports artifacts there.

### ParticleEx

ParticleEx's PC, PS2, Xbox, and combined profiles are ported as data-driven manager configurations. The module owns particle IDs, loading, vanilla fixes, and reset. Profile files are mutually exclusive. SkyGFX droplet ownership is coordinated so only one screen-drop system runs.

### Menu Map and UI assets

Menu Map uses the existing frontend action/input path and renders over the stock menu without replacing its navigation. Radar, HUD, weapon, font, and fronten1 packs are imported as overlays. Existing crosshair, money, wanted, save-slot, and pause-save hooks remain intact.

## Error handling and fallbacks

- Missing archive or asset: stop the affected import slice with a named missing-file report.
- Missing runtime asset: disable only the affected feature, show one in-game reason, and log the same reason.
- Unsupported renderer/backend: retain stock behavior for that subfeature and continue supported subfeatures.
- Invalid configuration: clamp to default and report the key/value once.
- Duplicate overlay name/model ID: reject before build/install.
- Audio validation failure: keep stock banks and identify the failing sample/offset.
- Resource takeover failure: restore the saved stock state before returning.
- No silent no-op, silent substitution, or fallback that changes unrelated behavior.

## Verification

### Automated checks

Each feature gets a `utils/test_vc_<feature>.py` harness following the existing extraction/stub pattern. Tests cover:

- Feature-off stock path and clean reset.
- Configuration default, clamp, save/load, panel/debug parity.
- Hook wiring and update order.
- Asset precedence, duplicate rejection, overlay inventory, and image-slot usage.
- Mip selection and repeated-load memory behavior.
- Trail frame history and droplet preservation.
- SkyGFX pipeline/state restoration and unsupported-feature fallback.
- 2DFX registration, night rules, distance policy, and teardown.
- Particle profile exclusivity and droplet de-duplication.
- Menu Map open/close/input/return behavior.
- Audio bank offsets, loops, formats, seek behavior, and stock fallback.

The full `utils/test_vc_*.py` suite and `git diff --check` run at every slice boundary. Existing failures are recorded before new work; unrelated dirty-tree failures are not "fixed" as part of this integration.

### Build and install checks

Every playable slice runs:

1. `scripts/build.sh`.
2. Build-tree code-signature verification.
3. `pgrep -f "reVC.app/Contents/MacOS/reVC"` must be empty.
4. `scripts/install.sh`.
5. Built/installed Mach-O UUID comparison and installed signature verification.
6. Dock-launcher smoke run.

Windows checks compile through the existing Visual Studio/premake path and validate `scripts/windows/Play.bat` plus `scripts/package-win.sh`. The published mirror must include `Play.bat`; the current top-level-only script copy in `scripts/publish.sh` is corrected when the Windows slice is prepared.

### Gameplay acceptance

A slice is complete only after the corresponding play checks pass:

- Texture aliasing, distant/oblique filtering, VRTP appearance, and no reload leak.
- Map Fixes collision/placements and no VRTP texture regressions.
- Fixed Xbox Vehicles, Tommy clothes, cutscene hands, and all ped body types.
- Sharp Trails with trails on/off, water, and menu transitions.
- SkyGFX transparent objects, cars, world geometry, water, reflections, droplets, day/night, and rain.
- Project2DFX night coronas, distant pools, searchlights, shadows, and streamed traffic.
- Neons signs/buildings/LODs and the known artifact locations.
- ParticleEx each profile, fire/flamethrower/molotov, and water/blood droplets.
- Menu Map keyboard/controller navigation and return to the prior menu.
- Radar, HUD/weapon icons, fonts, fronten1, and aspect-ratio scaling.
- EAX interior/exterior transitions and provider fallback.
- PS2 radio/cutscene streams, SFX loops, seeks, and startup stutter.

No result is described as fixed before the user's play confirmation.

## Rollout slices

This document is the program-level design. Each rollout slice receives its own implementation plan and review checkpoint before code is written; a later slice never begins before the previous playable slice is verified.

### Slice 0: baseline and preflight

Record the current harness/build baseline, live manifest, overlay slots, source commit locks, archive hashes, and conflict inventories. No playable behavior changes.

### Slice 1: asset pipeline, ViceMips, and Chapter 4 packs

Implement overlay/import tooling and ViceMips. Import Map Fixes, VRTP, Fixed Xbox Vehicles, HD Tommy Clothes, and Upscaled Ped Textures. Validate conflicts and the first texture/model gameplay matrix.

### Slice 2: Chapter 6 assets and Menu Map

Import radar, HUD/weapon icons, fonts, and fronten1. Port Menu Map. Validate frontend/HUD navigation and aspect ratios.

### Slice 3: Sharp Trails

Port and verify the MIT trail implementation independently.

### Slice 4: SkyGFX pipeline and alpha

Deliver default-pipeline replacement, transparent vertex-color correction, dual-pass alpha, and backface policy.

### Slice 5: SkyGFX MatFX, water, Neo, and post-FX

Deliver MatFX lighting, PS2 water, reflection targets, Neo pipelines, droplets, color correction, and VRTP's Xbox-lightmap path.

### Slice 6: Project2DFX

Deliver coronas, distance/detail behavior, distant pools, searchlights, shadows, and streaming checks. Confirm Windows `MemoryAvailable=auto`.

### Slice 7: Neons

Import and verify neon assets, IDE/IPL/COL, LODs, capacity, and dual-pass compatibility.

### Slice 8: ParticleEx

Deliver manager/profile selection, particle data, vanilla fixes, and droplet de-duplication.

### Slice 9: PS2 audio, EAX verification, and release regression

Integrate local PS2 sample banks, validate streams/loops/seeks, verify EAX/EFX, run the full Windows/package checks, and complete the final regression matrix.

Each slice ends with a handoff checkpoint containing branch/HEAD, installed build, uncommitted state, verification evidence, open play checks, and files not to touch.

## Subagent execution plan

Subagents are used for bounded implementation units, not for shared integration decisions.

- The main agent owns the baseline, shared engine hooks, registry wiring, build/install, final review, and handoffs.
- Asset subagents own inventory/import tooling and disjoint overlay groups.
- Feature subagents own one new `vcmod*` module and its harness at a time.
- Renderer subagents own explicitly assigned renderer/librw files; no two agents edit the same file concurrently.
- Audio and frontend subagents own their assigned feature module and tests; the main agent applies engine hook calls.
- Every subagent receives exact source baselines, file paths, acceptance tests, and a prohibition on git cleanup, installs, game launches, or unrelated edits.
- Because this is an upstream-derived checkout with existing dirty work, subagents do not create worktrees or reset the tree. Isolation comes from new files, disjoint ownership, and main-agent hook integration.
- Every returned diff is reviewed against the design and tested before acceptance. A subagent's summary alone is not completion evidence.

Parallel work is limited to independent modules with no shared file ownership. SkyGFX, Project2DFX, ParticleEx, Menu Map, and audio may be researched or implemented in parallel only when their engine hook edits are reserved for the main agent.

## Risks and mitigations

- **Large asset volume and unknown inner inventories:** preflight inventories and hashes before extraction; no installation from an uninspected archive.
- **Existing dirty tree:** record baseline and avoid destructive git operations or unrelated edits.
- **Eight-mod/image-slot cap:** four grouped overlays and consolidation rather than increasing engine caps.
- **Whole-archive replacement gap:** convert required files to overlays; never depend on a loose replacement `gta3.img`.
- **Map Fixes/VRTP conflicts:** explicit per-file winner report before overlay generation.
- **SkyGFX renderer scope:** split into three slices and disable unsupported subfeatures individually.
- **Neons/dual-pass conflict:** test the requested default first, then use a named compatibility path if reproduced.
- **ParticleEx/SkyGFX droplet overlap:** single owner selected from config, with the other path disabled.
- **Audio bank incompatibility:** strict SDT/RAW validation and stock fallback.
- **Windows publication gap:** include `Play.bat` in the mirror and portable package verification.
- **Existing config-registry debt:** add new rows through the registry without broad unrelated refactoring; do not repeat the missing-startup-reader failure.

## Non-goals

- Running original-game ASI plugins inside reVC.
- Shipping or patching the 32-bit `gta-vc.exe`.
- Rewriting stock game archives or save data.
- Replacing the existing cinematic, traffic, NPC, camera, or UI systems.
- Broad cleanup of unrelated diagnostics/config debt.
- Raising mod/image-slot caps in the initial integration.
- Calling any slice complete without build, install, and play evidence.
