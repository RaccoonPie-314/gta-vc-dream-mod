# Handoff — 2026-12-06 — Airport/Fort Baxter texture fix verification (still there)

## Workspace

- Project `vc-mod`; engine checkout `reVC/`, branch `vcmods`, HEAD `1fc71479`, plus the
  uncommitted 143-file working tree (79 modified + 64 untracked). No git action was taken:
  no commit, stage, branch, tag, push, reset, checkout, clean or stash.
- Installed binary: `vcmods build 1065` in `~/Games/VC/reVC.app`. It contains
  `CDirectory::Grow`; the 345 `Directory.cpp:44` asserts in the old `reVC.log` are from a
  pre-1065 build and are historical, not the current runtime state.
- Live `foundry-world` overlay: `overlay.img` 2,734,704,640 bytes, sha256
  `197cce6cf5660675b25b0ea8e77e801e1a4305161d41f1f0460e4506b1e5ad62`;
  `overlay.dir` 49,792 bytes, sha256
  `fb388f08b08b3706eb3f79da5b6dd60e6baeed587e1d555c078fe4aa28631dd3`;
  1,556 entries, 1,335,305 sectors. `scripts/mk-overlay.py --check` passes.
- Manifest `~/Games/VC/mods/mods.ini` is 8 packs. The last log run (19:59) was 6 packs;
  the manifest was written 20:43. There is no post-union log, so runtime verification of
  the union and the 8-pack manifest is still pending.
- No game session was running while the checks ran. The game was not launched.
- The user reports the airport/Fort Baxter floating textures persist after the union
  repair. No new screenshot or log was supplied; the last log is 19:59, before the 23:01
  repair, and the 8-pack manifest has never been launched.

## What this session verified

- The live overlay is the **repaired union build**, not the pre-fix image. The applied
  report (`.freebuff/foundry-txd-union/txd-union-applied.json`) records 24 TXDs, 72
  texture chunks, 1,369,320 bytes, and 3 dead names. The live shas and `mk-overlay.py
  --check` match that state.
- The 53 → 3 placed-instance differential from the 2026-12-05 handoff is the authoritative
  data-level result for the 53 texture-name instances. The 3 remaining dead names are all
  in the mansion:
  - `ISLANDLOD1` (2 instances in stock `mansion.ipl`): `lodntoon_newbitc`,
    `test_lod2`.
  - `MAN_XCHANDELIERS` (1 instance in stock `mansion.ipl`):
    `man_gold_statue_2564`.
- Those model names do not appear in the mod's map files or in the airport/Fort Baxter
  area. The 53 → 3 differential does **not** cover the 7 `foundry-world` →
  `foundry-models` overlay overlaps, which are model/texture overrides, not the
  dictionary collisions the union repaired.
- The 7 overlaps: `APJUMBON`, `AP_JUMBOS`, `AIRPLAN`, `AIRTRAIN`, `BOATHOUSE`,
  `PREDATOR`, `YT_TMP_BOAT.DFF`. The later `foundry-models` pack wins. Live
  comparison (world vs models): `APJUMBON`/`AP_JUMBOS` 487,424 vs 313,344 bytes;
  `AIRPLAN` 133,120 vs 225,280; `AIRTRAIN` identical 133,120; `BOATHOUSE`
  11,175,936 vs 948,224; `PREDATOR` 49,152 vs 245,760. The models versions are
  upgraded/optimized/compressed; the world versions are the originals. The
  airport-relevant subset is `APJUMBON`, `AP_JUMBOS`, `AIRPLAN`, `AIRTRAIN`,
  `PREDATOR`. The union did not touch these model overlaps.
- The 19:59 log ends with a 100+ burst of `Invalid raster format` from
  `rasterToImage` (`gl3raster.cpp:748`), which rejects compressed rasters and
  C555/C565/C4444/LUM8/paletted rasters. The burst is at the end of the log (likely
  shutdown/cleanup), but it is a runtime clue if it recurs during play; it is not the
  texture upload path. The old `Directory.cpp` asserts are historical (build 1065
  includes `Grow`).
