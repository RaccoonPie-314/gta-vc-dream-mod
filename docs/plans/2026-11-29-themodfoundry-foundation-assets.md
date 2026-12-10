# TheModFoundry Foundation and Assets Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver the read-only preflight, archive inventory, conflict resolution, overlay generation, and world/model asset import needed by the approved TheModFoundry integration.

**Architecture:** Python standard-library tools inspect and hash local archives, resolve Map Fixes/VRTP collisions, and generate ordered `.img`/`.dir` overlays plus merged loose level files. Installation is dry-run first, never rewrites stock archives, and preserves the existing live manifest through an atomic, reversible update.

**Tech Stack:** Python 3, `unittest`, existing `scripts/mk-overlay.py`, JSON manifests, shell tooling, reVC `CFileMgr`/`CStreaming`.

**Spec:** `docs/specs/2026-11-29-themodfoundry-integration-design.md`

## Global Constraints

- Engine baseline: `reVC` branch `vcmods`, HEAD `1fc71479`, with 45 modified and six untracked unrelated files. Do not clean, reset, stash, checkout, or broadly stage the tree.
- The repository has no `mods/` or `mods/mods.ini`; the authoritative live manifest is under `$GAME_DIR/mods/mods.ini` and is read-only during preflight.
- Never rewrite stock `gta3.img`, `cuts.img`, `ped.ifp`, save data, or other original game archives.
- Use the latest compatible versions: VC Map Fixes v2.3, VRTP v1.5.5 with Xbox Lightmaps, Fixed Xbox Vehicles v1.3, HD Tommy Clothes 2017-01-16, and Upscaled Ped Textures 2022-04-09.
- Keep `MAX_MODS=8` and `MAX_CDIMAGES=8`; do not raise either cap.
- Define all four groups—`foundry-world`, `foundry-models`, `foundry-ui`, `foundry-audio`—but create only world/model overlays in this plan.
- Preserve upstream credits and notices. Downloaded archives and extracted Rockstar payloads remain local-only.
- VRTP depends on ViceMips and SkyGFX MatFX at runtime; those code ports belong to the rendering plan.
- Project2DFX configuration remains `[VCLIMITS] MemoryAvailable=auto`; never change it to `2048`.
- No git commits, pushes, tags, or branch operations are part of this plan.
- New Python tests that import `scripts` must insert `Path(__file__).resolve().parents[2]` into `sys.path` before the import, so direct-file and discovery runs both work.
- Every install command is dry-run first and refuses to run while `reVC.app` is active.

## File Structure

Create:

- `scripts/foundry_assets.py` — baseline snapshot, source registry, archive inventory, hashing, conflict report, and offline verification.
- `scripts/foundry_overlay.py` — group planning, safe staging, level-file merge, overlay planning, and slot-budget enforcement.
- `scripts/install_foundry.py` — pure install planning and rollback helpers.
- `scripts/install-foundry.sh` — dry-run-first installation, process guard, manifest backup, new mod-directory copy, and atomic manifest replacement.
- `docs/assets/foundry/sources.json` — exact source URLs, versions, archive names, sizes, and SHA-256 values.
- `docs/assets/foundry/groups.json` — ordered overlay membership and conflict policy.
- `docs/assets/foundry/CREDITS.md` — upstream authors and notice references.
- `docs/assets/foundry/overlays/foundry-world.json` — generated world overlay plan.
- `docs/assets/foundry/overlays/foundry-models.json` — generated model overlay plan.
- `reVC/utils/test_vc_foundry_preflight.py`
- `reVC/utils/test_vc_foundry_inventory.py`
- `reVC/utils/test_vc_foundry_conflicts.py`
- `reVC/utils/test_vc_foundry_overlays.py`
- `reVC/utils/test_vc_foundry_world.py`
- `reVC/utils/test_vc_foundry_models.py`
- `reVC/utils/test_vc_foundry_install.py`

Modify:

- `scripts/mk-overlay.py` — atomic outputs; reject executables, whole `gta3.img`, and non-streamed loose files.
- `scripts/publish.sh` — include `scripts/windows/Play.bat` in the public mirror.

## Current Live Baseline

The read-only preflight recorded on 2026-11-29 found:

- Manifest SHA-256: `cc61d512145c0cb66d532dcbb4bca67ab35c35ab23138ed2a19a7a743a9abfbd`.
- Six manifest entries, four overlay pairs, 54 directory entries, and 52 unique overlay names.
- `POLICE.DFF` and `POLICE.TXD` occur in both `vehicles` and `stockpolice`; later `stockpolice` wins.
- Conservative image usage is six of eight, including optional `TXD.IMG`, leaving two slots.

