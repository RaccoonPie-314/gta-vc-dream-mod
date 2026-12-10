# 2026-12-09 — airport / Fort Baxter giant textured slabs: broken overlay geometry found and dropped

## Workspace

- `vc-mod` (`reVC`, branch `vcmods`, HEAD `1fc71479`, uncommitted integration tree untouched; no commit, stage, branch, tag, push, reset, checkout, clean or stash).
- No build or install was run — nothing under `reVC.app` changed. No game session was running at any point
  (`pgrep -f "reVC.app/Contents/MacOS/reVC"` empty before each write).
- Installed build: `vcmods build 1071` (installed 2026-12-08 14:43). `mods/mods.ini` lists 8 packs; the last
  launch logged `packs 8: foundry-base+overlay wheelsage rsbrdg1_dt_neon billie-jean foundry-models+overlay
  foundry-world+overlay foundry-ui+overlay hd-icons+overlay ai-weapon-upscale+overlay` and
  `[car 1 world 0 dual 1 backface 1 ycbcr 1 rim 1 gloss 1]` — i.e. **WORLD PIPE off** on that run. The four
  screenshots below still show the slabs with the world pipe already off, so the pipe is not the cause.

## What the user reported

Four dashboard shots (`~/.hermes/cache/images/dashboard_20261208_*`):

- **12:49, Fort Baxter** — several enormous flat textured slabs overhead and to the right, hanging into the sky
  above the guard tower, angled, cut off by the top of the frame.
- **13:33, airport terminal A from the car park** — one huge brown wall/slab with a thin spike running diagonally
  left, filling the middle of the frame where the terminal body should be; the terminal tower and the small
  "INTERNATIONAL AIRPORT" sign wall are correct beside it.
- **13:33, Fort Baxter gate** — two big brown slabs floating over the truck, again above head height.
- **13:33, terminal A front** — this view looks correct (sign wall, window bands, boarding bridges, tower).

So the defect tracks *the models* being drawn, not the viewpoint, not the world pipe and not missing textures
(the slabs are textured).

## Proven cause: two families of broken re-exports in `foundry-world/overlay`

The Foundry world pack replaces 635 stock DFFs and adds 127 of its own (600 and 125 after this fix: 37 members
were dropped, 35 of them stock overrides and 2 overlay-only). Both families carried **wrong vertex data** —
one re-exported from the wrong source, the others with a flattened triangle list.

### 1. `ISLANDLOD1.DFF` — the whole-map mainland hull substituted for the airport-island LOD

| | x | y | z | tris | verts |
|---|---|---|---|---|---|
| overlay | −826 … 826 | −1573 … 1687 | −205.4 … 210.3 | 5 605 | 11 043 |
| stock | −657 … 657 | −549 … 549 | −70.0 … 70.0 | 2 193 | 3 823 |

The overlay file's bounds are **identical to `ISLANDLODMAINLAND`**, not to `ISLANDLOD1`: a 1 652 m × 3 260 m
mesh reaching 210 m up where stock is a 1 314 m × 1 098 m hull reaching 70 m.

`ISLANDLOD1` is instanced twice, and both placements sit on the mainland:

- `islandsf.ipl:144` → `2544, IslandLOD1, 2, -1222.110107, -1091.085693, 25.77120781` (also mirrored in the
  `foundry-world` copy of `islandsf.ipl`) — **between the airport and Fort Baxter**.
- `mansion.ipl:221` → `2544, IslandLOD1, 2, -1052.939697, -72.16040039, 161.1144714`.

At the first placement the overlay mesh occupies **x −2 048 … −396, y −2 664 … 596, z −179 … +236**; at the
second, **x −1 879 … −227, y −1 645 … 1 615, z −44 … +371**. That is a textured hull floating up to 236 m (and
371 m over Starfish Island) directly above the airport and Fort Baxter: exactly the slabs in the two shots.

The rectangles really do cover the two places in the shots: `airport.ipl` instances span x −1 802 … −908,
y −1 850 … −739 (terminal A at `870, ap_terminA_01, 0, -1435.706787, -855.2133179, 35.34555054`), and
`airportN.ipl` — the Fort Baxter apron north of the civilian terminal — spans x −1 829 … −1 232,
y −798 … −90. Both lie inside the first placement, which is why one bad model looked like two separate
defects: a slab over the guard towers and a slab across the terminal car park.