- The two names that look like typos are `lodntoon_newbit_c` (in `DT_LOD.TXD`) and
  `man_gold_statue_256` (in `MAN_SCARFACE.TXD`). `test_lod2` has no near match. The
  handoff deliberately did not invent alias chunks; this is an explicit decision, not a
  default.

## What this means

- The reported airport/Fort Baxter floating untextured surfaces were, for the 53
  texture-name instances, a **dictionary collision** defect, not VRTP quality and not
  the renderer. VRTP won the colliding `.txd` names (correct priority), but the pack
  carried VRTP's whole dictionary and dropped Map Fixes' same-named dictionary. Map
  Fixes' DFFs still referenced texture names that only its dictionary carried; the
  engine resolves a material texture only from the model's current dictionary plus
  `GENERIC`, so those materials rendered untextured. Large LOD/map surfaces looked like
  floating flat-colored boxes because their textures were missing.
- The union repair is live at the data level, but the user's persistence means it is not
  proven to cover the visible set. The 53 → 3 differential covers the 53 texture-name
  instances; it does not cover the 7 model overlaps, which the later `foundry-models`
  pack wins. The screenshots at 21:49 predate the 23:01 repair; if the user has not
  relaunched since, they may be seeing the old overlay. A fresh screenshot/log/status is
  required before another data change.
- The installed build 1065 includes the `Directory.cpp` Grow fix, so the old 345
  `Directory.cpp` asserts should not recur. The last log run was 6 packs; the 8-pack
  manifest is still unverified.

## Next steps

1. Fresh play-check from the Dock: confirm build 1065 and `VCMOD status` shows 8 packs
   with `foundry-world+overlay` and `foundry-models+overlay` loaded; capture
   `~/Games/VC/reVC.log`; take the same airport/Fort Baxter screenshots. If the boxes
   are now textured, the old screenshots were pre-fix. If still flat, continue.
2. Mods-off isolation: back up `mods.ini`, empty it (or comment all packs), relaunch,
   take the same screenshots. If the floating textures persist with no mods, the cause
   is game data/engine/rendering, not the packs. If they vanish, re-enable one pack at a
   time: `foundry-world` alone, then `foundry-models` alone, then both.
3. If `foundry-models` alone triggers: test manifest order with `foundry-world` after
   `foundry-models` (so the original/uncompressed world versions win the 7 overlaps)
   and re-check the 48 `foundry-base` → `foundry-models` overlaps and the HUD. If that
   fixes it, keep the order only after the vehicle/ped play-checks; otherwise repair the
   models pack's textures. If `foundry-world` alone triggers: the overlay/union is the
   cause; re-run the union differential against the live overlay. If no mods still
   triggers: capture the log and look for `Invalid raster format` during play; the issue
   is engine/game data, not the packs.
4. Optional: decide on the two mansion typo aliases (`lodntoon_newbit_c`,
   `man_gold_statue_256`). Copy the existing authored chunks; do not invent a texture.
   Leave `test_lod2` unless a source is found.

## Files not to touch

