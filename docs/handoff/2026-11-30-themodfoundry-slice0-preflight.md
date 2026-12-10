# TheModFoundry integration — Slice 0 checkpoint (2026-11-30)

Workspace: `vc-mod`  
Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work  
Execution mode: subagent-driven, main agent owns integration and shared hooks  
Current status: Foundation Tasks 1–6 and broad/residual reviews are complete (849/849 full suite). Rendering Task 0 is approved. All five user-supplied real packs are verified and staged: 1,482 world files and 477 model files, zero unresolved conflicts, 212/212 focused tests. Task 38 generated the 52-entry base overlay and merged 46/46 level files, then blocked on disk space and missing stock light TXDs. Disk now has 4.5 GiB free. Ruling: use reVC's native unlit-light fallback (`VCModLightTextRender`) instead of fabricating absent `lightson.txd`/`servicelightson.txd`; retry into `.freebuff/foundry-real/output-final/`.  
Git actions: none; no commit, stage, branch, tag, push, reset, checkout, clean, or stash

## Installed build

No build, install, or game launch occurred in this session. The last recorded installed build is `vcmods build 866`; the build counter now reads `872`, so the installed binary must be rechecked before any future install claim. The live manifest remains byte-identical.

## Completed

- Approved design: `docs/specs/2026-11-29-themodfoundry-integration-design.md`.
- Master plan plus four subsystem plans under `docs/plans/2026-11-29-themodfoundry-*.md`.
- Baseline: 655 existing tests pass. The first wrapper failure was only zsh's reserved `status` variable after the tests completed.
- Live preflight: six mods, four overlay pairs, manifest SHA-256 `cc61d512145c0cb66d532dcbb4bca67ab35c35ab23138ed2a19a7a743a9abfbd`, current image budget 6/8, four planned groups would require 10/8 before consolidation.
- Foundation Task 1 reviewed and approved:
  - `scripts/foundry_assets.py`
  - `reVC/utils/test_vc_foundry_preflight.py`
  - Focused tests: 4/4 pass in discovery and direct-file modes.
- Foundation Task 2 implemented and independently verified:
  - `docs/assets/foundry/sources.json`
  - `docs/assets/foundry/CREDITS.md`
  - `reVC/utils/test_vc_foundry_inventory.py`
  - Focused tests: 27/27 pass.
  - Three real RARs re-inventoried with exact registry size/SHA-256/inventory-hash matches.

## Security fix round 1

Independent review found one Critical and three High fail-closed issues: Windows normalization, malformed 7z SLT records, nested archives/volumes, and executable/script filtering. Fixes are implemented with regressions. Controller audit then found two real-7-Zip compatibility defects: SLT omits the summary, and the standard summary line has size-column prefixes. Both are fixed and covered by tests.

Scoped re-review of the complete fix diff is still pending. Do not mark Task 2 complete until that verdict returns.

## Acquisition and extraction blockers

- VRTP with Xbox Lightmaps: blocked by browser verification/HTTP 403 at MixMods, ModDB, and Nexus. Requires normal browser acquisition of the official one-part file or all six volumes.
- Upscaled Ped Textures: LibertyCity endpoint redirects; linked mirror is 404. Published size/hash are recorded separately, not claimed as acquired.
- VC Map Fixes v2.3: archive bytes/inventory locked; full extraction rejected because it contains `Rocky24pl - YouTube.URL`. Import needs an asset-only member allowlist.
- Fixed Xbox Vehicles v1.3 and HD Tommy Clothes: archives locked and safely inventoried, but installed 7-Zip returns `Unsupported Method` during extraction.
- HD Tommy acquired file is the linked MediaFire mirror, not LibertyCity's different primary file; both identities are recorded.
- No archive payload was executed. Staging is under `.freebuff/foundry-archives/` and is local-only.

## Uncommitted state

The pre-existing 45 modified and six untracked cinematic/traffic files remain. This session added:

- `scripts/foundry_assets.py`
- `reVC/utils/test_vc_foundry_preflight.py`
- `reVC/utils/test_vc_foundry_inventory.py`
- `docs/assets/foundry/sources.json`
- `docs/assets/foundry/CREDITS.md`
- The approved spec and five implementation plans listed above.

No existing cinematic/traffic source or harness was intentionally modified.

## Next steps

1. Finish Task 38 using the native unlit-light fallback and a fresh output directory; verify all three overlays, 46 level merges, model metadata, and the partial install plan.
2. Run Task 39 independent review and a no-write live dry-run; do not apply until explicitly approved.
3. Continue Rendering Task 1 ViceMips and Task 2 Sharp Trails through their review gates.
4. VRTP is a single one-part archive, so no multi-volume support is needed for this import; keep the fail-closed rejection for future multi-volume packs.
5. Begin the playable Slice 1 build/install only after the dry-run and rendering dependencies are ready; keep shared registry/engine hooks main-agent-owned.

## Files not to touch

- Existing dirty cinematic/traffic/camera/NPC files and their harnesses.
- `~/Games/VC/` original game archives, `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`, saves, and settings.
- Live `mods/mods.ini` until a reviewed dry-run and explicit apply step.
- Any Project2DFX `III.VC.SA.LimitAdjuster.ini` value other than `[VCLIMITS] MemoryAvailable=auto`; never set it to `2048`.

## Paste-ready next-session prompt

Continue the TheModFoundry integration in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus uncommitted work. Read this handoff, the master plan, and `.superpowers/sdd/2026-11-29-themodfoundry-integration/progress.md` first. Foundation and Rendering Task 0 are approved; all five real packs are verified/staged with zero unresolved conflicts and 212 focused tests passing. Task 38 produced the base overlay and 46 merged levels but blocked on space and absent light TXDs. Space is now 4.5 GiB; use the approved native unlit-light fallback and retry into `.freebuff/foundry-real/output-final/`. Do not commit/mutate git, install, launch the game, or alter existing cinematic/traffic work or live game data. Finish Task 38, then Task 39 review and no-write dry-run before any apply.
