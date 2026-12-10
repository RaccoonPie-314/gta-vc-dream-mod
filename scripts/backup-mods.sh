#!/bin/bash
# Back up the installed mods so a rebuild never has to re-download them.
#
# Copies the whole installed mods tree (the game resolves packs through
# mods/mods.ini, order included) plus the original download archives and
# source snapshots they were installed from, into backups/mods-<date>/.
# The copy is the deliverable: restoring is one rsync (see the README the
# script writes into each backup). Re-run after installing or rebuilding
# any pack. The backup is local-only: it holds Rockstar-derived data and
# must never be published or committed.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
GAME="${GAME_DIR:-$HOME/Games/VC}"
DEST="${1:-$HERE/backups/mods-$(date +%F)}"

[ -d "$GAME/mods" ] || { echo "no mods folder in $GAME - set GAME_DIR" >&2; exit 1; }
[ -e "$DEST" ] && { echo "$DEST already exists - refusing to overwrite a backup" >&2; exit 1; }
if pgrep -f "reVC.app/Contents/MacOS/reVC" >/dev/null; then
	echo "a game session is running; quit it before backing up" >&2
	exit 1
fi

mkdir -p "$DEST/mods" "$DEST/sources/foundry-archives" "$DEST/sources/local-sources"

echo "copying installed mods..."
rsync -a "$GAME/mods/" "$DEST/mods/"

if [ -d "$HERE/.freebuff/foundry-archives" ]; then
	echo "copying original download archives..."
	rsync -a --exclude='*.cookies' --exclude='*.headers' --exclude='*.html' \
		--exclude='*.download' "$HERE/.freebuff/foundry-archives/" \
		"$DEST/sources/foundry-archives/"
fi
if [ -d "$HERE/local-sources" ]; then
	echo "copying source snapshots..."
	rsync -a "$HERE/local-sources/" "$DEST/sources/local-sources/"
fi

echo "hashing mods tree (MANIFEST.sha256)..."
(cd "$DEST/mods" && find . -type f -print0 | LC_ALL=C sort -z | \
	xargs -0 shasum -a 256 > ../MANIFEST.sha256)

cat > "$DEST/README.md" <<EOF
# Installed mods backup — $(date +%F)

Everything needed to rebuild the current modded install without
re-downloading anything. Local only: this tree holds Rockstar-derived
data, so never publish or commit it.

## Contents

- \`mods/\` — the installed mods tree exactly as the game resolves it,
  including \`mods.ini\` (order is data: later lines win), disabled packs,
  rollback copies and per-file \`.bak-*\` notes from past fixes.
- \`sources/foundry-archives/\` — the original downloaded archives
  (VCMapFixes, Xbox vehicles, HD Tommy, upscaled ped textures, HUD
  packs) the foundry packs were built from. Session cookies, headers
  and partial downloads were left out.
- \`sources/local-sources/\` — pinned source snapshots (Project2DFX,
  ViceCityNeons, ParticleEx), .git included, for offline rebuilds.
- \`MANIFEST.sha256\` — SHA-256 of every file in \`mods/\`, paths
  relative to \`mods/\`.

## Restore (macOS game folder)

Quit the game first (\`pgrep -f "reVC.app/Contents/MacOS/reVC"\` empty), then:

\`\`\`
rsync -a backups/mods-$(date +%F)/mods/ ~/Games/VC/mods/
\`\`\`

For a fresh game folder, create \`mods/\` inside it and rsync the same
way. For the Windows portable package, copy \`mods/\` whole into the
portable folder; \`mods.ini\` order inside the backup is already the
working order.

## Verify

\`\`\`
(cd backups/mods-$(date +%F)/mods && shasum -a 256 -c ../MANIFEST.sha256)
\`\`\`

## Not in this backup

- Downloads that were never installed into \`mods/\` (they stay where
  they were downloaded).
- \`foundry-models.drifted/\` is included as found on disk even though
  \`mods.ini\` does not list it; delete it from a restore if unwanted.
EOF

echo "backup: $DEST ($(du -sh "$DEST" | cut -f1))"
echo "mods files: $(find "$DEST/mods" -type f | wc -l | tr -d ' ')"
