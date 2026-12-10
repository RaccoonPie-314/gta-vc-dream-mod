#!/bin/bash
# Regenerate vc-mods.patch from the vcmods branch. Never hand-edit the patch.
# The librw submodule pointer is excluded from the superproject diff and its
# content diff is appended with vendor/librw/ path prefixes instead: a gitlink
# bump alone would leave a fresh bootstrap with the stock submodule, which
# does not compile against the SkyGFX hooks in src/extras. --binary keeps the
# gamefiles TEXT diff applyable; without it git apply refuses the patch.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$HERE/reVC"

branch=$(git branch --show-current)
if [ "$branch" != "vcmods" ]; then
	echo "on '$branch', expected 'vcmods'. Nothing written." >&2
	exit 1
fi

if [ -n "$(git status --porcelain)" ]; then
	echo "working tree is dirty - commit to vcmods first, then re-run." >&2
	exit 1
fi

old_librw=$(git ls-tree miami vendor/librw | awk '{print $3}')
new_librw=$(git ls-tree vcmods vendor/librw | awk '{print $3}')
git diff --binary miami..vcmods -- . ':(exclude)vendor/librw' > "$HERE/vc-mods.patch"
if [ -n "$old_librw" ] && [ "$old_librw" != "$new_librw" ]; then
	# the submodule commit must be present locally; the clean-tree check above
	# (submodules report dirty until committed) keeps the diff reproducible
	git -C vendor/librw diff --src-prefix=a/vendor/librw/ --dst-prefix=b/vendor/librw/ \
		"$old_librw..$new_librw" >> "$HERE/vc-mods.patch"
fi
echo "patch: $(grep -c '^+++' "$HERE/vc-mods.patch") files, $(git diff --shortstat miami..vcmods)"
