# 2026-12-10 — the overhead slabs: a second `IslandLOD1`, and 498 doubled instances

## Workspace

- `vc-mod` (repo `reVC`, branch `vcmods`, HEAD `1fc71479`); the uncommitted integration tree is
  untouched and no git action was taken.
- No build and no install ran: this is a data repair inside `mods/foundry-world` plus a fix in the
  Foundry merge tooling, which never enters the binary. Installed build stays `vcmods build 1072`.
  `pgrep -f "reVC.app/Contents/MacOS/reVC"` was empty before every write.
- Live pack: 11 level files rewritten in `~/Games/VC/mods/foundry-world/data/maps/`, each keeping a
  `.bak-20261210`. The same 11 files were rewritten in `.freebuff/foundry-real/output{,-final}` so a
  later install copy cannot restore the old bytes. `overlay.{dir,img}` were not touched
  (`mk-overlay.py --check` → `1519 entries, 1335000 sectors, ok`).

## What the slabs were

### 1. A second `IslandLOD1` at the mainland anchor

Stock instantiates `IslandLOD1` exactly once, in `mansion.ipl:144`:

```
2544, IslandLOD1, 2, -1222.110107, -1091.085693, 25.77120781, 1, 1, 1, 0, 0, 0, 1
```

The map-fix mansion file used as the Foundry source replaces that line with the **mainland anchor**
(`-1052.939697, -72.16040039, 161.1144714`, the coordinates `IslandLODmainland` uses in
`islandsf.ipl:3`) because it ships its own replacement hull. `merge_level_file` identified instances
by ID **and exact position**, so the moved line was appended instead of replacing the stock one and
the pack carried both.

With the stock mesh restored on 2026-12-09 (dropped overlay `ISLANDLOD1.DFF`), that second placement
became a 1 314 m × 1 098 m × 140 m textured shell:

| placement | mesh | world extent |
|---|---|---|
| `mansion.ipl:144` (stock) | x ±657, y ±549, z ±70 | z −44 … 96 |
| appended copy | same mesh | **z 91 … 231**, x −1879 … −227, y −1645 … 1615 |

The airport (`x −1802 … −908, y −1850 … −739`) and Fort Baxter (`x −1829 … −1232, y −798 … −90`)
both sit under it: the enormous sheets hanging over the guard tower in the 12-08 shots are that hull,
and it is why dropping the broken overlay mesh did not remove them. Its own textures
(`islandmanext1`) give the yellow corrugated and brown mottled look.

### 2. 498 instances doubled by the same key

The map-fix level files are re-serialized with four decimals where stock carries float32 precision, so
the same object differs in its last digits and the merge appended a second copy at the same place.
Counting ID + model with a 1 cm tolerance, 570 instances were doubled; 498 of them within a
centimetre. Every palm, lamppost, bench and LOD in eleven districts existed twice and z-fought:

| file | instances before | after | removed |
|---|---|---|---|
| `bridge/bridge.ipl` | 59 | 51 | 8 |
| `docks/docks.ipl` | 294 | 292 | 2 |
| `downtows/downtows.ipl` | 290 | 268 | 22 |
| `golf/golf.ipl` | 218 | 186 | 32 |
| `littleha/littleha.ipl` | 716 | 692 | 24 |
| `mansion/mansion.ipl` | 227 | 174 | 53 (52 doubles + the `IslandLOD1` copy) |
| `nbeachw/nbeachw.ipl` | 439 | 412 | 27 |
| `oceandn/oceandn.ipl` | 916 | 781 | 135 |
| `oceandrv/oceandrv.ipl` | 536 | 470 | 66 |
| `starisl/starisl.ipl` | 442 | 386 | 56 |
| `washints/washints.ipl` | 762 | 688 | 74 |

The 30 cm displacements (`ap_gatesA`, the airport `veg_palmkb*` runs, Little Haiti cardboard boxes)
are the map fix's own moves and were kept, as were the 99 genuinely new placements.

## What changed

### Code — instance identity in the Foundry merge

`scripts/foundry_assets.py` (workspace-level tooling, not part of the reVC build):

- `merge_level_file` now pairs an `inst` line with the base record of the same ID and model when
  their positions are within `_INSTANCE_MATCH_TOLERANCE` (1 cm), nearest first, one-to-one
  (`_instance_record`, `_claim_instance`, `_claim_near_instance`). Exact-key hits still win, so
  nothing else about the merge changes; a move beyond a centimetre is still a new record.
- `reVC/utils/test_vc_foundry_conflicts.py` gained three tests: a re-serialized instance replaces
  instead of doubling, rounding pairs do not steal each other's base line, and a 30 cm move is still
  appended. `python3 -m unittest discover -s utils -p 'test_vc_foundry*.py'` → **250 tests OK**.

### Data — staging source corrected

- `.freebuff/foundry-real/staging/foundry-world/data/maps/mansion/mansion.ipl`: the `IslandLOD1`
  line is back at the stock placement, so a rebuild produces stock's single instance.