Execution must recompute these values. A changed live manifest is not an error; it changes the consolidation plan and must be reviewed before `--apply`.

---

### Task 1: Capture the read-only baseline

**Files:**

- Create: `scripts/foundry_assets.py`
- Create: `reVC/utils/test_vc_foundry_preflight.py`

**Interfaces:**

- Consumes: `$GAME_DIR`, repository root, existing `mods/mods.ini`, stock image directory.
- Produces:
  - `parse_manifest(text: str) -> list[str]`
  - `snapshot_live(game_dir: str, repo_dir: str) -> dict`
  - `image_budget(snapshot: dict, planned_overlays: int) -> dict`

- [ ] **Step 1: Write the failing tests**

```python
import tempfile
import unittest
from pathlib import Path

from scripts.foundry_assets import image_budget, parse_manifest, snapshot_live


class PreflightTests(unittest.TestCase):
    def test_manifest_matches_engine_rules(self):
        text = "# comment\n; comment\n[ignored]\nvehicles\n\nstockpolice\n"
        self.assertEqual(parse_manifest(text), ["vehicles", "stockpolice"])

    def test_manifest_rejects_engine_limit(self):
        with self.assertRaises(ValueError):
            parse_manifest("\n".join(f"mod{i}" for i in range(9)))

    def test_snapshot_does_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp)
            (game / "mods").mkdir()
            manifest = game / "mods" / "mods.ini"
            manifest.write_text("vehicles\nstockpolice\n")
            before = manifest.read_bytes()
            snapshot = snapshot_live(str(game), str(Path.cwd()))
            self.assertEqual(manifest.read_bytes(), before)
            self.assertEqual(snapshot["mods"], ["vehicles", "stockpolice"])

    def test_budget_counts_stock_and_optional_txd(self):
        snapshot = {"stock_images": ["gta3.img"], "optional_txd": True,
                    "overlay_pairs": ["a", "b", "c", "d"]}
        self.assertEqual(image_budget(snapshot, 4)["required"], 10)
        self.assertEqual(image_budget(snapshot, 4)["free"], 0)
        self.assertFalse(image_budget(snapshot, 4)["sufficient"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests and verify failure**

```bash
python3 -m unittest discover -s reVC/utils -p 'test_vc_foundry_preflight.py' -v
```

Expected: import failure because `scripts.foundry_assets` does not exist.

- [ ] **Step 3: Implement the baseline reader**

Implement engine-compatible parsing: skip blank lines, `#`, `;`, and `[` lines; accept at most eight names; enforce the existing 40-character and character rules. Hash and stat files without writing. Record raw manifest bytes, SHA-256, ordered mods, overlay pairs, loose-only mods, stock images, optional `TXD.IMG`, and the `reVC` HEAD/dirty counts. Count stock images, optional TXD, existing overlays, and planned overlays conservatively.

- [ ] **Step 4: Run the tests and verify pass**

```bash
python3 -m unittest discover -s reVC/utils -p 'test_vc_foundry_preflight.py' -v
```

Expected: all tests pass; snapshot leaves the manifest byte-identical.

- [ ] **Step 5: Review checkpoint**

Confirm the recomputed manifest hash and slot count. If the live baseline differs from the recorded values, update the source registry review note before continuing. Do not modify the live install.

---

### Task 2: Lock sources and inventory archives

**Files:**

- Create: `docs/assets/foundry/sources.json`
- Create: `docs/assets/foundry/CREDITS.md`
- Modify: `scripts/foundry_assets.py`
- Create: `reVC/utils/test_vc_foundry_inventory.py`

**Interfaces:**

- Consumes: source registry, local archive paths, `7z` executable.
- Produces:
  - `hash_archive(path: str) -> dict`
  - `inventory_archive(path: str) -> list[dict]`
  - `classify_asset(path: str) -> str`
  - `safe_extract(archive: str, destination: str) -> None`

- [ ] **Step 1: Write the failing tests**

```python
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.foundry_assets import classify_asset, inventory_archive, safe_extract


class InventoryTests(unittest.TestCase):
    def test_classifies_streamed_and_loose_files(self):
        self.assertEqual(classify_asset("cars/comet.dff"), "streamed")
        self.assertEqual(classify_asset("data/gta_vc.dat"), "loose")
        self.assertEqual(classify_asset("modloader.asi"), "rejected")

    def test_zip_inventory_is_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "pack.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("comet.dff", b"dff")
                zf.writestr("gta_vc.dat", b"dat")
            first = inventory_archive(str(archive))
            second = inventory_archive(str(archive))
            self.assertEqual(first, second)
            self.assertEqual([x["path"] for x in first], ["comet.dff", "gta_vc.dat"])

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "bad.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("../gta3.img", b"bad")
            with self.assertRaises(ValueError):
                safe_extract(str(archive), str(Path(tmp) / "out"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_foundry_inventory.py -v
```

