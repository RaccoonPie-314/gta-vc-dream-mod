# TheModFoundry Frontend and Audio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver Menu Map, the Chapter 6 UI overlays, local PS2 SFX-bank integration, PS2 stream verification, EAX/EFX verification, and the Windows/release checks required by the approved TheModFoundry integration.

**Architecture:** UI assets enter the reserved `foundry-ui` overlay through a raw RW TXD merger. Menu Map reuses reVC's existing map page and adds only missing v0.120 behavior in `vcmodmenumap`. PS2 SFX banks use a gated resolver and strict SDT/RAW validation; existing `CVbFile` stream decoding remains unchanged.

**Tech Stack:** C++98, Python 3 `unittest`, RW TXD chunk parsing, reVC frontend/HUD/audio code, OpenAL/EFX, existing overlay/install tooling, premake/Visual Studio, shell packaging.

**Spec:** `docs/specs/2026-11-29-themodfoundry-integration-design.md`

## Global Constraints

- Engine baseline: `reVC` branch `vcmods`, HEAD `1fc71479`, with unrelated dirty work. No checkout, reset, clean, stash, commit, tag, push, or branch operation.
- Consume the foundation plan's final manifest and slot budget; do not append `foundry-ui` independently or raise `MAX_MODS`/`MAX_CDIMAGES`.
- `foundry-ui` and `foundry-audio` are already reserved by `docs/assets/foundry/groups.json`; this plan fills those groups.
- Never rewrite stock `gta3.img`, `cuts.img`, `ped.ifp`, audio archives, or save data.
- Menu Map baseline: v0.120 commit `5d61dcdb39fba5194750eab7f9b448e0218726ba`.
- PS2 tools: VBDec `1.0` commit `f5ee459900fe1bb1c9685b54263ee24893cda721`; Audio Samples `1.0` commit `943754f038831fa0751eed51f433490f886853de`.
- Use current original HUD Map Icons & HD Weapon Icons releases, HQ Vice City Radar v1.00, HD Fonts, and fronten1 in High Quality Fix; do not assume the gist's undated combined ZIP is current.
- PS2 HD Sounds for PC uses the existing VB/VAG stream decoder and prepared VC pack v1.4/VBDec 1.0; this plan adds only data/bank integration and verification.
- Existing HUD source names are `WeaponFilenames[11] = "chainsaw"`, `[36] = "bomb"`, and `[50] = "radardisc"`.
- Existing frontend code already has map zoom/pan/waypoint behavior under `MAP_ENHANCEMENTS`; port only missing Menu Map v0.120 behavior.
- New Python tests that import `scripts` must insert `Path(__file__).resolve().parents[2]` into `sys.path` before the import, so direct-file and discovery runs both work.
- EAX Alchemy Fix is verification only; no Alchemy binary or Miles/DirectSound shim is shipped.
- 4GB Patch is not applicable to 64-bit reVC.
- Project2DFX Windows configuration remains `[VCLIMITS] MemoryAvailable=auto`; never `2048`.
- Feature-off means stock frontend, HUD, and `fcaseopen` audio-bank paths.
- Main agent owns shared engine hooks, registry wiring, release scripts, install, and handoffs. Subagents own disjoint new modules, import tools, and harnesses.
- No install or game launch occurs while `reVC.app` is active.

## File Structure

Create:

- `scripts/import_foundry_ui.py` — source inventory, TXD merge planning, UI overlay staging.
- `scripts/merge_txd.py` — raw RW texture-dictionary chunk merge and validation.
- `scripts/validate_ps2_bank.py` — SDT/RAW validator and anomaly report.
- `reVC/src/extras/vcmodmenumap.h`
- `reVC/src/extras/vcmodmenumap.cpp`
- `reVC/src/extras/vcmodps2audio.h`
- `reVC/src/extras/vcmodps2audio.cpp`
- `reVC/utils/test_vc_menumap.py`
- `reVC/utils/test_vc_ui_overlay.py`
- `reVC/utils/test_vc_ps2audio.py`
- `reVC/utils/test_vc_ps2streams.py`
- `reVC/utils/test_vc_eax.py`

Modify:

- `reVC/src/core/Frontend.cpp` — minimal Menu Map input/draw/reset hooks.
- `reVC/src/core/re3.cpp` — registry-backed startup/save hooks only.
- `reVC/src/extras/vcmodpanelregistry.cpp` — `MenuMap` and `PS2SFXOverride` rows plus debug entries.
- `reVC/src/audio/sampman_oal.cpp` — one gated bank-resolution hook before stock `fcaseopen`.

