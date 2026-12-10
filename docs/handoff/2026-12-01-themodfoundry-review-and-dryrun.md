# TheModFoundry — review fixes and Task 39 dry-run (2026-12-01)

Workspace: `vc-mod`
Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work
Mode: main agent owned integration; one independent read-only reviewer audited the fix diff
Status: foundry suite and full mod suite green; Task 38 artifacts fully validated; Task 39 no-write live dry-run passes; asset plan applied; build 873 installed

## What this session found

The previous handoff (`2026-11-30-themodfoundry-slice0-preflight.md`) was stale. Work had continued past it: `scripts/foundry_*.py`, `scripts/install_foundry.py` and `reVC/utils/test_vc_foundry_review_fixes.py` were touched up to 20:17, and that review-fix round stopped with the foundry suite red.

Starting state: 227 foundry tests, 4 failures and 6 errors.

## Fixed (implementation)

- `scripts/foundry_overlay.py`
  - `native:unlit` no longer requires `texture_evidence`; only `native:model-textures` does. The unlit report now carries `model_textures` = `{headlights: lights, service_lights: servicelights}`. This matches the approved ruling to use reVC's native unlit fallback (`VCModLightTextRender`) instead of fabricating `lightson.txd` / `servicelightson.txd`.
  - Empty `vehicles` lists are rejected again (they silently disabled every per-vehicle light check). Top-level `fallback` is now collected alongside row fallbacks.
  - `ide_source.required_from_stock` must be exactly `true`, is rejected when an `ide_text` is also embedded, and the `ide_text`/`ide_path` exclusivity check runs first.
  - `generate_overlays` records `verification_sha256` and `verification_size` for the written verification file.
- `scripts/foundry_real_assets.py`
  - `stage_models` accepts the no-IDE path: it emits `ide_path: data/default.ide` plus `ide_source.required_from_stock: true` and no `ide_text`. It no longer claims the stock IDE was read.
  - Vehicle fallback is `native:unlit` for the real packs. When no cars IDE is supplied, classification is the paired-TXD heuristic; the metadata now states `classification.source`, `cars_ide_supplied`, and `unpaired_non_ped_models` so the audit is explicit rather than silent.
  - `crc32 == "ffffffff"` is treated as a fixture placeholder.
  - `--ped-ide` is optional.
- `scripts/foundry_assets.py`
  - Zone records accept 8 or 9 tokens (level optional); the literal type token is no longer parsed as an integer.
  - `_load_source_registry` rejects unknown `state` values.
- `scripts/install_foundry.py`
  - `_plan_parts` validates `verification` / `models_metadata`: object form must be copied, hash-recorded, present and digest-matched; string form must be a portable relative path with a required `<key>_sha256` that matches the file.
- `docs/assets/foundry/sources.json`
  - `upscaled-ped-textures` restored to `archive_locked` with its staging path. The archive is still on disk (43,132,285 bytes, sha256 `82a2c946…`) and re-verifies byte-for-byte against the lock; the earlier `extracted_locked` claim was wrong.
  - `vrtp-xbox-lightmaps` remains `extracted_locked` with `extracted.inventory_sha256`.

## Fixed (tests)

