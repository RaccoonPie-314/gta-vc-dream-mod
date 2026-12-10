# Weapon upscaling pack — 2026-12-04

## Delivered

- Installed a 37-entry overlay pack at `mods/ai-weapon-upscale/` (`overlay.img` 13,572,096 bytes, 6,627 sectors, 37 entries) and added `ai-weapon-upscale` after `hd-icons` in `mods/mods.ini`; backup is `mods.ini.pre-ai-upscale`.
- 33 common weapons: the downloaded upscaled model textures are merged with the existing HD HUD icon texture, so the HUD stays HD and the 3D model gets the upscale. The old per-weapon stock icon is replaced, not duplicated.
- 4 extra weapons (armour, cellphone, minigun2, missile): no HUD icon, copied unchanged.

## Evidence

- `scripts/mk-overlay.py --check` on the installed pack: 37 entries, 6,627 sectors, ok.
- Independent re-parse/hash check: 37/37 TXDs, no problems; every model texture survives; every HD icon lands under the weapon name; no old icon remains as a second texture.
- Samples: `bat.txd` = HD `Bat` (349,684) + upscaled `bat_all` (43,864); `m60.txd` = HD `M60` + `bulletbelt`, `gun_trigs_16col`, `gun_m60_test2`; `minigun.txd` = HD `Minigun` + `bulletbelt`, `minigun_2`; `armour.txd`/`minigun2.txd` are upscale-only (no HUD icon).
- Game log status block: `packs 8: ... hd-icons+overlay ai-weapon-upscale+overlay`; the pack is last, so it wins the per-weapon entries.
- The test log also carries the reVC raster warnings seen with the HD-icon test and ends in a normal shutdown sequence. The pack loads and the data is verified; the play-check in the actual game should confirm the fist/bat icon and one 3D weapon (m60/minigun).

## Rebuild

- Source: the downloaded upscaling pack in Downloads.
- Stage: `.freebuff/ai-upscale-stage/` (`build.py`, `merged/`, `overlay`, `manifest.json`). Rebuild with the script, then `scripts/mk-overlay.py`, re-copy `overlay.img`/`.dir`, and re-append the `mods.ini` line. The build script writes the merge manifest with per-file hashes and overlay entries and verifies the merge.
- The `hd-icons` pack and its stage are the icon source; keep them.

## Do not touch

- Game stock files/saves under `~/Games/VC` (especially `anim/cuts.img` and `anim/*.ifp`) and `~/Library/Application Support/reVC/`.
- `mods.ini.pre-ai-upscale` (backup).
- The downloaded source folder in Downloads (read-only reference).
- The `hd-icons` pack/stage.