Consume, do not re-own:

- `scripts/foundry_assets.py`, `scripts/foundry_overlay.py`, `scripts/install_foundry.py`, `scripts/install-foundry.sh`, `scripts/mk-overlay.py`.
- Foundation Task 6 owns the `scripts/publish.sh` change that includes `scripts/windows/Play.bat`; this plan verifies it.

## Existing Source Facts

- `Frontend.cpp` already contains `m_fMapSize`, `m_fMapCenterX/Y`, `AdditionalOptionInput`, `PrintMap`, waypoint toggling, zoom, pan, and `MAP_ENHANCEMENTS` branches.
- `Hud.cpp` loads `MODELS/HUD.TXD` and binds `WeaponFilenames`; the current names are `chainsaw`, `bomb`, and `radardisc`.
- `sampman_oal.cpp` opens `audio/sfx.SDT` and `audio/sfx.RAW` directly with `fcaseopen`, then reads `TOTAL_AUDIO_SAMPLES` records. The current stock `sfx.SDT` is 198,820 bytes, which is exactly 9,941 20-byte records.
- `tSample` is five little-endian 32-bit fields on PC: offset, size, frequency, loop start, loop end.
- `CStream::Open` already uses `FindModFile`; `CVbFile` already decodes PS2 VB/VAG streams.
- `JUICY_OAL` is commented out; EFX runtime behavior must be measured rather than assumed.

---

### Task 1: Baseline, version locks, and source spikes

**Files:**

- Modify: `docs/assets/foundry/sources.json`
- Create: `reVC/utils/test_vc_ui_overlay.py`
- Create: `reVC/utils/test_vc_ps2streams.py`
- Create: `reVC/utils/test_vc_eax.py`

**Interfaces:**

- Consumes: approved spec, current source, foundation source registry.
- Produces: verified UI/audio source records, stock SDT layout report, current Menu Map feature-gap report, and EAX source assertions.

- [ ] **Step 1: Write failing source/inventory tests**

```python
import unittest
from pathlib import Path


class SourceSpikeTests(unittest.TestCase):
    def test_hud_names_match_current_engine(self):
        hud = Path("reVC/src/renderer/Hud.cpp").read_text()
        self.assertIn('{ "chainsaw", "chainsawA" }', hud)
        self.assertIn('{ "bomb", "bombA" }', hud)
        self.assertIn('{ "radardisc", "radardisc" }', hud)

    def test_menu_map_page_already_exists(self):
        frontend = Path("reVC/src/core/Frontend.cpp").read_text()
        self.assertIn("CMenuManager::PrintMap", frontend)
        self.assertIn("CMenuManager::AdditionalOptionInput", frontend)

    def test_ps2_stream_decoder_exists(self):
        stream = Path("reVC/src/audio/oal/stream.cpp").read_text()
        self.assertIn("CVbFile", stream)
        self.assertIn("PS2_AUDIO_PATHS", Path("reVC/src/core/config.h").read_text())


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_ui_overlay.py reVC/utils/test_vc_ps2streams.py reVC/utils/test_vc_eax.py -v
```

Expected: the new test modules exist but the source-spike assertions may fail until exact current strings are confirmed; any failure must be resolved against source, not by weakening the acceptance target.

- [ ] **Step 3: Perform read-only spikes**

Record exact current UI archive names/hashes and whether both icon packs replace `HUD.TXD`. Inventory `RADAR00–63.TXD`, `FONTS.TXD`, and `FRONTEN1.TXD`. Compare Menu Map v0.120 against current `Frontend.cpp` and list only missing behavior. Read stock `sfx.SDT` without modifying it; record `TOTAL_AUDIO_SAMPLES`, record size, offsets, loop anomalies, and RAW coverage. Assert EAX/EFX provider and listener paths exist; do not enable `JUICY_OAL` in this task.

- [ ] **Step 4: Run tests and record evidence**

```bash
python3 -m unittest reVC/utils/test_vc_ui_overlay.py reVC/utils/test_vc_ps2streams.py reVC/utils/test_vc_eax.py -v
```

Expected: all tests pass; spike reports are stored with the source registry and handoff notes.

- [ ] **Step 5: Review checkpoint**

Approve the Menu Map gap list and the stock/imported SDT compatibility report. If the prepared PS2 pack cannot match the stock layout, stop before writing runtime code.

---

### Task 2: UI import and TXD merge harness

**Files:**

- Create: `scripts/merge_txd.py`
- Create: `scripts/import_foundry_ui.py`
- Modify: `reVC/utils/test_vc_ui_overlay.py`