The banded, corrugated look is the mesh itself: the stock `ISLANDLOD1` references 52 LOD textures, among them
`lod_old_corugwal2` (corrugated wall), `lod_ap_tarmac`, `greywallb128` and `crgoshp`-era `rustship02`. That is
the yellow corrugated panel and brown mottle in the shots — the slabs were never untextured.

The pack had also re-pointed the model's texture dictionary: `mansion.ide:84` reads
`2544, IslandLOD1, islandlolodm, 1, 1000, 256` instead of stock `islandmanext1`. That line was written for the
mainland-hull mesh it shipped — `ISLANDLOLODM` covers 117 of that hull's 120 texture names, `ISLANDMANEXT1`
only 50 — but 9 of the restored stock mesh's 52 names are missing from `ISLANDLOLODM` (`greywallb128`,
`icebot01`, `icetop01`, `lod_carparkwall1_32`, `lod_dock4301`, `lod_dockhedge`, `lod_dockhouse03`,
`lod_dockhouse05`, `rustship02`), so the line was reverted to `islandmanext1`, which covers all 52.

### 2. The `CDSEA*` seabed family — 33 tiles collapsed to one triangle, one tile blown up to 5.4 km

Most tiles kept their full vertex list but had `numTriangles` written as `1`; `CDSEABED08` was re-exported
from an entirely different mesh.

| model | overlay tris / verts | stock tris / verts |
|---|---|---|
| `CDSEABED01.DFF` | 1 / 73 | 91 / 90 |
| `CDSEABED03.DFF` | 1 / 45 | 98 / 69 |
| `CDSEABED08.DFF` | **1 602 / 3 888** | 60 / 62 |
| `CDSEABED24.DFF` | 1 / 248 | 14 / 26 |
| … (30 more, all `1` tri) | | |

`CDSEABED08` is the worst: overlay x −2 869 … 2 581, y −2 885 … 2 212 (5.4 km × 5.1 km), 1 116 of its 3 888
vertices more than 1.5 km from the origin, longest triangle edge **1 493 m**; stock is 62 vertices over
±237 m × ±296 m, longest edge 178 m. Instanced at `(-272.208008, 194.5378113, -143.2311554)` it covers
**x −3 141 … 2 308, y −2 691 … 2 406, z −143 … +6.3 m** — one textured sheet across the entire map, poking
through the water surface.

Each of those tiles then renders as a single triangle spanning 200–800 m: a large flat textured sheet at sea
level, which is the "scattered texture" seen at the water line and through the terminal windows.

`CDSEABED20B.DFF` and `CDSEABED40.DFF` exist **only** in the overlay (no stock member) and have **no `ipl`
instance at all**, so dropping them cannot show.

## Fix applied

Four changes, all in `~/Games/VC/mods/foundry-world`. Nothing under `data/`, `models/`, `anim/` or
`~/Library/Application Support/reVC/` was touched, and no build or install ran.

New, reproducible tool: **`scripts/foundry_drop_members.py`** (repo, uncommitted). It rebuilds a `.dir`/`.img`
pair without the named members, copying every survivor byte for byte, repacking contiguously, then re-reading and
hashing the staged pair before publishing it; the previous files are kept as `<prefix>.{dir,img}.pre-drop`.

```
# 1) seabed family (36 members)
scripts/foundry_drop_members.py ~/Games/VC/mods/foundry-world/overlay --drop 'CDSEA*.dff'
# 2) the mainland hull masquerading as the island LOD
scripts/foundry_drop_members.py ~/Games/VC/mods/foundry-world/overlay --drop 'ISLANDLOD1.DFF'
```

Members whose name is absent from the overlay resolve from stock `models/gta3.img` (the engine scans images from
the last index down), so `CDSEAAN`, `CDSEABED01…33` and `ISLANDLOD1` now load their correct stock geometry.

Two IDE edits were reverted with the geometry, because they were written for the replacement meshes:

- `data/maps/mansion/mansion.ide:84` — `IslandLOD1`'s TXD back to `islandmanext1` (see the 9 missing texture
  names above). Backup `mansion.ide.bak-20261209`.
- `data/maps/islandsf/islandsf.ide` — the pack had set the OBJS **flags** field of `cdseabed01…33` and
  `cdseaan` from stock `288` to `0` (`cdseabed08` to `256`). Field 6 of an OBJS line is flags, not draw
  distance; `288` = `0x120` = `m_ignoreDrawDist | m_ignoreLight` (`src/core/FileLoader.cpp:727`), so the pack
  had made the seabed obey its 700 m draw distance and take lighting. Restored to `288` on all 34 lines;
  `islandsf.ide` is now byte-identical to the stock file apart from line endings. Backup
  `islandsf.ide.bak-20261209`.

