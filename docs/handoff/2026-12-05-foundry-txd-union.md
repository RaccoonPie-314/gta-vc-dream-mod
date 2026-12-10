# Handoff — 2026-12-05 — Foundry world texture union (untextured map surfaces)

## Workspace

- Project `vc-mod`; engine checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the
  uncommitted 143-file integration tree. No git action was taken: no commit, stage,
  branch, tag, push, reset, checkout, clean or stash.
- Install root `~/Games/VC`, installed binary `vcmods build 1065` (built
  `reVC.app/Contents/MacOS/reVC`, 2026-12-05 15:54). Manifest `~/Games/VC/mods/mods.ini`
  is 8 lines, sha256 `4e13641c…` (unchanged by this work).
- No game session was running while the overlay was rebuilt; the game was not launched.
- Data change only: no engine source was touched, so the installed binary stays 1065 and
  no build/install is needed. The launcher reads `~/Games/VC/mods` directly.

## Verdict

The white/yellow untextured boxes around the airport and Fort Baxter were missing
texture names, not a renderer or VRTP quality problem.

A Foundry group resolves a colliding `.txd` to a single file: VRTP wins the collision,
so the pack carries VRTP's dictionary and Map Fixes' same-named dictionary is dropped
whole. Map Fixes' DFFs still reference texture names that only its own dictionary
carried. The engine resolves a material texture only from the model's current
dictionary plus `GENERIC` (`customFindCB` in `reVC/src/extras/custompipes.cpp`), never
from a sibling dictionary, so each such name renders untextured.

The differential against stock (stock DFF + stock TXD, current duplicate winners,
current `GENERIC`) measured **38 placed models / 53 instances** newly losing textures.
`ISLANDLOD1` at `(-1222.11, -1091.09, 25.77)` in `mansion.ipl` alone lost 12, because
Map Fixes' `mansion.ide` reassigns `islandmanext1` → `islandlolodm` and its
`islandlolodm.txd` lacks the names the island LOD asks for.

## Applied fix

The live `mods/foundry-world` overlay was repaired in place, member by member, with the
new `scripts/foundry_txd_union.py` and rebuilt by `scripts/mk-overlay.py`. No other pack
was touched and no manifest line was added, so the image-slot budget is unchanged.

| | Before | After |
| --- | ---: | ---: |
| Entries | 1,556 | 1,556 |
| Sectors | 1,334,641 | 1,335,305 |
| `overlay.img` bytes | 2,733,344,768 | 2,734,704,640 |
| `overlay.dir` sha256 | `6fa24c12…` | `fb388f08…` |
| `overlay.img` sha256 | `758e32fa…` | `197cce6c…` |

- 24 dictionaries, 72 texture chunks, 1,369,320 bytes of chunk data.
- Source of the restored chunks: 51 from Map Fixes' same-named dictionary, 16 from
  stock `gta3.img`, 5 from a sibling dictionary in the pack (HD copy retained).
- `MAN_POOL1.TXD` regained `glasswater`; `GENERIC.TXD` regained `pavebsand2564` and
  `whiteroadline_64`; `STAR4.TXD` regained `white wood2`; `ISLANDLOLODM.TXD` regained 10
  names including `dustyconcrete128`, `parking256`, the `lodntoon04_*` set and the dock
  cargo/rustship set.
- Full per-dictionary mapping: `.freebuff/foundry-txd-union/txd-union-applied.json`.
- Original image and directory preserved at
  `.freebuff/backups/2026-12-05-foundry-world-overlay/`
  (`overlay.dir` `6fa24c12…`, `overlay.img` `758e32fa…`).
- Both live overlay files were normalised to mode 0644 (the rebuild wrote 0600).

Reproduce the pass (unpack the live overlay, then rewrite the 24 members):

    scripts/foundry_txd_union.py --members <unpacked-overlay> \
        --mapfixes <mapfixes>/models --report txd-union.json --apply
    scripts/mk-overlay.py <unpacked-overlay> --out ~/Games/VC/mods/foundry-world/overlay

`--mapfixes` is the Map Fixes tree extracted from
`.freebuff/foundry-archives/VCMapFixes 2.3.rar` with
`bsdtar -xf "VCMapFixes 2.3.rar" -C <dir> '*.txd' '*.ide' '*.ipl'` (`7zz` cannot read
this RAR). The tool is a dry run without `--apply` and is idempotent: a second run
reports 0 changed.

## Verification

- `scripts/mk-overlay.py --check ~/Games/VC/mods/foundry-world/overlay` →
  `1556 entries, 1335305 sectors, ok`.