**Interfaces:**

- Consumes: inventoried UI archives, stock UI TXDs, foundation overlay planner.
- Produces:
  - `parse_txd(data: bytes) -> list[dict]`
  - `merge_txd(stock: bytes, replacements: list[bytes]) -> tuple[bytes, list[dict]]`
  - `plan_ui_import(sources: dict, stock_root: str) -> dict`

- [x] **Step 1: Write failing synthetic TXD tests**

```python
import unittest

from scripts.merge_txd import merge_txd


def chunk(name, payload):
    return name + len(payload).to_bytes(4, "little") + payload


class TxdMergeTests(unittest.TestCase):
    def test_replacement_wins_case_insensitively(self):
        stock = chunk(b"txdk", chunk(b"TEXT", b"old"))
        replacement = chunk(b"txdk", chunk(b"TEXT", b"new"))
        merged, report = merge_txd(stock, [replacement])
        self.assertIn(b"new", merged)
        self.assertNotIn(b"old", merged)
        self.assertEqual(report[0]["winner"], "replacement")

    def test_duplicate_replacement_is_rejected(self):
        stock = chunk(b"txdk", chunk(b"TEXT", b"old"))
        replacement = chunk(b"txdk", chunk(b"TEXT", b"new"))
        with self.assertRaises(ValueError):
            merge_txd(stock, [replacement, replacement])


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: Run tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_ui_overlay.py -v
```

Expected: import failure because `scripts.merge_txd` does not exist.

- [x] **Step 3: Implement raw chunk merge**

Parse the RW TXD container and texture-native chunks without converting image data. Match texture names case-insensitively, preserve stock entries not replaced, reject duplicate replacements, and record each winner/hash. Reject malformed lengths, unknown container versions, and texture dictionaries that do not retain `radardisc`. Build a deterministic UI import plan with exact source members and output paths.

- [x] **Step 4: Run tests and verify pass**

```bash
python3 -m unittest reVC/utils/test_vc_ui_overlay.py -v
```

Expected: all tests pass; stock fallback entries remain present.

- [ ] **Step 5: Review checkpoint**

Review the per-texture winner report, especially `hud.txd`, `chainsaw`, `bomb`, and `radardisc`.

---

### Task 3: Build and verify the `foundry-ui` overlay

**Files:**

- Modify: `scripts/import_foundry_ui.py`
- Modify: `reVC/utils/test_vc_ui_overlay.py`

**Interfaces:**

- Consumes: approved UI import plan, foundation `plan_overlay`.
- Produces: `foundry-ui/overlay.img`, `foundry-ui/overlay.dir`, merged `HUD.TXD`, `FONTS.TXD`, `FRONTEN1.TXD`, and available `RADAR00–63.TXD`.

- [x] **Step 1: Write failing overlay tests**

```python
import unittest

from scripts.import_foundry_ui import verify_ui_overlay


class UiOverlayTests(unittest.TestCase):
    def test_requires_radardisc(self):
        with self.assertRaisesRegex(RuntimeError, "radardisc"):
            verify_ui_overlay({"textures": ["fist", "chainsaw", "bomb"]})

    def test_accepts_required_hud_entries(self):
        result = verify_ui_overlay({"textures": [
            "fist", "chainsaw", "bomb", "radardisc",
        ]})
        self.assertTrue(result["ok"])


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: Run tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_ui_overlay.py -v
```

Expected: import failure because `verify_ui_overlay` does not exist.

- [x] **Step 3: Generate and validate the overlay**

Generate `foundry-ui` through the foundation overlay planner. Validate `.dir` offsets/sizes/names, case-folded duplicates, required HUD textures, radar coverage, font dictionary presence, fronten1 dimensions, winner hashes, and the foundation manifest's final `foundry-ui` position. Do not modify the live manifest.

- [x] **Step 4: Run offline verification**

```bash
python3 -m unittest reVC/utils/test_vc_ui_overlay.py -v
python3 scripts/mk-overlay.py --check "$GAME_DIR/mods/foundry-ui/overlay"
python3 scripts/foundry_assets.py verify --game "$GAME_DIR" --plans docs/assets/foundry/overlays/foundry-ui.json
```

Expected: all tests pass; overlay check prints `ok`; verification reports zero unresolved conflicts and the expected manifest slot.

- [ ] **Step 5: Review checkpoint**

Approve UI inventory and overlay hashes before runtime Menu Map work.

---

### Task 4: Menu Map pure state/input tests