The bad source assets are still in the Foundry staging tree, unmodified, if a corrected re-export is ever needed:

- `.freebuff/foundry-real/staging/foundry-world/islandlod1.dff` — 397 605 B, sha256 `7718e29799d7…`, 5 605
  tris / 11 043 verts.
- `.freebuff/foundry-real/staging/foundry-world/cdseabed08.dff` — 131 210 B, sha256 `c3acfadcdbf1…`,
  1 602 tris / 3 888 verts.

The same `mansion.ide` line exists in five Foundry build trees (`.freebuff/foundry-real/staging/…`,
`output/…`, `output-final/…` and two `foundry-install/…`), so a pack rebuild from those copies would put the
wrong TXD back unless the line is fixed there too.

The pack's own inventory says both meshes are plain re-exports: `foundry-world-staging-inventory.json`
`files[604]` lists `islandlod1.dff` with `source_member: models/gta3.img/IslandLOD1.dff`. The file it produced
does not have that member's bounds, so the export step — not the stock archive — is what went wrong, and the
same applies to `cdseabed08.dff`. A corrected Foundry export would have to resolve that; until then the dropped
members are the safe fix.

Result, verified after each run:

- `foundry-world/overlay`: **1 556 → 1 520 → 1 519** members; `.img` 2 734 704 640 B → 2 734 080 000 B.
- `python3 scripts/mk-overlay.py --check ~/Games/VC/mods/foundry-world/overlay` → `1519 entries, 1335000 sectors, ok`.
- 25 randomly sampled kept members are byte-identical to the pre-drop image; 1 519 of 1 519 are contiguous.
- No `CDSEA*` and no `ISLANDLOD1.DFF` remain in the overlay; `ISLANDLOD1` and all 34 `CDSEABEDxx` names exist
  in stock `gta3.dir`; only `CDSEABED20B`/`CDSEABED40` have no stock member and no instance anywhere.
- Every other member of the pack is untouched — in particular the airport TXDs and the whole `foundry-models`,
  `foundry-base` and UI packs.

**Caveat on rollback:** the second run replaced the `.pre-drop` backup with the state after the seabed drop, so
the only on-disk backup (`overlay.{dir,img}.pre-drop`) is *seabed-dropped, `ISLANDLOD1` present*. Restoring it
brings the slabs back; restoring the 36 seabed members is a `foundry` pipeline rebuild, not a file copy.

## Ruled out along the way

- **World pipe** — the last launch ran with `world 0`; `worldRenderCB` uses `rw::gl3::defaultInstanceCB`
  with `setupVertexInput`, so vertex layout is stock. `default_UV2_vert.inc` sampling an absent UV2 set gives
  a wrong lightmap, not displaced vertices.
- **Missing textures** — the slabs carry `islandlolodm`/`islandmanext1` LOD textures; the airport and Fort
  Baxter TXDs are HD re-encodes with full name coverage.
- **Fort Baxter's own overrides** — `MC_GROUND1` and `MC_GROUND3` (the base ground sheets) have stock extents
  (±128 × ±145 and ±113 × ±113, longest edge 56 m / 99 m); `MC_GROUND3` only shifts z by 21 m, which is terrain
  slope. `AP_*` overrides around the terminal and base all have stock-sized bounding boxes.
- **Instance transforms** — no `ipl` in stock or pack has |scale| > 3; all scales are 1.
- **Terminal A geometry** — the overlay ships no airport DFF at all, only the TXDs, and the seven terminal-A
  extras sit at the stock transform.

## Still open — secondary findings, not the slabs

- **`NO BACKFACE CULL` is on** (`~/Library/Application Support/reVC/reVC.ini`, `DisableBackfaceCulling=1`, panel
  row 13, status line `backface 1`). With it on, every building's inside faces are drawn, which is why the
  terminal shows a flat brown wall and a wedge from the car-park side while the front view is correct. This is a
  **one-click check**: with the slabs' geometry now fixed, turn `NO BACKFACE CULL` off and re-shoot the two
  views; what remains that is brown and flat is then genuinely missing texture, not culling.
- **`Invalid raster format`, 2 951 lines in the newest launch** (`vendor/librw/src/gl/gl3raster.cpp:748`, from
  `raster->toImage()` in `src/extras/vcmodmips.cpp:112`). `MipsRebuildWithChain` returns nil and the module
  falls back before touching the raster (`VCMOD_MIPS_PLAN_FALLBACK`), so pixels are unaffected — those textures
  simply never get a mip chain. `reVC.log` is appended across launches (98 runs, 64 967 lines total), so the log
  count is cumulative, not per run.
