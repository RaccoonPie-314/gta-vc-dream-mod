# Slice 2 — Chapter 6 UI pipeline (2026-12-02)

Workspace: `vc-mod`
Engine checkout: `reVC/`, branch `vcmods`, HEAD `1fc71479` plus uncommitted work
Mode: main agent
Status: UI import/merge pipeline and `foundry-ui` overlay complete offline; overlay not applied; Menu Map runtime port gated on the gap list; fonts/fronten1 sources blocked

## What landed

- `scripts/merge_txd.py` — raw RenderWare TXD merger. Validates the
  `rwID_TEXDICTIONARY`/struct/texture-native layout, matches names
  case-insensitively, replaces in place, appends new textures before the
  trailing chunk, recomputes the count and container size, rejects malformed
  sizes, duplicate names in stock or replacements, and non-ASCII names. Image
  data is copied byte-for-byte.
- `scripts/import_foundry_ui.py` — stages the group and builds its overlay:
  - merges the HUD icon pack's `hud.txd` into the stock `models/hud.txd`;
  - requires the contiguous `radar00–63.txd` set and stages it as streamed
    entries;
  - records the HUD artefact as a loose `MODELS/HUD.TXD`, because
    `CHud::LoadTXD` opens it by name through `CFileMgr`, not through an overlay;
  - records `chainsaw`/`bomb` as retained by the untouched stock per-weapon
    dictionaries (`CHNSAW.TXD`, `BOMB.TXD`);
  - fails on a missing radar tile, a lost `radardisc`, `chainsaw` or `bomb`, or
    a short radar set.
- `scripts/foundry_overlay.py` — staged groups accept an explicit
  `loose_paths` list (per call, not in `groups.json`) so a `.txd` that the
  engine opens by filename stays a loose file; declared loose paths must be
  staged.
- `reVC/utils/test_vc_ui_overlay.py` — 20 tests: merge semantics, malformed
  containers, retention, radar coverage, import plan, and overlay-backed HUD
  acceptance (stock HUD names survive, radar is the 64-tile set, per-language
  font fallback stays stock, `PrintMap` stays screen-relative).

## Acquired sources

`docs/assets/foundry/sources.json` now records locked bytes for:

| source | file | size | sha256 |
|---|---|---|---|
| HQ Vice City Radar v1.00 | `hq-vice-city-radar-v1.00.zip` | 366,896 | `9f254bc8…` |
| HUD Map Icons | `hud-map-icons-current.rar` | 1,101,608 | `b351b851…` |
| VC Weapon Icons | `vc-weapon-icons-current.rar` | 6,299,423 | `5626b6ef…` |
| Menu Map v0.120 | `menu-map-v0.120.zip` | 1,875,749 | `029b680a…` |

The Menu Map zip stays `source_locked`: it also carries `premake5.exe` and
`premake5.bat`, so it is read as text only and never passed to the safe
extractor.

**Blocked:** HD Fonts and fronten1 in High Quality Fix. libertycity.net serves
a JavaScript-gated showfile page; the `files.libertycity.net` path is not
derivable and the agent route only drives the Windows LC Mod Installer. Their
registry entries are `blocked` with that evidence. The slice's font and
fronten1 acceptance rows therefore remain open.

## The weapon icon pack is image-only

The current VC Weapon Icons release contains PNGs (`Final/`, `No Gradient/`),
not a `hud.txd`. The overlay is a raw TXD merge, so those PNGs cannot enter it
without a TXD encoder, which the plan does not include. Stock per-weapon
dictionaries therefore keep the weapon icons, and the acceptance harness
asserts it.

## Offline artefacts

```text
.freebuff/foundry-real/staging/foundry-ui/MODELS/HUD.TXD      6.1 MB merged
.freebuff/foundry-real/staging/foundry-ui/RADAR/RADAR00-63.TXD
.freebuff/foundry-real/output-ui/foundry-ui/overlay.img/.dir  64 entries, 4160 sectors
.freebuff/foundry-real/output-ui/foundry-ui-plan.json         plan, slot budget 6/8
.freebuff/foundry-real/ui-report.json                         winners + sources
```

Merged HUD: 48 textures (47 stock names, all replaced, plus `radar_strip`); no
stock entry lost. Overlay check: `64 entries, 4160 sectors, ok`.

## Menu Map

`docs/assets/foundry/menumap-gaps.md` records the v0.120 comparison. Already in
reVC: 1.1 zoom multiplier with clamps, pan clamping, crosshair, click waypoint,
blips, legend and its toggle, full map-page input. Missing: the 8×8 native tile
presentation with per-section streaming, and the zone name under the crosshair.
The plan's Task 4 checkpoint requires that list to be approved before the port,
because item 1 replaces a stock draw path when on. Nothing was written to
`Frontend.cpp`; feature-off is byte-for-byte stock.

## Verification

```text
python3 -m unittest reVC/utils/test_vc_ui_overlay.py            -> 20 tests OK
python3 -m unittest discover -s reVC/utils -p 'test_vc_foundry_*.py' -> 247 tests OK
python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py'    -> 949 tests OK
python3 scripts/mk-overlay.py --check .../foundry-ui/overlay    -> 64 entries, ok
git -C reVC diff --check                                        -> silent
```

No engine source changed, so no build or install was run and no game process
was touched. The installed build is still `vcmods build 879`; live
`mods/mods.ini` is unchanged (`fb9adbdb…`).

## Next steps

1. Approve or amend `docs/assets/foundry/menumap-gaps.md`; then implement
   `vcmodmenumap.{h,cpp}` plus the `MenuMap` registry row and frontend hooks.
2. Supply the HD Fonts and fronten1 archives (browser download is fine), then
   re-run `scripts/import_foundry_ui.py` with `--fonts` / `--fronten1`; the
   plan picks them up as loose `MODELS/FONTS.TXD` and `MODELS/FRONTEN1.TXD`.
3. When both are present, review `foundry-ui-plan.json` and apply it with
   `scripts/install_foundry.py` (slot budget 6/8), then play-check the map,
   radar, icons and fonts.

## Do not touch

- `~/Games/VC/` game data and `~/Library/Application Support/reVC/` saves.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- `.freebuff/foundry-archives/` locked archives.
- `.freebuff/foundry-real/output-final/` (already-installed evidence).

## Paste-ready next-session prompt

Continue the TheModFoundry integration in `vc-mod`, `reVC/` branch `vcmods`,
HEAD `1fc71479` plus uncommitted work. Read
`docs/handoff/2026-12-02-slice2-ui-overlay.md` and
`docs/assets/foundry/menumap-gaps.md`. Slice 2's UI pipeline is done and the
`foundry-ui` overlay is built offline but not applied; 949 tests pass. The
Menu Map runtime port waits on approval of the two-item gap list, and HD Fonts
plus fronten1 are blocked on libertycity.net. Start with the gap-list decision,
then implement `vcmodmenumap` and its registry/frontend hooks if approved. Do
not apply the overlay, commit git, install, or launch the game without an
explicit go-ahead; never modify stock game data or the locked archives.