Expected: import failure.

- [ ] **Step 3: Implement source locking and safe inventory**

`sources.json` contains one record per required archive with exact upstream URL, version, expected archive name, byte size, SHA-256, inventory hash, and credits. ZIP files use `zipfile`; 7z/RAR files are listed with `7z l -slt` before extraction. Reject absolute paths, `..`, symlinks, executables, whole `gta3.img`, empty archives, case-folded duplicate streamed names, and any registry hash/version mismatch. Extract only after the complete inventory passes.

- [ ] **Step 4: Run the tests and verify pass**

```bash
python3 -m unittest reVC/utils/test_vc_foundry_inventory.py -v
```

Expected: all tests pass; unsafe members are rejected before extraction.

- [ ] **Step 5: Review checkpoint**

Review `sources.json`, `CREDITS.md`, and each inventory. Stop if an upstream archive is unavailable, renamed, or differs from the locked version; fetch the newest compatible release and record a new hash rather than silently substituting.

---

### Task 3: Produce the Map Fixes/VRTP conflict report

**Files:**

- Modify: `scripts/foundry_assets.py`
- Create: `reVC/utils/test_vc_foundry_conflicts.py`

**Interfaces:**

- Consumes: inventoried Map Fixes and VRTP trees, stock level-file base.
- Produces:
  - `build_conflict_report(mapfixes: dict[str, bytes], vrtp: dict[str, bytes]) -> dict`
  - `merge_level_file(base: bytes, replacements: list[bytes]) -> tuple[bytes, list[dict]]`

- [ ] **Step 1: Write the failing tests**

```python
import unittest

from scripts.foundry_assets import build_conflict_report


class ConflictTests(unittest.TestCase):
    def test_dff_col_go_to_mapfixes_and_txd_to_vrtp(self):
        report = build_conflict_report({
            "cars/comet.dff": b"map-dff",
            "cars/comet.txd": b"map-txd",
        }, {
            "cars/comet.dff": b"vrtp-dff",
            "cars/comet.txd": b"vrtp-txd",
        })
        winners = {row["path"]: row["winner"] for row in report["members"]}
        self.assertEqual(winners["cars/comet.dff"], "mapfixes")
        self.assertEqual(winners["cars/comet.txd"], "vrtp")
        self.assertEqual(report["unresolved"], [])

    def test_unknown_collision_stops_generation(self):
        report = build_conflict_report({"data/custom.dat": b"a"},
                                       {"data/custom.dat": b"b"})
        self.assertEqual(report["unresolved"], ["data/custom.dat"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_foundry_conflicts.py -v
```

Expected: import failure or missing `build_conflict_report`.

- [ ] **Step 3: Implement deterministic conflict resolution**

For every union member record normalized path, type, source member, size, SHA-256, winner, and reason. Map Fixes wins DFF/COL/map-placement fixes; VRTP wins TXD/lightmap replacements; identical hashes are recorded as identical. Unknown collisions remain unresolved and stop generation. Merge IDE/IPL/DAT against the selected stock base, preserving untouched lines and recording each winning replacement line.

- [ ] **Step 4: Run the tests and verify pass**

```bash
python3 -m unittest reVC/utils/test_vc_foundry_conflicts.py -v
```

Expected: all tests pass; overlay generation requires `unresolved == []`.

- [ ] **Step 5: Review checkpoint**

Review the complete conflict report before any overlay is generated. No collision is resolved by extraction order or filesystem enumeration order.

---

### Task 4: Plan four overlays and enforce slot limits

**Files:**

- Create: `docs/assets/foundry/groups.json`
- Create: `scripts/foundry_overlay.py`
- Create: `reVC/utils/test_vc_foundry_overlays.py`

**Interfaces:**

- Consumes: baseline snapshot, group definitions, reviewed conflict report.
- Produces:
  - `plan_install(snapshot: dict, groups: dict, consolidate: bool = True) -> dict`
  - `plan_overlay(manifest: dict, staging: str) -> dict`

- [ ] **Step 1: Write the failing tests**

