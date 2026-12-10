# Handoff — 2026-12-05 — Mod load-order audit

## Workspace

- Project `vc-mod`; engine checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the
  uncommitted integration tree. No git action was taken: no commit, stage, branch, tag,
  push, reset, checkout, clean or stash.
- Install root `~/Games/VC`; manifest `~/Games/VC/mods/mods.ini`, 8 lines,
  sha256 `4e13641c4b910edd895cc77b11b41e2b342e327b3fa8cdf1e0defa76760b40a4`.
  The engine cap is `MAX_MODS = 8` (`reVC/src/core/FileMgr.h`).
- Installed build: `vcmods build 1055` in `~/Games/VC/reVC.app`, unchanged (no engine
  code was touched). Last build 2026-12-04 19:59:19; last manifest write 20:43:32.
- No game session was running while the checks ran. The game was not launched.
- Applied 2026-12-05: `mods/hd-icons/MODELS/HUD.TXD` is now the per-texture merge
  (6,732,240 bytes, sha256 `eda8b6c56178777894b73cbdc008b9bdbfed8f72709b99616fed22ccd671973f`).
  The original is backed up at `vc-mod/.freebuff/hud-merge/HUD.TXD.pre-loadorder`
  (2,464,464 bytes, sha256 `02ffa3f035302d6bdb856647b1f70fa98f92d7e860923c8c5e4875a38f5e6a87`).
  The pack overlay and `mods/mods.ini` are unchanged.
- Reproduction/check tooling: `vc-mod/scripts/build_hud_merge.py` (build + `--check`).
- Stage updated: `.freebuff/hd-icons-stage/MODELS/HUD.icons.txd` is the original icon
  HUD; `MODELS/HUD.TXD` is the merged output; `HUD_MERGE.json` records the rule and shas.

## Verdict

The manifest is at its hard cap and the current 8-pack order has never been launched:
the last write to `reVC.log` was 2026-12-04 19:59:34, the manifest was last written
20:43:32, and the last recorded run resolved **6 packs** with no mention of
`hd-icons` or `ai-weapon-upscale` (grep count 0 each in the 76 MB log). The two new
packs were appended after that run.

There is also one concrete load-order bug that the new order introduces:
`hd-icons` (line 7) wins the loose path `MODELS/HUD.TXD` over `foundry-ui` (line 6),
but it only updates 31 of the HUD's 48 textures. Its other 17 textures are stock
(7 of them are `foundry-ui`-only crosshair changes; the other 10 are identical in all
three), so `foundry-ui`'s 7 high-res aim-crosshair textures are silently replaced by
stock. That is the most likely cause of a HUD/crosshair regression, and it cannot be fixed by
reordering alone: the correct result is a per-texture merge of the two dictionaries.

The HUD half of that is now applied to the pack (see "Applied fix"); the 8-pack manifest
still has not been launched, so the play-check gate remains.

## Manifest and pack roles

| # | Pack | Overlay entries | Loose files | Owns |
| --- | ---: | ---: | ---: | --- |
| 1 | foundry-base | 52 | 0 | consolidated vehicles, FIRETRUK, JP bodies (fallbacks) |
| 2 | wheels | 0 | 2 | wheel models |
| 3 | billie-jean | 0 | 1 | audio |
| 4 | foundry-world | 1,556 | 56 | world/Neons objects, maps, particles |
| 5 | foundry-models | 476 | 0 | fixed/upgrade vehicles and peds |
| 6 | foundry-ui | 64 | 3 | HUD, fonts, frontend (`HUD.TXD`, `FONTS.TXD`, `FRONTEN1.TXD`) |
| 7 | hd-icons | 33 | 1 | per-weapon HD icons + the loose `HUD.TXD` |
| 8 | ai-weapon-upscale | 37 | 0 | merged upscaled weapon dictionaries |

Rule in the engine: `FindModFile` walks the manifest backwards, so the last pack that
has a loose path wins; overlays are mounted in manifest order and `LoadCdDirectory`
walks the images from the last index down, so the last pack wins a name clash too.
Later lines win; the order is data.

## Evidence

