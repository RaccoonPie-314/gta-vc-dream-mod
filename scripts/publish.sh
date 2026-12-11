#!/bin/bash
# Assemble the folder that can go public: patch, docs, scripts. Nothing else.
# Builds into a temp stage, scans it, then syncs it onto OUT (keeping OUT/.git),
# so re-running after a commit refreshes an existing repo instead of refusing.
# It never inits a repo, adds a remote, or pushes.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$HOME/Desktop/vc-mod-public}"
UPSTREAM_URL="https://github.com/mrxenginner/reVC"
BRANCH="miami"
PIN=a26fff4
MOD="$(git -C "$HERE/reVC" log --format='    %h %s' "$PIN..vcmods")"

for f in README.md CHANGELOG.md vc-mods.patch scripts/windows/Play.bat; do
	[ -f "$HERE/$f" ] || { echo "missing $HERE/$f, run scripts/sync.sh" >&2; exit 1; }
done
if ! tr -d '\r' < "$HERE/scripts/windows/Play.bat" | grep -Fxq 'cd /d "%~dp0"'; then
	echo "scripts/windows/Play.bat lost its portable working-directory line" >&2
	exit 1
fi
if [ -e "$OUT" ] && [ ! -f "$OUT/UPSTREAM.md" ]; then
	echo "$OUT exists and isn't a folder this script made - refusing to touch it" >&2
	exit 1
fi

# The license condition digests SystemName:OperatorName:ISODate:RepoURL. The
# system field names the build host; nothing in this folder names a model or a
# vendor. Don't invent an operator either: leave the field unfilled and say so.
SYSTEM_NAME="macOS arm64"
stamp=$(date -u +%Y-%m-%dT%H:%M:%SZ)
if [ -n "${VC_MODS_OPERATOR:-}" ]; then
	hash=$(printf '%s' "${SYSTEM_NAME}:${VC_MODS_OPERATOR}:${stamp}:${UPSTREAM_URL}" | shasum -a 256 | cut -d' ' -f1)
else
	hash='(unset - rerun with VC_MODS_OPERATOR="name" set)'
fi

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/repo/scripts/windows"
cp "$HERE/README.md" "$HERE/CHANGELOG.md" "$HERE/vc-mods.patch" "$stage/repo/"
cp "$HERE"/scripts/*.sh "$stage/repo/scripts/"
cp "$HERE"/scripts/*.py "$stage/repo/scripts/"
cp "$HERE/scripts/windows/Play.bat" "$stage/repo/scripts/windows/"
cp -R "$HERE/docs" "$stage/repo/"
cp "$HERE/reVC/LICENSE.md" "$stage/repo/"

cat > "$stage/repo/UPSTREAM.md" <<EOF
# Where this came from

Built against [$UPSTREAM_URL]($UPSTREAM_URL), branch \`$BRANCH\`, commit \`$PIN\`.

Rendering source locks:

- **ViceMips v1.1 Fixed** — DK. [Release](https://github.com/DK22Pac/ViceMips/releases/tag/v1.1),
  source commit \`9b2fdf898c775575316db83fdea89140468a4b54\`.
  \`ViceMips_v1.1.zip\`: 54,669 bytes,
  SHA-256 \`36451d14e8404dca39779aef7aaa605e0652619382333183e0d33398562fbc66\`.
  \`ViceMips_byDK.asi\`: 98,304 bytes,
  SHA-256 \`e6c7d59926296100379cd6c1e893526447112c73f09c1a3b84fab8d1af47506f\`.
  Acquired from the official GitHub release after the MixMods page returned a
  browser-verification challenge; the ASI was inventoried and hashed, never run.
- **Sharp Trails v2.0a** — aap; MIT; source commit
  \`a0297a77df70e958d4b2e7d666da28a6cb0b3654\`.
  [Source](https://github.com/aap/sharptrails/tree/a0297a77df70e958d4b2e7d666da28a6cb0b3654).
- **SkyGFX** — aap; source commit
  \`bfc5ab40899c5ea082859537ed6a545364ea97e9\`.
  [Source](https://github.com/aap/skygfx_vc/tree/bfc5ab40899c5ea082859537ed6a545364ea97e9).

Mod commits on top of it:

$MOD

reVC is MIT with a proof-of-usage condition (see LICENSE.md). That condition
also covers systems that read this repository, so the use is recorded in
upstream's PROOF_OF_USAGE.md.

Usage record for the build of this folder:

    System:   ${SYSTEM_NAME}
    Operator: ${VC_MODS_OPERATOR:-(not supplied at build time)}
    Date:     $stamp
    Target:   $UPSTREAM_URL
    Hash:     $hash

## Rebuilding

\`\`\`
scripts/bootstrap.sh [dest]   # clone upstream, detach to $PIN, apply vc-mods.patch
scripts/build.sh              # cmake, Release
scripts/install.sh            # drop the bundle into the game folder, re-sign
\`\`\`

Game data is not here and can't be: it's Rockstar's. Bring your own licensed copy.
EOF

cat > "$stage/repo/.gitignore" <<'EOF'
reVC/
build/
*.zip
.DS_Store
EOF

leaks=$(find "$stage/repo" \( -type d \( -name data -o -name models -o -name gamefiles \) \
	-o -type f \( -iname '*.set' -o -iname '*.dat' -o -iname '*.ide' -o -iname '*.ied' \
	-o -iname 'gta-vc.exe' -o -iname 'mss32.dll' -o -iname 'revc.ini' -o -iname 'revc.log' \
	-o -iname 'savegame*' \) \) -print 2>/dev/null || true)
if [ -n "$leaks" ]; then
	echo "refusing to publish, found local or Rockstar content:" >&2
	printf '%s\n' "$leaks" | sed 's/^/  /' >&2
	exit 1
fi

mkdir -p "$OUT"
rsync -a --delete --exclude '.git' "$stage/repo/" "$OUT/"
echo "wrote: $OUT ($(du -sh "$OUT" | cut -f1))"
find "$OUT" -type f -not -path "$OUT/.git/*" | sed "s|^$OUT/||" | sort
echo
if [ -d "$OUT/.git" ]; then
	echo "refreshed an existing repo - commit and push from inside it."
else
	echo "to publish, from inside that folder:"
	echo "  git init -b main && git add -A && git commit -m 'patch set against reVC $PIN'"
	echo "  git remote add origin <your repo url> && git push -u origin main"
fi