```python
import unittest

from scripts.foundry_overlay import plan_install


class OverlayPlanTests(unittest.TestCase):
    def test_insufficient_slots_stops_before_output(self):
        snapshot = {"stock_images": ["gta3.img"], "optional_txd": True,
                    "overlay_pairs": ["a", "b", "c", "d"]}
        groups = {"foundry-world": {}, "foundry-models": {},
                  "foundry-ui": {}, "foundry-audio": {}}
        with self.assertRaisesRegex(RuntimeError, "InsufficientSlots"):
            plan_install(snapshot, groups, consolidate=False)

    def test_consolidation_preserves_order(self):
        snapshot = {"stock_images": ["gta3.img"], "optional_txd": True,
                    "overlay_pairs": ["firetruck", "vehicles", "stockpolice", "jpvercetti"],
                    "loose_only": ["wheels", "billie-jean"]}
        groups = {"foundry-world": {}, "foundry-models": {},
                  "foundry-ui": {}, "foundry-audio": {}}
        plan = plan_install(snapshot, groups)
        self.assertEqual(plan["manifest"], [
            "foundry-base", "wheels", "billie-jean",
            "foundry-world", "foundry-models", "foundry-ui", "foundry-audio",
        ])
        self.assertEqual(plan["required_images"], 7)
        self.assertEqual(plan["free_images"], 1)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_foundry_overlays.py -v
```

Expected: import failure.

- [ ] **Step 3: Implement ordered planning**

Define all four groups in `groups.json`. Consolidate existing overlay-only entries into `foundry-base` in their original manifest order; preserve loose-only entries and the later `stockpolice` winner. Plan seven manifest lines: `foundry-base`, existing loose-only entries, then the four Foundry groups. Reject duplicate streamed names, whole archives, unsupported file types, non-2048 sector layouts, and insufficient slots before creating output.

- [ ] **Step 4: Run the tests and verify pass**

```bash
python3 -m unittest reVC/utils/test_vc_foundry_overlays.py -v
```

Expected: all tests pass; the recorded baseline plans seven images including stock and optional TXD.

- [ ] **Step 5: Review checkpoint**

Approve the exact before/after manifest and the consolidated `foundry-base` inventory. This is the only existing-manifest reorganization and must remain reversible.

---

### Task 5: Build and validate world/model overlays offline

**Files:**

- Modify: `scripts/mk-overlay.py`
- Modify: `scripts/foundry_overlay.py`
- Create: `reVC/utils/test_vc_foundry_world.py`
- Create: `reVC/utils/test_vc_foundry_models.py`

**Interfaces:**

- Consumes: reviewed conflict report, staged world/model assets, group plan.
- Produces: `foundry-world/overlay.img`, `foundry-world/overlay.dir`, `foundry-models/overlay.img`, `foundry-models/overlay.dir`, merged loose level files, verification JSON, `verify_world(report: dict, root: str = ".") -> dict`, and `verify_models(vehicle: dict) -> bool`.

- [ ] **Step 1: Write failing world/model tests**

```python
import unittest

from scripts.foundry_overlay import verify_models, verify_world


class WorldModelTests(unittest.TestCase):
    def test_world_requires_no_unresolved_conflicts(self):
        report = {"unresolved": ["data/gta_vc.dat"], "members": []}
        with self.assertRaisesRegex(RuntimeError, "unresolved"):
            verify_world(report)

    def test_vehicle_requires_light_textures_or_fallback(self):
        vehicle = {"txd": ["comet"], "fallback": []}
        with self.assertRaisesRegex(RuntimeError, "lightson"):
            verify_models(vehicle)

    def test_vehicle_accepts_explicit_light_textures(self):
        vehicle = {"txd": ["comet", "lightson", "servicelightson"], "fallback": []}
        self.assertTrue(verify_models(vehicle))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_foundry_world.py reVC/utils/test_vc_foundry_models.py -v
```

Expected: import failure.

- [ ] **Step 3: Implement overlay generation and validation**

Generate `foundry-world` from Map Fixes plus VRTP and `foundry-models` from Fixed Xbox Vehicles, HD Tommy Clothes, and Upscaled Ped Textures. Merge level files against stock with untouched lines preserved. Validate vehicle `lightson`/`servicelightson` entries or an explicit fallback, Tommy player/cutscene/worn-body/hand coverage, every ped body's TXD reference, unique IDE model IDs, `.dir` offsets/sizes/names, winner hashes, slot budget, and stock resolution when manifest lines are removed. Patch process creation to fail during verification so the test cannot launch reVC.

- [ ] **Step 4: Run tests and offline verification**

```bash
python3 -m unittest discover -s reVC/utils -p 'test_vc_foundry_*.py' -v
```