- **Last runtime state.** `reVC.log` mtime 2026-12-04 19:59:34; last
  `[VCMOD status] packs` line:
  `packs 6: foundry-base+overlay wheels billie-jean foundry-world+overlay foundry-models+overlay foundry-ui+overlay`.
  The log has 0 mentions of `hd-icons` and 0 of `ai-weapon-upscale`, and 0 `packs 7`/`packs 8`.
  The manifest backups date the additions: `mods.ini.pre-hd-icons` 14:36 (6 lines),
  `mods.ini.pre-ai-upscale` 20:08 (7 lines), final manifest 20:43 (8 lines). Both new
  packs landed after the last recorded run.
- **Overlay inventory.** 2,130 unique streamed names; 88 names are in more than one pack:
  48 `foundry-base` → `foundry-models`, 33 `hd-icons` → `ai-weapon-upscale`,
  7 `foundry-world` → `foundry-models`. Those are the only overlay overlaps.
- **Loose inventory.** 63 unique loose paths; exactly one path is in more than one pack:
  `models/hud.txd` — `hd-icons` (7) beats `foundry-ui` (6).
- **HUD per-texture.** Stock `models/hud.txd`, `foundry-ui/MODELS/HUD.TXD` and
  `hd-icons/MODELS/HUD.TXD` all carry the same 48 names. 31 names differ in both packs;
  7 differ only in `foundry-ui`; 10 are identical. The 7 are the aim/crosshair set:

  | Texture | Stock | foundry-ui | hd-icons |
  | --- | ---: | ---: | ---: |
  | `viewfinder_128` | 16,512 | 1,048,704 | 16,512 |
  | `sitelaser` | 16,512 | 1,048,704 | 16,512 |
  | `sitesniper` | 16,512 | 1,048,704 | 16,512 |
  | `siterocket` | 8,320 | 1,048,704 | 8,320 |
  | `laserdot` | 384 | 65,664 | 384 |
  | `arrow` | 1,152 | 65,664 | 1,152 |
  | `siteM16` | 16,512 | 17,536 | 16,512 |

  `Hud.cpp` binds `viewfinder_128`, `laserdot`, `sitelaser`, `sitesniper`, `siterocket`
  and the `siteM16` row to live sight/crosshair textures, so the current order leaves
  those at stock while the 31 HD icons (including `fist` and `radardisc`) come from
  `hd-icons`. The current result is HD icons plus stock crosshairs, not the intended
  HD icons plus the updated crosshairs.
- **Merged HUD.** Per-texture merge: `hd-icons` where it differs from stock (31),
  otherwise `foundry-ui` (17 = the 7 crosshairs + 10 identical). Result:
  `HUD.merged.txd`, 48 textures, 0 mismatches against the intended source, 6,732,240
  bytes, sha256 `eda8b6c56178777894b73cbdc008b9bdbfed8f72709b99616fed22ccd671973f`.
  The per-texture winner map is in `merge-report.json`.
- **Consolidation.** `foundry-base` contains the 46 `vehicles` entries, 2 FIRETRUK entries,
  2 stockpolice entries and the 4 JP entries (`PGAJP/PGBJP` DFF/TXD), so the unlisted
  `jpvercetti`/`vehicles`/`stockpolice`/`firetruck` folders are redundant. The 6-pack log
  still shows `registered pgajp at ped slot 107` and `registered pgbjp at ped slot 108`,
  so JP works without its manifest line.
- **Unreferenced packs.** `foundry-models.drifted` is 265 MB and its `.dir` is stale:
  the validator reports `VICE1.TXD starts at sector 124885, expected 124833` (52 sectors /
  106,496 bytes of drift). `firetruck` has lowercase entry names (`firetruk.dff`,
  `firetruck.txd`) and fails the uppercase overlay validator. Both are inert, but both are
  landmines if enabled.

## What this means

1. **HUD precedence is fixed by the merge.** Do not simply move `foundry-ui` last:
   that would keep the 7 crosshairs but revert the 31 HD icons to `foundry-ui`'s
   16,512-byte versions. The merged HUD is applied to the pack; the script and stage
   keep it reproducible.
2. **The 8-pack manifest is unverified.** Do not treat the next launch as a confirmation
   of the whole manifest; check the status line and the HUD/weapon play-checks specifically.
3. **The cap is real.** A ninth line is ignored with only a `mods.ini: over 8 mods`
   debug line. Any future pack (the PS2 audio task already hits this) needs a
   consolidation decision first. The 2026-11-29 plan says keep `MAX_MODS=8` and
   `MAX_CDIMAGES=8`.