**Files:**

- Create: `reVC/src/extras/vcmodmenumap.h`
- Create: `reVC/utils/test_vc_menumap.py`

**Interfaces:**

- Produces:
  - `bool VCModMenuMapOn(void)`
  - `void VCModMenuMapSet(bool enabled)`
  - `void VCModMenuMapInit(void)`
  - `void VCModMenuMapShutdown(void)`
  - `void VCModMenuMapReset(bool resetCrosshair)`
  - `bool VCModMenuMapInput(bool &goBack)`
  - `bool VCModMenuMapDraw(void)`
  - `float VCModMenuMapClampZoom(float size, bool zoomIn, float screenHeight)`
  - `void VCModMenuMapPan(float &centerX, float &centerY, float dx, float dy, float size, float screenWidth, float screenHeight)`
  - `bool VCModMenuMapWaypoint(float screenX, float screenY, float centerX, float centerY, float size)`

- [ ] **Step 1: Write failing behavior tests**

```python
import unittest

from pathlib import Path


class MenuMapSourceTests(unittest.TestCase):
    def test_public_interface_exists(self):
        header = Path("reVC/src/extras/vcmodmenumap.h").read_text()
        for symbol in (
            "VCModMenuMapOn", "VCModMenuMapInput", "VCModMenuMapDraw",
            "VCModMenuMapClampZoom", "VCModMenuMapPan", "VCModMenuMapWaypoint",
        ):
            self.assertIn(symbol, header)


if __name__ == "__main__":
    unittest.main()
```

The execution harness must extract the pure C++ helpers with the existing `vcmod_test_support.py` pattern and add numeric cases for zoom `2.1–7.1`, eight-by-eight tile bounds, pan clamping at 4:3/16:9/ultrawide, waypoint inside/outside bounds, reset, and feature-off stock behavior.

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_menumap.py -v
```

Expected: header/interface assertions fail.

- [ ] **Step 3: Declare the interface and pure helpers**

Create the header with the exact signatures above. Implement zoom as a `1.1` multiplier clamped to the v0.120 range, pan clamped to the visible map rectangle, and waypoint acceptance only inside the current map bounds. Keep all state in `vcmodmenumap.cpp`; no panel header dependency.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_menumap.py -v
```

Expected: all pure-helper and feature-off tests pass.

- [ ] **Step 5: Review checkpoint**

Confirm the port does not duplicate existing reVC zoom/pan/waypoint code; only approved gap-list behavior remains.

---

### Task 5: Native `vcmodmenumap` port

**Files:**

- Create: `reVC/src/extras/vcmodmenumap.cpp`
- Modify: `reVC/utils/test_vc_menumap.py`

**Interfaces:**

- Consumes: Task 4 helpers, existing `CMenuManager` map page, current radar/frontend map data.
- Produces: initialized Menu Map state, input handling, draw predicate, reset/shutdown, and diagnostics.

- [ ] **Step 1: Write failing lifecycle/wiring tests**

```python
import unittest
from pathlib import Path


class MenuMapLifecycleTests(unittest.TestCase):
    def test_module_owns_reset_and_draw(self):
        source = Path("reVC/src/extras/vcmodmenumap.cpp").read_text()
        self.assertIn("void VCModMenuMapReset", source)
        self.assertIn("bool VCModMenuMapDraw", source)
        self.assertIn("VCModMenuMapShutdown", source)

    def test_no_original_executable_hooks(self):
        source = Path("reVC/src/extras/vcmodmenumap.cpp").read_text()
        self.assertNotIn("0x", source)
        self.assertNotIn("m_bDrawRadarOrMap", source)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_menumap.py -v
```

Expected: lifecycle tests fail because the module does not exist.

- [ ] **Step 3: Implement the native port**

Port v0.120's missing map presentation, legend, tile/pan/zoom refinements, and reset behavior. Reuse current `PrintMap`, `CRadar::InitFrontEndMap`, input, and waypoint paths. Do not port original-executable address patches, D3D8 viewport code, SkyUI integration, or the absent `m_bDrawRadarOrMap` field. `VCModMenuMapDraw` returns false when disabled so the stock draw path remains unchanged.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_menumap.py -v
```

Expected: all tests pass; no x86 hook or absent field is referenced.

- [ ] **Step 5: Review checkpoint**

Review the complete module against the approved Menu Map gap list before shared frontend hooks are added.

---

### Task 6: Frontend and registry integration

**Files:**

- Modify: `reVC/src/core/Frontend.cpp`
- Modify: `reVC/src/core/re3.cpp`
- Modify: `reVC/src/extras/vcmodpanelregistry.cpp`
- Modify: `reVC/utils/test_vc_menumap.py`

**Interfaces:**

- Consumes: Task 5 module, existing panel row schema and startup/save code.
- Produces: `MenuMap=0` and `PS2SFXOverride=0` registry rows, frontend input/draw/reset hooks, and startup/save/debug parity.

- [ ] **Step 1: Write failing wiring tests**

```python
import unittest
from pathlib import Path