- Re-ran the placed-instance differential against the live overlay: **53 → 3**
  instances. Only the two models in "Residual" remain.
- Every patched dictionary validates: root chunk `0x16` within its entry, `struct`
  texture count equals the number of `0x15` chunks, every texture is platform 8, walk
  ends exactly at the root size.
- The live image bytes equal the patched members (up to sector padding) for all 24.
- No later pack shadows any patched name: `foundry-models` shares 7 names with
  `foundry-world` (`AIRPLAN`, `AIRTRAIN`, `APJUMBON`, `AP_JUMBOS`, `BOATHOUSE`,
  `PREDATOR` TXDs and `YT_TMP_BOAT.DFF`) and none of them is patched; `foundry-ui`,
  `hd-icons` and `ai-weapon-upscale` share none.

## Residual: 3 names, 2 models

These names exist in no mounted archive and no enabled overlay — checked against
`models/gta3.img`, `models/txd.img` and all eight pack overlays:

| Model | Instances | Missing |
| --- | ---: | --- |
| `ISLANDLOD1` | 2 (`mansion.ipl`) | `lodntoon_newbitc`, `test_lod2` |
| `MAN_XCHANDELIERS` | 1 (`mansion.ipl`) | `man_gold_statue_2564` |

They are new materials in Map Fixes' DFFs, not names stock resolved. Two look like
typos in the DFF rather than missing assets: `lodntoon_newbit_c` exists in
`DT_LOD.TXD`, and `man_gold_statue_256` exists in `MAN_SCARFACE.TXD`. `test_lod2` has
no near match. No alias chunk was invented: the engine would then paint a guessed
texture, and stock 1:1 says not to substitute authored content. Decide explicitly
whether to add alias chunks from those two dictionaries or leave the three materials
as authored.

## Tooling

`scripts/foundry_txd_union.py` (new, uncommitted with the integration tree) completes
dictionaries before an overlay is built: for each member TXD it takes the names the
current winner kept, then the same-named Map Fixes and stock dictionaries, then any
sibling/Map Fixes/stock dictionary that carries a still-missing name. It collapses
repeated names (first wins, as `TexDictionary::find` reads them) and copies texture
chunks byte for byte, so nothing is decoded or re-encoded. `--check` exits non-zero
while a repairable gap remains.

## Next steps

1. Play-check from the Dock around the airport / Fort Baxter and the mansion:
   `ISLANDLOD1`, the `MAN_*` interiors, the mall (`MALLTOTAL`), the lighthouse
   (`OD_LIGHTHOUSEIN`) and any pool (`MAN_POOL1`). Capture `~/Games/VC/reVC.log` this
   time — the last 8-pack run still has no log, so duplicate-TXD and texture-failure
   lines are unavailable.
2. Decide on the three residual names.
3. If `foundry-world` is ever rebuilt from `.freebuff/foundry-real/staging`, run the
   union pass again before `mk-overlay.py`; the staging tree itself was not edited, so
   a rebuild reproduces the old hole. Folding the pass into the Foundry planner would
   change the recorded plan/staging hashes and was deliberately left out.

## Files not to touch

- `~/Games/VC/` game data and saves/settings; `anim/cuts.img`, `anim/cuts.dir`,
  `anim/ped.ifp`. The live overlay is mod data, not Rockstar data, but back it up
  before another rewrite.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/`,
  `.freebuff/foundry-real/staging/` and the `mods.ini.pre-*` backups.
- `.freebuff/backups/2026-12-05-foundry-world-overlay/` — rollback pair for this fix.

## Paste-ready next-session prompt

Continue in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus the uncommitted
tree. The airport/Fort Baxter untextured surfaces are fixed in data: the live
`mods/foundry-world` overlay was rebuilt after `scripts/foundry_txd_union.py --apply`
restored 72 texture chunks across 24 dictionaries (2,734,704,640 bytes; `overlay.dir`
`fb388f08…`), original backed up at
`.freebuff/backups/2026-12-05-foundry-world-overlay/`. `mk-overlay.py --check` passes,
the placed-instance differential dropped from 53 to 3, and the patched dictionaries
validate. Installed binary is still `vcmods build 1065`; no rebuild was needed. Only
`ISLANDLOD1` ×2 (`lodntoon_newbitc`, `test_lod2`) and `MAN_XCHANDELIERS` ×1
(`man_gold_statue_2564`) remain untextured, with `lodntoon_newbit_c` and
`man_gold_statue_256` the likely intended names. Next: play-check from the Dock with a
log capture, then decide whether to alias those three. Do not commit/mutate git, do not
launch without the user's play session, do not edit staging or stock game data.