Expected while real assets are blocked: all synthetic world/model/overlay tests pass, generated temporary `.img`/`.dir` pairs pass `mk-overlay.py --check`, verification reports zero unresolved synthetic conflicts and expected winner hashes, and no process launch occurs.

The real commands below are deferred until VRTP/Upscaled acquisition, RAR extraction, the Map Fixes member allowlist, and a reviewed real conflict report exist:

```bash
python3 scripts/mk-overlay.py --check "$GAME_DIR/mods/foundry-world/overlay"
python3 scripts/mk-overlay.py --check "$GAME_DIR/mods/foundry-models/overlay"
python3 scripts/foundry_assets.py verify --game "$GAME_DIR" --plans docs/assets/foundry/overlays/*.json
```

- [ ] **Step 5: Review checkpoint**

Review generated inventories and hashes. Do not install if any stock archive appears in the copy plan or any game process is running.

---

### Task 6: Install and portability checkpoint

**Files:**

- Create: `scripts/install_foundry.py`
- Create: `scripts/install-foundry.sh`
- Create: `reVC/utils/test_vc_foundry_install.py`
- Modify: `scripts/publish.sh`

**Interfaces:**

- Consumes: verified overlay plans, live baseline snapshot, `$GAME_DIR`.
- Produces: dry-run report, reversible applied manifest, new `mods/foundry-*` directories, published `Play.bat`, `plan_apply(snapshot: dict, copy_paths: list[str]) -> dict`, and `rollback(manifest: str, backup: str) -> None`.

- [ ] **Step 1: Write failing install tests**

```python
import tempfile
import unittest
from pathlib import Path

from scripts.install_foundry import plan_apply, rollback


class InstallTests(unittest.TestCase):
    def test_plan_never_copies_stock_archive(self):
        plan = plan_apply({"manifest": "a\n"}, ["mods/foundry-world/overlay.img"])
        self.assertFalse(any("gta3.img" in item for item in plan["copy"]))

    def test_rollback_restores_manifest_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mods.ini"
            original = b"vehicles\nstockpolice\n"
            path.write_bytes(original)
            backup = path.with_suffix(".bak")
            backup.write_bytes(original)
            path.write_bytes(b"foundry-world\n")
            rollback(str(path), str(backup))
            self.assertEqual(path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
```

The shell wrapper calls these pure helpers; no install logic is duplicated in the test.

- [ ] **Step 2: Run the tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_foundry_install.py -v
```

Expected: import failure because the install planner does not exist.

- [ ] **Step 3: Implement dry-run-first installation**

Default to dry-run. `--apply` recomputes slots and hashes, refuses while `reVC.app` is active, backs up the live manifest into repository-local staging, copies only new `mods/foundry-*` paths, and atomically replaces `mods/mods.ini`. Never use `rsync --delete`. Rollback restores the exact original manifest bytes and removes only directories created by this run. Add a publish test requiring `scripts/windows/Play.bat` in the mirror and preserving `cd /d "%~dp0"`.

- [ ] **Step 4: Run tests and synthetic dry-run**

```bash
python3 -m unittest discover -s reVC/utils -p 'test_vc_foundry_*.py' -v
scripts/install-foundry.sh --dry-run --game "$SYNTHETIC_GAME_DIR" --plan "$SYNTHETIC_PLAN"
```

Expected while real assets are blocked: all tests pass; the synthetic dry-run prints the exact manifest diff, new directories, hashes, slot count, process-guard result, and confirms no stock archive or save data is touched. `$SYNTHETIC_GAME_DIR` and `$SYNTHETIC_PLAN` are temporary fixtures created by the tests, never the live install.

- [ ] **Step 5: Review and apply checkpoint**

Review the synthetic dry-run. The real commands below are deferred until VRTP/Upscaled acquisition, RAR extraction, the Map Fixes member allowlist, real reviewed overlays, and an explicit user approval exist:

```bash
scripts/install-foundry.sh --dry-run
scripts/install-foundry.sh --apply
```

Expected for a future real apply: process guard passes, manifest backup exists, only new Foundry mod paths are written, and rollback is available. Do not launch the game from this task; the main integration agent performs the Dock-launcher smoke check after the rendering dependencies for Slice 1 are present.

---

## Definition of Done

- All `test_vc_foundry_*.py` tests pass.
- Both world/model overlays pass offline verification.
- The live manifest remains unchanged until an approved `--apply`.
- No stock game archive or save file is modified.
- The public mirror includes `Play.bat`.
- The exact installed manifest, overlay hashes, and rollback path are recorded for the handoff.