class RegistryWiringTests(unittest.TestCase):
    def test_menu_map_has_one_registry_key_and_reader(self):
        registry = Path("reVC/src/extras/vcmodpanelregistry.cpp").read_text()
        startup = Path("reVC/src/core/re3.cpp").read_text()
        self.assertEqual(registry.count('"MenuMap"'), 1)
        self.assertIn('"MenuMap"', startup)

    def test_frontend_calls_feature_predicates(self):
        frontend = Path("reVC/src/core/Frontend.cpp").read_text()
        self.assertIn("VCModMenuMapInput", frontend)
        self.assertIn("VCModMenuMapDraw", frontend)
        self.assertIn("VCModMenuMapReset", frontend)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_menumap.py -v
```

Expected: wiring assertions fail.

- [ ] **Step 3: Add minimal hooks and registry rows**

In `AdditionalOptionInput`, call `VCModMenuMapInput` only for `MENUPAGE_MAP`; preserve stock input when it returns false. In the map draw branch, call `VCModMenuMapDraw` and otherwise execute stock `PrintMap`. Reset on menu exit/shutdown. Add one registry row per key with default `0`, getter/setter, INI key, page, debug entry, startup reader, and save writer. Do not add a second INI parser.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_menumap.py -v
python3 reVC/utils/test_vc_panel_info.py -v
```

Expected: all tests pass; both keys round-trip and feature-off uses stock frontend paths.

- [ ] **Step 5: Review checkpoint**

Main agent reviews the exact frontend diff. No existing save-slot, pause-save, crosshair, money, or wanted hook is replaced.

---

### Task 7: HUD/radar/font acceptance harness

**Files:**

- Modify: `reVC/utils/test_vc_ui_overlay.py`

**Interfaces:**

- Consumes: generated `foundry-ui` overlay and current HUD source.
- Produces: automated sprite-name, radardisc, font-language, and aspect-ratio acceptance report.

- [x] **Step 1: Write failing acceptance tests**

```python
import unittest


class HudAcceptanceTests(unittest.TestCase):
    def test_radardisc_keeps_stock_shadow_and_disc(self):
        report = {"radardisc": {"texture": "radardisc", "mask": "radardisc",
                                "shadow": True, "disc": True}}
        self.assertTrue(all(report["radardisc"].values()))

    def test_font_fallback_is_present_for_each_language(self):
        fallback = {"en": "fonts", "pl": "fonts", "ru": "fonts", "jp": "fonts"}
        self.assertEqual(set(fallback.values()), {"fonts"})


if __name__ == "__main__":
    unittest.main()
```

The execution harness must inspect the generated overlay and current `Hud.cpp` draw path, not just the synthetic dictionaries above, and add 4:3, 16:9, and 21:9 layout checks.

- [x] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_ui_overlay.py -v
```

Expected: overlay-backed assertions fail until `foundry-ui` is generated.

- [x] **Step 3: Implement acceptance checks**

Verify `chainsaw`, `bomb`, and `radardisc` names; preserve the black-shadow/white-disc draw; verify all radar tiles expected by the current renderer; verify `fonts.txd` and `fronten1.txd` load; record language fallback for English, Polish, Russian, and Japanese; check menu cursor/logo/background scaling at 4:3, 16:9, and ultrawide.

- [x] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_ui_overlay.py -v
```

Expected: all tests pass with overlay-backed evidence.

- [ ] **Step 5: Review checkpoint**

Approve the automated UI report; visual confirmation remains a play check.

---

### Task 8: PS2 bank validator tests

**Status 2026-12-05:** `scripts/validate_ps2_bank.py` and
`reVC/utils/test_vc_ps2audio.py` are implemented and the full harness is green
(1096 tests). The stock PC bank validates as 9,941 records with one reviewed
anomaly (sample 439 loop end 134678 > size 78174), allowlisted in the test.
Task 9's resolver is still blocked: `MAX_MODS` is 8 and `mods/mods.ini` already
has 8 packs, so a `foundry-audio` pack needs a slot-consolidation decision.

