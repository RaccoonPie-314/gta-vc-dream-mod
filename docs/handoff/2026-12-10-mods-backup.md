# 2026-12-10 — installed mods backed up for rebuilds

## What

`backups/mods-2026-12-10/` in this workspace (6.1 GB, local-only):

- `mods/` — the installed tree exactly as the game resolves it: 111 files,
  5.7 GB. Active order in `mods.ini`: `foundry-base`, `wheels`, `billie-jean`,
  `foundry-models`, `foundry-world`, `foundry-ui`, `hd-icons`,
  `ai-weapon-upscale`. Also included as found on disk: the disabled packs
  (`firetruck`, `jpvercetti`, `stockpolice`, `vehicles`), `foundry-models.drifted`,
  the `.pre-drop` overlay rollback pair, `mods.ini.pre-*` backups and the
  `*.bak-20261210` level files from the island-LOD fix.
- `sources/foundry-archives/` — the original downloads the packs were built
  from (VCMapFixes 2.3, Fixed Xbox Vehicles 1.3, HD Tommy, upscaled ped
  textures, HUD/radar/font packs, menu map) plus inventories. Session
  cookies, response headers and partial `.download` files left out on purpose.
- `sources/local-sources/` — pinned snapshots of Project2DFX, ViceCityNeons
  and ParticleEx, `.git` included (exact commits stay checkoutable offline).
- `MANIFEST.sha256` — hash of every file in `mods/`.
- `README.md` — restore and verify commands.

`scripts/backup-mods.sh` makes a dated backup anywhere (default
`backups/mods-<date>/`), refuses to overwrite an existing one or run during a
game session, and hashes the tree. Re-run it after installing or rebuilding
any pack.

## Verified

- Checksum dry-run rsync from the install to the backup: no differences.
- `shasum -a 256 -c MANIFEST.sha256` inside the backup: all 111 files OK.
- Restore rehearsal into a scratch game folder: rsync back, manifest verifies
  there too, `mods.ini` order intact. The real install was only read.

## Cloud copy

The same backup is also a private GitHub Release: repo
`RaccoonPie-314/vc-mods-backup` (private), release `mods-2026-12-10`.
The tree is tarred/zstd-compressed (4,280,610,913 B; whole-archive
sha256 `7d02a69a…` in `ARCHIVE.sha256`), split into three assets under
GitHub's 2 GB per-file
limit (`part-aa/ab/ac`, digests verified against `PARTS.sha256` after
upload). Restore from cloud: `gh release download mods-2026-12-10 -R
RaccoonPie-314/vc-mods-backup -p 'mods-2026-12-10.tar.zst.part-*'`,
concatenate in order, `zstd -d`, untar, then the rsync below. The
public patch repo never carries this data.

## Restore

Quit the game, then one rsync (full text in the backup's README):

```
rsync -a backups/mods-2026-12-10/mods/ ~/Games/VC/mods/
```

## Not backed up

- Downloads that were never installed into `mods/` — e.g. the vice-extended
  folder sitting in Downloads. They stay where they are; nothing installed
  was missed.
- Anything in `~/Library/Application Support/reVC/` (settings, saves) — out
  of scope for a mods rebuild, and read-only ground.

## Rules

- The backup holds Rockstar-derived data: local-only, never publish it and
  never commit it anywhere (the publish flow only copies `docs/`, `scripts/`,
  the patch and the root md files, so `backups/` stays out).
- `mods.ini` order in the backup is the working order; keep it.