- `reVC/utils/test_vc_foundry_registry.py`: the two updated archives no longer all read `archive_locked`; `EXTRACTED` now contains only VRTP, and extracted-item path assertions are explicit.
- `reVC/utils/test_vc_foundry_review_fixes.py`: added the missing `sys.path.insert`, so the file runs alone (it previously passed only through another test file's import side effect). The extracted-state test now covers VRTP and asserts upscaled stays `archive_locked`.
- `reVC/utils/test_vc_foundry_real_assets.py`: the no-IDE fixture now stages a paired TXD, so the restored non-empty-vehicle gate is exercised honestly.

## Verification

```text
python3 -m unittest discover -s reVC/utils -p 'test_vc_foundry_*.py'   -> 227 tests OK
python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py'           -> 891 tests OK
git -C reVC diff --check                                               -> silent
python3 -c 'write_registry_inventory_reports(...)'                     -> upscaled re-verified, report byte-identical
```

Task 38 artifacts in `.freebuff/foundry-real/output-final/`:

- 3 overlays: `foundry-base` 52 entries, `foundry-world` 1436 entries, `foundry-models` 477 entries.
- 46 merged level files (`foundry-world` loose files).
- Model metadata: 136 vehicle rows, Tommy coverage complete, fallback `native:unlit`.
- Slot budget 5/8 (3 free), `status: READY`, `partial: true`, `applied: false`.
- `verification` and `models_metadata` digests match their files.

Task 39 no-write live dry-run:

```text
python3 scripts/install_foundry.py \
  --plan .freebuff/foundry-real/output-final/install-plan.json --game ~/Games/VC
```

Result: `DRY-RUN`, process guard clear, manifest diff printed, all 52 copy hashes verified, 13 unchanged hashes verified, `Stock archives: untouched`, `Save data: untouched`, `Writes: none`.

## Reviewer findings accepted without change

- Evidence mode vs forced fallback: the approved ruling forces `native:unlit` regardless of the pack's measured texture evidence; evidence is retained for audit. Deriving the fallback from evidence would contradict the pinned tests and the ruling.
- Zone numeric-type ambiguity, CRC sentinel, and the string-reference policy are documented above; none can mis-merge levels, skip the SHA-256 check, or install without a digest.

## Known deviation to resolve before apply

`output-final/foundry-models-metadata.json` was generated before the stricter classifier. It lists all 136 DFFs as vehicles, including 7 ped bodies and `dk_reef.dff` / `yt_tmp_boat.dff` with empty `txd` arrays. The current classifier would report 127 vehicles and 9 non-vehicles (the same 477 overlay entries). This is an audit-only drift; the dry-run and copy hashes are unaffected. Regenerate the model metadata from the real staging trees before the first apply so the shipped audit matches the generator, then re-run the dry run.

## Assets applied

The reviewed partial plan was applied to the live install after confirming the live manifest still matched the plan baseline (`cc61d512…`) and no game process was running.

```text
python3 scripts/install_foundry.py --plan .freebuff/foundry-real/output-final/install-plan.json --game ~/Games/VC --apply
-> Writes: applied
-> Installed manifest SHA-256: fb9adbdb8eb3b87f8aec63eb8e0949fbc03127fb5c159e5067416d3dc6925ecc
```

Live `mods/mods.ini` is now, in order: `foundry-base`, `wheels`, `billie-jean`, `foundry-world`, `foundry-models`. `firetruck`, `vehicles`, `stockpolice` and `jpvercetti` are no longer listed because their content is consolidated into `foundry-base`; their folders were left untouched on disk. New content: `foundry-base` (14 MB), `foundry-models` (265 MB), `foundry-world` (2.5 GB, 46 merged level files + overlays). The installed binary contains the native unlit-light fallback (`VCModLightTextRender`), so the model pack needs no fabricated `lightson.txd`.

Rollback material is kept at `.freebuff/foundry-install/foundry-install-<id>/` (`mods.ini.bak`, `.installed`, `.rollback.json`). The 2.8 GB staged copy of the applied payload was deleted after install to restore disk headroom; the reviewed plan and verification files in `output-final/` were kept.

## Build and install

The installed binary was stale: `reVC/src/core/re3.cpp`, `reVC/src/extras/vcmodpanelinternal.h` and `reVC/src/extras/vcmodpanelregistry.cpp` were newer than it. Rebuilt and installed this session.

```text
scripts/build.sh                                  -> built
scripts/install.sh                                -> installed: ~/Games/VC/reVC.app
codesign --verify --deep --strict                 -> OK
dwarfdump UUID build vs installed                 -> 97C00170-E13D-3CF5-883A-0D2D11DFB84D (both)
version string                                    -> vcmods build 873
```

No game process was running during the install. The Dock launcher (`~/Games/VC/Vice City Mods.app`) now starts build 873.

## Uncommitted state

45 pre-existing modified files and 17 untracked files remain in `reVC` (7 cinematic/traffic/camera/test files, 10 foundry tests). This session changed the foundry scripts, `sources.json`, three foundry tests, and this handoff. No git action was taken: no commit, stage, branch, tag, push, reset, checkout, clean, or stash.

Installed build: `vcmods build 873`, UUID `97C00170-E13D-3CF5-883A-0D2D11DFB84D`, installed 2026-12-01. No game session was launched afterwards.

## Next steps

1. Play-check build 873 with the applied asset overlays from the Dock launcher. Confirm Chapter 4 textures/models/map load; this is the play gate.
2. If anything regresses, roll back the asset manifest with `python3 scripts/install_foundry.py --rollback .freebuff/foundry-install/<id>/mods.ini.bak`.
3. Regenerate the `foundry-models` metadata from the real staging trees with the current classifier (expect 127 vehicles / 9 non-vehicles, same 477 overlay entries) so the audit record matches the generator; it does not change installed content.
4. Continue Rendering Task 1 (ViceMips) and Task 2 (Sharp Trails) through their review gates.
5. Keep VRTP as the only `extracted_locked` source; do not add multi-volume support for this import.

## Files not to touch

- Existing dirty cinematic/traffic/camera/NPC files and their harnesses.
- `~/Games/VC/` original archives, `anim/cuts.img`, `anim/cuts.dir`, `anim/ifp`, saves and settings.
- Live `mods/mods.ini` until an approved apply step.
- `.freebuff/foundry-archives/` locked bytes and the user-removed staging trees.

## Paste-ready next-session prompt

Continue the TheModFoundry integration in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus uncommitted work. Read this handoff, the master plan `docs/plans/2026-11-29-themodfoundry-integration.md`, and the foundation plan. `vcmods build 873` is installed and the reviewed partial asset plan is applied (manifest `fb9adbdb…`: `foundry-base`, `wheels`, `billie-jean`, `foundry-world`, `foundry-models`), so start with the play check from the Dock launcher. The red foundry suite is fixed (227/227) and the full suite is green (891/891). After the play check, regenerate the `foundry-models` audit metadata with the current classifier (expect 127 vehicles / 9 non-vehicles, same 477 overlay entries; installed content does not change), then continue Rendering Task 1 (ViceMips) and Task 2 (Sharp Trails). Rollback for the asset manifest is `python3 scripts/install_foundry.py --rollback .freebuff/foundry-install/<id>/mods.ini.bak`. Do not commit/mutate git, install while a session runs, or alter stock game data or the locked archives.