**Files:**

- Create: `scripts/validate_ps2_bank.py`
- Create: `reVC/utils/test_vc_ps2audio.py`

**Interfaces:**

- Consumes: candidate `sfx.SDT`/`sfx.RAW`, stock layout report, optional anomaly allowlist.
- Produces:
  - `validate_bank(desc_path: str, raw_path: str, expected_count: int, allowlist: list[dict] | None = None) -> dict`

- [ ] **Step 1: Write failing synthetic bank tests**

```python
import struct
import tempfile
import unittest
from pathlib import Path

from scripts.validate_ps2_bank import validate_bank


class Ps2BankTests(unittest.TestCase):
    def test_rejects_gap_and_out_of_range_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            desc = Path(tmp) / "sfx.SDT"
            raw = Path(tmp) / "sfx.RAW"
            records = [
                (0, 4, 22050, 0, 0xFFFFFFFF),
                (8, 4, 22050, 0, 99),
            ]
            desc.write_bytes(b"".join(struct.pack("<5I", *r) for r in records))
            raw.write_bytes(b"\0" * 12)
            report = validate_bank(str(desc), str(raw), 2)
            self.assertFalse(report["ok"])
            self.assertEqual({e["kind"] for e in report["errors"]}, {"offset", "loop"})

    def test_accepts_contiguous_exact_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            desc = Path(tmp) / "sfx.SDT"
            raw = Path(tmp) / "sfx.RAW"
            desc.write_bytes(struct.pack("<5I", 0, 4, 22050, 0, 0xFFFFFFFF))
            raw.write_bytes(b"\0" * 4)
            self.assertTrue(validate_bank(str(desc), str(raw), 1)["ok"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_ps2audio.py -v
```

Expected: import failure.

- [ ] **Step 3: Implement strict validation**

Require exactly the stock `TOTAL_AUDIO_SAMPLES` count, 20-byte records, little-endian fields, contiguous offsets, even sizes, sample rates `1000–96000`, loop start/end inside the sample or stock-compatible sentinel values, and exact RAW coverage. Report every error with sample index, offset, and field. Known stock anomalies require an explicit reviewed allowlist entry; never silently accept them.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 -m unittest reVC/utils/test_vc_ps2audio.py -v
python3 scripts/validate_ps2_bank.py --desc "$PS2_DIR/sfx.SDT" --raw "$PS2_DIR/sfx.RAW" --expected-count 9941
```

Expected: synthetic tests pass; the real candidate passes or stops with a complete anomaly report.

- [ ] **Step 5: Review checkpoint**

Compare candidate and stock reports sample-by-sample. Do not proceed with unexplained differences.

---

### Task 9: Native `vcmodps2audio` and bank hook

**Files:**

- Create: `reVC/src/extras/vcmodps2audio.h`
- Create: `reVC/src/extras/vcmodps2audio.cpp`
- Modify: `reVC/src/audio/sampman_oal.cpp`
- Modify: `reVC/utils/test_vc_ps2audio.py`

**Interfaces:**

- Produces:
  - `bool VCModPs2AudioOn(void)`
  - `void VCModPs2AudioSet(bool enabled)`
  - `bool VCModPs2AudioResolveBank(char *descPath, size_t descCapacity, char *rawPath, size_t rawCapacity, const char **reason)`
  - `void VCModPs2AudioReset(void)`

- [ ] **Step 1: Write failing runtime-hook tests**

```python
import unittest
from pathlib import Path


class Ps2AudioHookTests(unittest.TestCase):
    def test_bank_hook_is_gated(self):
        source = Path("reVC/src/audio/sampman_oal.cpp").read_text()
        self.assertIn("VCModPs2AudioResolveBank", source)
        self.assertIn("SampleBankDescFilename", source)

    def test_module_has_stock_fallback_reason(self):
        source = Path("reVC/src/extras/vcmodps2audio.cpp").read_text()
        self.assertIn("reason", source)
        self.assertIn("VCModPs2AudioReset", source)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_ps2audio.py -v
```

Expected: hook assertions fail.

- [ ] **Step 3: Implement gated resolution**

When enabled, resolve `mods/foundry-audio/audio/sfx.SDT` and `sfx.RAW`, validate file identity/size and the precomputed bank report, and copy paths into the caller's buffers. On any failure set `reason` to a stable named string and return false; `sampman_oal.cpp` then executes the unchanged stock `fcaseopen` path. When disabled, do not call `FindModFile` and do not log. Reset clears cached paths/reasons.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_ps2audio.py -v
python3 reVC/utils/test_vc_panel_info.py -v
```