- **Overlay airport TXDs are 10–11× stock** and DXT (`AP_TERMINAL1.TXD` 3 016 704 B vs 274 432 B; texture format
  `0x8200` vs stock `0x0200`). Stock and overlay carry the same 10 texture names, so the TXD union work is sound;
  the size is the upscale, not a collision.
- **Inflated re-exports, not in the sky, worth a later pass:** `WSHBUILDWS08` 150 m vs 19 m, `LODBUILDWS08`
  118 m vs 18 m, `WSHBUILDWS42` 166 m vs 74 m, `CONCERTH12` 61.5 m vs 26.6 m, `LODNGST2MESH` 26 m vs 139 m.
  These change a building's size, not the whole map, and none reaches altitude, so they are not the slabs.
- **Terminal A status: unchanged and correct.** The seven extras (`933 1014 1024 1026 1028 1029 1031`) are stock
  models placed at the stock transform; the overlay carries no airport DFF at all, only the TXDs. The 12-08
  restore was right; **do not reapply the 12-08 extras removal** (`docs/handoff/2026-12-08-airport-terminal-parts.md`).

## How to confirm

1. Launch from the Dock-pinned `~/Games/VC/Vice City Mods.app` (no session running first) and go to the two
   places in the 12:49 shot: Fort Baxter gate looking up, and the airport car park looking at terminal A.
2. Expected: no slabs overhead, terminal A still complete. If a flat brown surface remains on the terminal body,
   turn `NO BACKFACE CULL` off in the panel (FOUNDRY page, row 13) and compare before touching any asset.
3. If something persists, the next suspects are the inflated re-exports listed above, in the order given.

## Files not to touch

- Stock game data: `~/Games/VC/data/`, `~/Games/VC/models/gta3.*`, `~/Games/VC/models/txd.*`,
  `~/Games/VC/anim/` (immutable; `cuts.img` cannot be rebuilt), `~/Library/Application Support/reVC/` saves.
- `~/Games/VC/mods/foundry-world/overlay.{dir,img}.pre-drop` — the only rollback copy (state: seabed dropped,
  `ISLANDLOD1` present).
- `~/Games/VC/mods/foundry-world/data/maps/mansion/mansion.ide.bak-20261209` and
  `.../islandsf/islandsf.ide.bak-20261209` — the pack's original lines, if the drop is ever reversed.
- The other seven packs, `mods/mods.ini` order, `docs/handoff/2026-12-06-airport-fort-baxter-fix.md` and
  `docs/handoff/2026-12-08-airport-terminal-parts.md` (their findings still hold).

## Paste-ready next-session prompt

```
Airport/Fort Baxter giant textured slabs: cause found and fixed on disk, not play-checked. The foundry-world
overlay held two families of broken re-exports: ISLANDLOD1.DFF was the mainland's hull (x±826 y-1573..1687
z±205, 3260 m) instead of the small island LOD (x±657 y±549 z±70), so at its islandsf instance
(-1222,-1091,25.8) it floated a textured hull up to 236 m over the airport and Fort Baxter; and 33 CDSEABEDxx
tiles were re-exported with 1 triangle each, CDSEABED08 covering 5.4 km x 5.1 km with a 1493 m triangle edge,
topping out +6 m above water. Dropped both from mods/foundry-world/overlay with the new
scripts/foundry_drop_members.py (1556 -> 1519 members, mk-overlay --check ok, 25/25 sampled members
byte-identical, backup overlay.{dir,img}.pre-drop). Also reverted the IDE lines the pack wrote for those meshes:
mansion.ide:84 IslandLOD1 TXD back to islandmanext1 (islandlolodm misses 9 of the stock mesh's 52 texture
names), and islandsf.ide flags back to 288 on cdseabed01..33+cdseaan (pack had 0/256, which drops ignoreDrawDist
and ignoreLight), so islandsf.ide now matches stock; backups mansion.ide.bak-20261209 and
islandsf.ide.bak-20261209. Next: launch from the Dock app and re-shoot the Fort Baxter gate and airport car
park; if a flat brown terminal surface remains, turn NO BACKFACE CULL off (reVC.ini DisableBackfaceCulling=1)
before touching assets. Do not reapply the 12-08 extras removal; do not commit or install while a session is
running; a foundry pack rebuild restores both bad meshes and the wrong IDE line.
```