- `mansion.ide` in `staging`, `output` and `output-final`: `2544, IslandLOD1, islandmanext1, 1, 1000,
  256` (stock), matching the 2026-12-09 revert of the live file. The map fix had set
  `islandlolodm` / `2000`, written for the hull that was dropped.

### Data — the 11 level files regenerated

Rebuilt as `merge_level_file(stock, staging)` with the fixed key and written to all three trees by
`.freebuff/foundry-real/fix-lod-double.py` (dry run by default, `--apply` writes, keeps
`.bak-20261210`).

## Verified

- `output`, `output-final` and the live pack are byte-identical to `merge(stock, staging)` for all 21
  level files.
- One-to-one instance check over the 21 level files: stock holds 7 263 instances, the pack 7 362.
  Every pack line claims exactly one stock line of the same model within 1 cm, with **0 stock lines
  unclaimed** (nothing is drawn twice); the 99 extra lines are the map fix's own placements — 8 at
  1–5 cm, 64 at 5–50 cm, 22 beyond 50 cm, 5 with no stock counterpart. Every line is 12 or 13 fields
  with numeric values.
- `IslandLOD1` is instanced once, at the stock anchor, with stock's TXD and 1 000 m draw distance;
  `IslandLOD2` is unchanged at its stock anchor.
- Live hashes of the rewritten files: `bridge b58f92b0…`, `docks d227f971…`, `downtows 1fb3efed…`,
  `golf e1b51fd1…`, `littleha 58a62509…`, `mansion 7ead6a86…`, `nbeachw 0c29c81c…`,
  `oceandn 2cb0b44a…`, `oceandrv 56374b78…`, `starisl a5629d63…`, `washints 9b57f656…`.
- Rollback is per file: restore `<name>.ipl.bak-20261210`.

## Still open — the one candidate left at the airport

`NO BACKFACE CULL` is on (`~/Library/Application Support/reVC/reVC.ini`,
`DisableBackfaceCulling=1`, panel row 13, registry default `1`). With the stock mesh restored, the
only surfaces of `IslandLOD1` over the airport are its LOD terrain and terminal pieces:

| area | hull triangles | height (world z) |
|---|---|---|
| airport, whole rect | 2 giant terrain triangles | **10.4 … 14.1** (81 262 m² + 45 987 m²) |
| terminal A | 21 triangles | 27 … 55, 1 001 m² total |
| Fort Baxter | none | highest hull surface there is 33 m |

Stock never shows them: the player's eye is *below* the 10–14 m sheet, whose faces point up, so
backface culling hides it. With culling disabled the inside is drawn: a flat textured ceiling about
ten metres above the whole airport apron, continuous with the terminal LOD pieces. That is what a
remaining "slab across the terminal" would be, and it is stock data at a stock placement — not
broken geometry.

One-click test: turn `NO BACKFACE CULL` off (FOUNDRY page, row 13), reload, and re-shoot Fort Baxter
gate and the terminal A car park. Turning it off changes no asset and no other setting.

Other candidates, none in the reported spot:

- **`ISLANDLOD2.DFF` overlay** — 2 659 tris vs stock 2 320, local x −819 … 651 vs −651 … 651 (168 m
  wider west), world z −14 … 130 at `(312, −944, 58)`: over Vice Beach, not the airport. Worth the
  same bounds check as `ISLANDLOD1` got before it is trusted.
- The inflated re-exports listed in `2026-12-09-airport-fort-baxter-slabs.md`
  (`WSHBUILDWS08`, `LODBUILDWS08`, `WSHBUILDWS42`, `CONCERTH12`, `LODNGST2MESH`).
- `Invalid raster format` repeats in `reVC.log` are the mip-rebuild fallback and do not touch pixels.

## Rebuild caveat

The level-data fixes survive a Foundry rebuild; the overlay drops do not. The staging tree still holds
the wrong `islandlod1.dff` (5 605 tris / 11 043 verts) and `cdseabed08.dff`, so a rebuild restores
`ISLANDLOD1.DFF` and `CDSEA*` to `overlay` and brings the 2026-12-08 slabs back. Re-apply
`scripts/foundry_drop_members.py` afterwards, or fix the export step first.

## How to confirm

1. Launch from the Dock-pinned `~/Games/VC/Vice City Mods.app` (no session running first) and go to
   the Fort Baxter gate looking up, then the airport car park looking at terminal A.
2. Expected at Fort Baxter: no sheets overhead. Expected in the eleven districts: single props, no
   shimmer or speckle from a doubled copy.
3. If a flat textured sheet remains over the apron at about ten metres, turn `NO BACKFACE CULL` off
   and compare before touching any asset.

## Do not touch

- `~/Games/VC/data/`, `models/gta3.{dir,img}`, `anim/`, `~/Library/Application Support/reVC/`.
- `mods/foundry-world/overlay.{dir,img}` — `.pre-drop` is the only rollback and still contains the
  broken `ISLANDLOD1.DFF`; restoring it brings the slabs back.
- Do not reapply the 2026-12-08 terminal-A extras removal (`933 1014 1024 1026 1028 1029 1031`);
  `docs/handoff/2026-12-08-airport-terminal-parts.md` explains why.