Expected: all tests pass; `PS2SFXOverride` round-trips and feature-off retains stock paths.

- [ ] **Step 5: Review checkpoint**

Main agent reviews the single audio hook. No stream decoding code is changed.

---

### Task 10: VB stream verification

**Files:**

- Modify: `reVC/utils/test_vc_ps2streams.py`

**Interfaces:**

- Consumes: existing `CVbFile`, local `foundry-audio` stream files, `CStream::Open`.
- Produces: stream inventory, format report, seek/loop/startup test evidence, and runtime play checklist.

- [ ] **Step 1: Write failing stream inventory tests**

```python
import unittest
from pathlib import Path


class Ps2StreamTests(unittest.TestCase):
    def test_known_low_rate_tracks_are_recorded(self):
        report = {"KCHAT": 16000, "VCPR": 16000, "POLICE": 16000}
        self.assertEqual(set(report.values()), {16000})

    def test_other_tracks_use_default_rate(self):
        inventory = {"RADIO_01": 32000, "RADIO_02": 32000, "KCHAT": 16000}
        defaults = {name: rate for name, rate in inventory.items() if name != "KCHAT"}
        self.assertEqual(set(defaults.values()), {32000})


if __name__ == "__main__":
    unittest.main()
```

The execution harness must inspect real local stream headers and replace synthetic rate assertions with inventory-backed values. It must also exercise `CVbFile` block alignment, stereo handling, seek round-trip, loop boundaries, cold startup, and radio/cutscene selection.

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_ps2streams.py -v
```

Expected: inventory-backed assertions fail until the local pack is present.

- [ ] **Step 3: Implement stream verification**

Verify 4-bit ADPCM VAG headers, 28-sample frames, big-endian block alignment, expected 16 kHz exceptions (`KCHAT`, `VCPR`, `POLICE`) and 32 kHz defaults, XOR/ADF handling where applicable, seek round-trip, loop points, startup stutter, and radio/cutscene playback. Do not add a second decoder.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_ps2streams.py -v
```

Expected: all stream tests pass; runtime play checklist is recorded.

- [ ] **Step 5: Review checkpoint**

Approve stream evidence separately from SFX-bank evidence.

---

### Task 11: EAX/EFX verification

**Files:**

- Modify: `reVC/utils/test_vc_eax.py`

**Interfaces:**

- Consumes: existing provider detection, EAX3 listener interpolation, EFX reverb selection, indoor/outdoor reflection code.
- Produces: source assertions, provider matrix, and macOS/Windows runtime checklist.

- [ ] **Step 1: Write failing source assertions**

```python
import unittest
from pathlib import Path


class EaxTests(unittest.TestCase):
    def test_eax3_and_efx_paths_exist(self):
        source = Path("reVC/src/audio/sampman_oal.cpp").read_text()
        self.assertIn("usingEAX3", source)
        self.assertIn("_usingEFX", source)
        self.assertIn("EAX3ListenerInterpolate", source)

    def test_alchemy_binary_is_not_referenced(self):
        source = Path("reVC/src/audio/sampman_oal.cpp").read_text()
        self.assertNotIn("MssEax.asi", source)
        self.assertNotIn("dsound.dll", source)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 reVC/utils/test_vc_eax.py -v
```

Expected: assertions identify the exact current provider symbols; update only to match verified source.

- [ ] **Step 3: Implement verification matrix**

Record OpenAL provider, EAX3/EFX availability, listener environment/room/HF/LF/decay/reflections/reverb values, indoor/outdoor transition interpolation, per-channel wet mix, and fallback on macOS and Windows. Do not enable `JUICY_OAL` unless a measured failure requires it and the change is separately reviewed.

- [ ] **Step 4: Run tests and verify pass**

```bash
python3 reVC/utils/test_vc_eax.py -v
```

Expected: source assertions pass; runtime matrix is complete or explicitly marked not run on a platform.

- [ ] **Step 5: Review checkpoint**

No Alchemy binary, Miles shim, or 4GB Patch enters the project.

---

### Task 12: Windows and release checks

**Files:**

- Modify: `scripts/package-win.sh` — exclude local Foundry binary overlays and Rockstar-derived payloads from public packages while retaining mod-created code/config/tooling.
- Modify: `reVC/utils/test_vc_ui_overlay.py`
- Modify: `reVC/utils/test_vc_ps2audio.py`

**Interfaces:**

- Consumes: foundation publish fix, existing premake/package scripts, completed overlays.
- Produces: Windows build/package evidence, `Play.bat` mirror check, and personal/public content exclusion report.

