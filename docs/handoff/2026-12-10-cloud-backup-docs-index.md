# 2026-12-10 — mods backup in cloud, docs compressed into an index

## Cloud backup

- Local `backups/mods-2026-12-10/` (see `2026-12-10-mods-backup.md`) is
  also a **private** GitHub Release: `RaccoonPie-314/vc-mods-backup`,
  tag `mods-2026-12-10`.
- Archive: tar.zst level 6, 4,280,610,913 B, sha256 `7d02a69a…`,
  split `part-aa`/`ab`/`ac` (1,572,864,000 / 1,572,864,000 /
  1,134,880,913 B) under GitHub's 2 GB asset limit, plus
  `ARCHIVE.sha256`, `PARTS.sha256`, `MANIFEST.sha256`, and the backup
  README as assets. Remote asset digests match local part hashes.
- Restore from cloud: download the three parts (gh command in the
  release notes), concatenate in order, `zstd -d`, untar, rsync
  `mods/` into the game folder with the game quit.
- This data never goes in the public patch repo. Future dated backups:
  `scripts/backup-mods.sh`, then tar/zstd/split/`gh release create`
  (steps in `docs/INDEX.md`).

## Docs compression

- New `docs/INDEX.md` (318 lines) is the read-first entry point:
  rebuild steps, invariants in one line each, the bug/conflict
  catalogue (symptom → cause → durable rule → handoff), superseded /
  abandoned work not to re-implement, and a one-line digest of every
  handoff cluster, plus the plans/specs status. It compresses 220
  files / ~39k lines; originals stay in place as evidence and every
  cross-reference from other docs still resolves.
- `AGENTS.md` now points at the index at the top. Repeated boilerplate
  (repo state, do-not-touch lists, play-check lists) lives once in the
  index/AGENTS/`docs/verification.md` instead of in every handoff;
  new handoffs should link the index section they change rather than
  restating it.
- Audit extras folded into the index: the Dec-10 pack-carries-librw and
  `--binary` rules, the 8-pack `mods.ini` cap and current order, the
  test-cwd quirk, and the suspended-switch/pose rules as single
  canonical entries.

## Do not touch

- `~/Games/VC/data/`, `models/gta3.{dir,img}`, `anim/`,
  `~/Library/Application Support/reVC/`.
- The upstream reVC remote; publishing is `gta-vc-dream-mod/` only.
- `backups/` and the private cloud release: local/private rebuild kits,
  never publish or commit their contents.
- `vc-mods.patch` by hand — regenerate with `scripts/sync.sh`.
