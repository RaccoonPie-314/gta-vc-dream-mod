# 2026-12-10 — final audit: load order, conflicts, missing readers

## State

- `reVC` HEAD moves to this session's reader fixes (see below); installed
  build rebuilt and installed from it (no session running during install).
- Full suite from the `vc-mod` root: **1113 tests OK**.
- `docs/verification.md` header refreshed (was stale at build 646) and the
  `DRIVE FREE CAM` play-check line added. It still lists **49 unchecked
  play items** — that list remains the unverified-work queue, not a defect
  list; nothing on it is known-broken by evidence below.

## Load order — verified, no change needed

- `mods/mods.ini` has exactly 8 packs (engine cap `MAX_MODS = 8` in
  `FileMgr.h`; extras are ignored with a debug line). Later lines win for
  both loose files and overlay members. Current order: `foundry-base,
  wheels, billie-jean, foundry-models, foundry-world, foundry-ui,
  hd-icons, ai-weapon-upscale`.
- All six active overlays pass `scripts/mk-overlay.py --check`
  (52 / 476 / 1519 / 64 / 33 / 37 entries).
- Cross-pack overlay collisions are the documented intentional
  supersessions, not accidents: `foundry-models` (fixed/upgrade vehicles)
  over `foundry-base` fallbacks (48 differing members, 0 identical — the
  models copies are the intended winners); `foundry-world` over 7
  `foundry-models` TXDs; `ai-weapon-upscale` over all 33 `hd-icons`
  weapon TXDs (its packs were built as the merged replacement).
- The single loose-file collision is `MODELS/HUD.TXD`: the merged
  dictionary lives in `hd-icons` (line 7, winner) by the Dec-05 fix;
  `foundry-ui`'s copy is the shadowed stock-side base. Correct as-is.
- Disabled packs (`firetruck`, `jpvercetti`, `stockpolice`, `vehicles`,
  `foundry-models.drifted`) cost no manifest slots and load nothing.
  The one that looks needed — JP Vercetti bodies — is not missing:
  `PGAJP/PGBJP.DFF/TXD` are byte-identical inside active `foundry-base`,
  so `JP VERCETTI` works from there; the standalone pack is a duplicate.
- `wheels` contributes loose `models/MISC.TXD` (no overlay anywhere
  shadows it); `billie-jean` contributes `AUDIO/FLASH.ADF`. No other
  loose collisions.

## Feature conflicts — checked, one class fixed

- BECOME NPC suspend table (`vcmodnpcsuspend.cpp`) still covers the
  proven body-fighters: STREET IDLE + NPC DOOM AIM (saved/restored),
  crew + chauffeur (dismissed, re-summoned), chase (aborted). No new
  evidence of another feature fighting the mode. One unverified
  candidate noted, not changed: `CINEMATIC CAM` has no NPC-mode gate —
  it only forces the ped zoom indicator, so it reads as a camera-style
  interaction like 1ST PERSON WALK, not body ownership. Play-check it
  before suspending anything for it.
- Cameras: `DRIVE FREE CAM` (ours, default on) vs stock `Display -> Free
  Cam` — stock wins explicitly in `DriveCamEnabled()`; first-person
  car mode never engages the orbit (different cam mode); cinematic vs
  first-person precedence already documented on the rows.
- Rendering rows: foundry key indexes are a clean unique 0–32 matching
  the 33-entry settings table. Keys page: 31 slots, enum/initializer/
  labels/ini-names aligned, panel key the only shipped bind.
- Panel sweep: DRIVING sweep now 6 (incl. DRIVE FREE CAM); exclusions
  (challenge rows, commands, diagnostics) intact.

## Fixed: three pins that did nothing

`EMPIRE`, `GANG HUNT` and `1ST PERSON` (CarFirstPerson) wrote their ini
key when pinned but **nothing read it at startup** — the architecture
rule-4 landmine, live in three rows:

- `EMPIRE` / `GANG HUNT`: one `ReadIniIfExists` each in `src/core/re3.cpp`
  beside their sibling readers (defaults already `true`).
- `CarFirstPerson`: the value is the camera ring, which `CCamera::Init`
  resets on every load, so a plain reader would be overwritten. New
  `nVCModCarFirstPersonPin` (−1 unpinned) in `vcmodfirstperson`, read
  and clamped in `re3.cpp`, applied by the one sanctioned hook
  `VCModCarFirstPersonApplyPin()` in `CCamera::Init` (engine-file
  hook-only, per architecture). `test_vc_firstperson`'s blanket
  no-reference assertion was narrowed to its intent (no Mode writes,
  no flag poking from the engine file) plus pin-wiring assertions.
- Guard test `test_every_row_ini_key_has_a_startup_reader`
  (`test_vc_panelhouse.py`) now fails if any future row ships without
  a reader anywhere in `src/`.

## Known residuals (unchanged, documented)

- `NO BACKFACE CULL=1` (live ini) reveals the stock island-LOD sheet
  inside-out over the airport at ~10 m — stock data at a stock
  placement; test with the row off before touching assets
  (`2026-12-10-island-lod-double`).
- `ISLANDLOD2` overlay bounds (2659 vs stock 2320 tris, 168 m wider)
  still unchecked against its anchor; Vice Beach side, not the airport.
- Log noise is stock-shaped: last session's log is 80 MB, mostly
  `Invalid raster format` (mip-rebuild fallback, 70,599 lines) plus
  `CObjectData: Cannot find object` for `lh_showdoor02`, `nbspraydoor`,
  `nbdcoshpwin*` — object.dat entries with no model in any IDE, stock
  or foundry; physics assignment is skipped, visuals unaffected.
- Gang-hunt persistence reports (builds 826–845) remain play-unconfirmed.

## Push

Code + docs committed on `vcmods`, patch regenerated, published to the
own repo only (upstream remote untouched). Installed mods unchanged
since the morning backup, so no new mods backup was taken; re-run
`scripts/backup-mods.sh` after the next pack change.