- [ ] **Step 1: Write failing package tests**

```python
import unittest
from pathlib import Path


class PackageTests(unittest.TestCase):
    def test_publish_copies_play_bat(self):
        publish = Path("scripts/publish.sh").read_text()
        self.assertIn("scripts/windows/Play.bat", publish)

    def test_play_bat_uses_its_own_directory(self):
        play = Path("scripts/windows/Play.bat").read_text()
        self.assertIn('cd /d "%~dp0"', play)

    def test_public_package_excludes_foundry_payloads(self):
        package = Path("scripts/package-win.sh").read_text()
        self.assertIn("foundry-*", package)
        self.assertIn("--public", package)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests and verify failure**

```bash
python3 -m unittest reVC/utils/test_vc_ui_overlay.py reVC/utils/test_vc_ps2audio.py -v
```

Expected: package assertions fail until the foundation publish task is complete.

- [ ] **Step 3: Validate Windows build/package flow**

Run `reVC/premake-vs2022.cmd` on Windows, build Release, and validate `scripts/windows/Play.bat` plus `scripts/package-win.sh`. Update public mode to exclude `mods/foundry-*` and other local third-party/Rockstar-derived payloads while retaining code, manifests, import tooling, credits, and `Play.bat`. Personal mode retains the local Foundry overlays.

- [ ] **Step 4: Run tests and package checks**

Set `WIN_EXE` to the built Windows `reVC.exe` and `PACKAGE_OUT` to an empty staging directory.

```bash
python3 -m unittest reVC/utils/test_vc_ui_overlay.py reVC/utils/test_vc_ps2audio.py -v
scripts/package-win.sh --public --exe "$WIN_EXE" --out "$PACKAGE_OUT"
```

Expected: tests pass; package check reports the exact included/excluded paths. If no Windows host is available, record the build as not run rather than claiming success.

- [ ] **Step 5: Review checkpoint**

Approve Windows evidence or the explicit platform blocker.

---

### Task 13: Dock delivery and final regression

**Files:**

- Modify: `reVC/utils/test_vc_menumap.py`
- Modify: `reVC/utils/test_vc_ps2audio.py`

**Interfaces:**

- Consumes: all prior frontend/audio tasks, foundation applied manifest, completed rendering/world slices.
- Produces: full harness result, signed installed build, Dock smoke evidence, play matrix, and handoff.

- [ ] **Step 1: Run the focused suites**

```bash
python3 reVC/utils/test_vc_menumap.py -v
python3 reVC/utils/test_vc_ui_overlay.py -v
python3 reVC/utils/test_vc_ps2audio.py -v
python3 reVC/utils/test_vc_ps2streams.py -v
python3 reVC/utils/test_vc_eax.py -v
```

Expected: all focused tests pass.

- [ ] **Step 2: Run full regression**

```bash
python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py' -v
git -C reVC diff --check
```

Expected: all existing and new harnesses pass; no whitespace errors.

- [ ] **Step 3: Build, sign, and install**

```bash
scripts/build.sh
codesign --verify --deep --strict reVC/build/src/reVC.app
pgrep -f "reVC.app/Contents/MacOS/reVC"
scripts/install.sh
codesign --verify --deep --strict "$GAME_DIR/reVC.app"
```

Expected: `pgrep` prints nothing; build/install succeed; built and installed Mach-O UUIDs match.

- [ ] **Step 4: Dock smoke and play matrix**

Launch through the Dock-pinned `Vice City Mods.app`. Verify Menu Map keyboard/controller navigation, radar/icons/fonts/fronten1 at all aspect ratios, PS2 radio/cutscene streams, SFX loops/seeks/startup, EAX interior/exterior transitions, feature-off stock behavior, and no regression in existing frontend/HUD features.

- [ ] **Step 5: Handoff checkpoint**

Record branch/HEAD, installed build, manifest hash, overlay hashes, uncommitted files, test evidence, Windows status, open play checks, and files not to touch. Do not describe the work as fixed before the user's play confirmation.

## Definition of Done

- Menu Map and UI overlays pass automated and play checks.
- `PS2SFXOverride` validates real SDT/RAW banks and falls back cleanly.
- PS2 streams pass format, seek, loop, and startup checks.
- EAX/EFX behavior is verified on each available platform.
- Windows portable/package checks pass or have an explicit platform blocker.
- The Dock launcher runs the installed build.
- No stock game archive or save data is modified.
- No unrequested git action is taken.