4. **The 7 `foundry-world` → `foundry-models` overlaps are content-different.** The
   later models pack wins. That is consistent with the plan's vehicle/upgrade ownership,
   but the sizes differ sharply (`BOATHOUSE.TXD` 11,175,936 vs 948,224 vs stock 487,424
   bytes), so if a map fix relies on the world pack's boathouse, play-check it or move
   `foundry-world` after `foundry-models` and re-check the 48 base overlaps.

## Applied fix (2026-12-05)

The HUD half of the audit is applied to the pack, with a backup and a reproducible
builder/checker:

1. Backup: `mods/hd-icons/MODELS/HUD.TXD` →
   `.freebuff/hud-merge/HUD.TXD.pre-loadorder` (2,464,464 bytes, sha256
   `02ffa3f035302d6bdb856647b1f70fa98f92d7e860923c8c5e4875a38f5e6a87`).
2. Replaced with `.freebuff/hud-merge/HUD.merged.txd` (6,732,240 bytes, sha256
   `eda8b6c56178777894b73cbdc008b9bdbfed8f72709b99616fed22ccd671973f`), now also at
   `mods/hd-icons/MODELS/HUD.TXD`.
3. `scripts/build_hud_merge.py` builds the merge and verifies it per texture:
   `--check` passes on the installed file (17 foundry-ui / 31 hd-icons) and fails on
   the old source at `viewfinder_128`, so a rebuild that reintroduces the 7 stock
   crosshairs is caught.
4. The stage is fixed too: `MODELS/HUD.icons.txd` keeps the original icon HUD,
   `MODELS/HUD.TXD` is the merged output, and `HUD_MERGE.json` records the rule and
   shas. A rebuild that copies `MODELS/HUD.TXD` now ships the merged dictionary.
5. The pack overlay and `mods/mods.ini` are unchanged; this stays at 8 packs.

Still required: a play-check. Launch from the Dock and confirm:
- `grep "VCMOD status" ~/Games/VC/reVC.log` still shows 8 packs with `hd-icons+overlay`
  and `ai-weapon-upscale+overlay` last.
- The 7 crosshairs are the high-res versions (`viewfinder_128`, `laserdot`, `arrow`,
  `sitelaser`, `siteM16`, `sitesniper`, `siterocket`), not stock.
- One HD icon (`fist` or `radardisc`) and one 3D weapon (`m60`/`minigun`) still load
  through the per-weapon dictionaries.

Rollback: copy `.freebuff/hud-merge/HUD.TXD.pre-loadorder` back over
`mods/hd-icons/MODELS/HUD.TXD`.

If the reported symptom is not the HUD (a crash, a missing model, a pack that does not
appear), the log has no 7/8-pack run to explain it; capture the status block, the pack
list and the exact failure and that should be traced instead.

## Files not to touch

- `~/Games/VC/` game data, saves/settings; `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- The two unreferenced broken packs unless you explicitly remove them; the
  `mods.ini.pre-*` backups.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/`, `local-sources/*`.
- The HUD backup (`.freebuff/hud-merge/HUD.TXD.pre-loadorder`) and the stage's
  `HUD.icons.txd` are the rollback/source pair; keep both. The merged HUD is a derived
  asset from the installed packs; keep it local, not in a public package.

## Paste-ready next-session prompt

Continue in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus the uncommitted tree.
The load-order audit is done and the HUD fix is applied: `mods/hd-icons/MODELS/HUD.TXD`
is the per-texture merge (48 textures, 17 foundry-ui / 31 hd-icons, sha `eda8b6c5…`),
with the original backed up at `.freebuff/hud-merge/HUD.TXD.pre-loadorder` and the
stage fixed (`HUD.icons.txd` / `HUD.TXD` / `HUD_MERGE.json`). `scripts/build_hud_merge.py
--check` passes on the installed file and fails on the old source, so a regression is
caught. The 8-pack manifest is still not runtime-verified (last log run was 6 packs;
manifest last written 20:43). Next: play-check from the Dock — status line, the 7
crosshairs, one HD icon and one 3D weapon — and decide whether to quarantine the
unreferenced `foundry-models.drifted` (stale offsets) and `firetruck` (lowercase names)
packs. Do not commit/mutate git, do not launch without the user's play session, and do
not alter stock game data.