- `~/Games/VC/` game data, saves/settings; `anim/cuts.img`, `anim/cuts.dir`,
  `anim/ped.ifp`.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/`,
  `.freebuff/foundry-real/staging/`, and the repaired-overlay backup at
  `.freebuff/backups/2026-12-05-foundry-world-overlay/`.
- The live `mods/foundry-world/overlay.img`/`overlay.dir` unless a new union pass is
  planned; it is the repaired artifact and the backup pair is the rollback.
- The `foundry-models` pack and `mods.ini` unless a test/repair is explicitly planned;
  back up `mods.ini` before the mods-off test and restore the 8-pack order afterwards.

## Paste-ready next-session prompt

Continue in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus the uncommitted
143-file working tree. Installed build 1065 includes the `CDirectory::Grow` fix. The
live `foundry-world` overlay is the 2026-12-05 union build (`overlay.img` sha
`197cce6c…`, `overlay.dir` sha `fb388f08…`, 1,556 entries, `mk-overlay.py --check`
passes, 72 chunks across 24 dictionaries). The 53 → 3 differential covers the 53
texture-name instances, but the union did not touch the 7 `foundry-world` →
`foundry-models` overlaps (`APJUMBON`, `AP_JUMBOS`, `AIRPLAN`, `AIRTRAIN`,
`BOATHOUSE`, `PREDATOR`, `YT_TMP_BOAT.DFF`); the later `foundry-models` pack wins. The
19:59 log is pre-union and ends in a 100+ `Invalid raster format` burst from
`rasterToImage` (`gl3raster.cpp:748`, likely shutdown/compressed rasters). The user
reports the airport/Fort Baxter floating textures persist; no fresh screenshot/log was
supplied. Next: fresh play-check from the Dock with the status line (8 packs, build
1065) and a new log; mods-off isolation; then `foundry-world` alone, `foundry-models`
alone, and both. If `foundry-models` alone triggers, test moving `foundry-world` after
`foundry-models` (or repairing its textures); if no mods still triggers, the issue is
engine/game data. Do not commit/mutate git, do not launch without the user's play
session, and do not edit staging, stock data, the live overlay, or the `foundry-models`
pack without a plan and backup.

## New screenshot follow-up — 2026-12-06 16:14

- New screenshot `dashboard_20261206_161418_dd86efd1_image_602790.png` (Fort Baxter,
  08:36) shows five large **textured brown/mottled** planes at the top of the frame,
  hanging from the top edge, 15-28% of frame height, overlapping the sky, palm tops,
  and the watchtower roof. They are not flat solid colors. The union's missing-texture
  repair changed their look (they are textured now) but did not remove them.
- The planes are either (a) the same 53 surfaces now textured but still displaced, or
  (b) the 7 `foundry-world`→`foundry-models` overlaps that the union never touched.
  The 7 overlaps are the stronger lead: the later `foundry-models` pack wins, its
  versions are upgraded/optimized/compressed (`BOATHOUSE` 11,175,936 vs 948,224 bytes;
  `PREDATOR` 49,152 vs 245,760), and the old log's `Invalid raster format` burst from
  `rasterToImage` rejects compressed rasters. The new screenshot is after the union and
  the 8-pack manifest, so the union is live but not sufficient.
- The new screenshot alone does not prove which pack; it does prove the remaining issue
  is not the 53 missing-texture set in its flat form. If the planes persist with zero
  mods, the cause is placement/geometry or engine, not the packs. If they vanish with
  zero mods, re-enable `foundry-world` alone, then `foundry-models` alone, then both.
  If `foundry-models` alone triggers, test moving `foundry-world` after
  `foundry-models` (world originals win the 7) or repair the models pack's textures.
  If the planes are the 53 now textured but displaced, the union fixed the texture but
  not the placement; inspect the map/model coordinates of the visible set rather than
  adding textures.

Paste-ready next-session prompt (updated for the new screenshot):

Continue in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus the uncommitted
143-file working tree. Installed build 1065 includes the `CDirectory::Grow` fix. The
live `foundry-world` overlay is the 2026-12-05 union build (`197cce6c…` /
`fb388f08…`, 1,556 entries, check passes). A new 2026-12-06 16:14 Fort Baxter
screenshot shows five large textured brown/mottled planes at the top, hanging from the
top edge; the union changed them from flat to textured but did not remove them. The 53
→ 3 differential covers the 53 texture-name instances; the 7
`foundry-world`→`foundry-models` overlaps (`APJUMBON`, `AP_JUMBOS`, `AIRPLAN`,
`AIRTRAIN`, `BOATHOUSE`, `PREDATOR`, `YT_TMP_BOAT.DFF`) were not touched, and the later
`foundry-models` pack wins. The 19:59 log is pre-union and ends in a 100+ `Invalid
raster format` burst from `rasterToImage` (`gl3raster.cpp:748`, likely shutdown/
compressed rasters). Next: fresh play-check from the Dock with the status line (8 packs,
build 1065) and a new log; mods-off isolation; then `foundry-world` alone,
`foundry-models` alone, and both. If `foundry-models` alone triggers, test moving
`foundry-world` after `foundry-models` (or repairing its textures); if no mods still
triggers, the issue is placement/engine, not the packs. Do not commit/mutate git, do not
launch without the user's play session, and do not edit staging, stock data, the live
overlay, or the `foundry-models` pack without a plan and backup.