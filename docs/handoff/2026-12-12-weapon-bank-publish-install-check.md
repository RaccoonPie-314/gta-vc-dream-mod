# Handoff: weapon bank published, install path re-verified

Date: 2026-12-12
Repo: `vc-mod/reVC`, branch `vcmods`, HEAD `a21afa96` (was `e274514d`)
Public: `RaccoonPie-314/gta-vc-dream-mod`, `main`, HEAD `127b988`
Installed: yes — build 1089 into `~/Games/VC/reVC.app` with
`pgrep -f "reVC.app/Contents/MacOS/reVC"` empty. No play test this session.

## What shipped

`a21afa96` — WEAPON BANK runs only inside BECOME NPC, banks a police body's
stock `CCopPed` loadout (street Colt .45, FBI MP5, SWAT and Miami Vice Uzi)
before the gang gate, and grants the banked gun again with the stock gang
ammo when its slot no longer holds it. It left the BECOME NPC suspend set.
The public patch, CHANGELOG and the revised spec/handoffs are in `127b988`.

## Why the install path was re-checked

The public carrier is the only thing that leaves the machine, and the mods
tree is local-only, so "next install" has two halves: code from the patch and
assets from the backup. Both were exercised:

1. **Patch applies on a fresh checkout.** Local clone of `miami`, librw at the
   old pin `0ad67ee2`, `git apply vc-mods.patch` — clean (2 whitespace
   warnings for blank lines at EOF, harmless).
2. **Patch tree builds.** CMake Release build in that clone succeeded and
   linked `reVC.app`. This is the `bootstrap.sh` → `build.sh` path from zero.
3. **Current tree builds and installs.** `scripts/build.sh` clean, then
   `scripts/install.sh`; installed binary reports `vcmods build 1089`, embedded commit
   `a21afa96…`, sha256 `fb04afc1…` (the build tree binary differs only by
   the shipped bundle id and the ad-hoc signature). The first install ran
   before the commit, so the binary was rebuilt and reinstalled to carry the
   commit hash of the code it runs.
4. **Mods backup now restores the installed tree byte for byte.** The
   2026-12-10 snapshot still carried the old appended Flash FM overlay, so
   restoring it alone brought back the 55:34 station. Its
   `billie-jean/AUDIO/FLASH.ADF` was replaced with the 2026-12-11 rebuild
   (sha256 `65e8a316…`, also in `backups/billie-jean-2026-12-11/`), its
   `MANIFEST.sha256` regenerated, and the backup README notes the swap. The
   manifest now verifies both inside the backup and against
   `~/Games/VC/mods` (111 files, no differences in file set or content).
5. **Prerequisites present.** `mods.ini` lists the eight packs
   (`foundry-base, wheels, billie-jean, foundry-models, foundry-world,
   foundry-ui, hd-icons, ai-weapon-upscale`), each directory exists; stock
   `data`, `models`, `txd`, `anim`, `audio`, `TEXT`, `skins`, `movies`,
   `mss` are in place; `anim/cuts.img` is 115,083,264 bytes with sha256
   `1a020de3…` and still carries `uchg`.
6. **Launcher untouched and correct.** `Vice City Mods.app` bakes
   `VCMODS_REPO` to this workspace checkout (`vc-mod`), which is the current
   tree; a Dock click rebuilds, installs and launches. Regenerate with
   `scripts/make-launcher.sh` only if the checkout moves.

Settings that make the mod *behave* as it does now (feature switches,
keybinds) live in `~/Library/Application Support/reVC/reVC.ini` and
savegames in the same folder. Installs never touch that folder. Wiping it
resets every switch to its default; it is not covered by the mods backup
(only the 12-11 Billie Jean work has an asset backup).

## Known gaps (not blockers for a macOS reinstall)

- The Windows portable path was not exercised (owner deferred it). The patch
  build on macOS says nothing about the premake route; `docs/INDEX` rebuild
  step 3 lists what Windows needs.
- No play test of the new bank behaviour this session; the play matrix is in
  `2026-12-11-weapon-bank-npc-gate.md`.
- Reinstalling the *game* data itself is out of scope: `mods/` is the only
  local-only half, and its backup is now current.

## Another Mac: built from the published folder

The second-machine path was exercised end to end on a clean copy of
`gta-vc-dream-mod` (no `.git`, no `reVC/`):

1. `scripts/bootstrap.sh` cloned upstream from GitHub, initialised only
   `vendor/librw`, detached `a26fff4`, created `vcmods` and applied
   `vc-mods.patch` — clean (2 blank-line-at-EOF warnings).
2. `scripts/build.sh` produced `reVC/build/src/reVC.app` (`arm64`, minos
   11.0). The embedded git sha is the upstream pin, because the patch is
   applied to a detached checkout there; the build counter differs from this
   machine's (5160).
3. `GAME_DIR=/tmp/fakegame scripts/install.sh` installed into a bare folder
   that only had `data/`: app copied, bundle id stamped, ad-hoc signature
   verified, and the three linked dylibs (`libopenal`, `libmpg123`,
   `libglfw`) are inside `Contents/Frameworks`.

What the second Mac still needs, none of it in the public repo: Homebrew
`cmake openal-soft mpg123 glfw` (README), its own licensed game data, the
`mods/` tree from the backup below, `scripts/make-launcher.sh` run there (the
launcher bakes the checkout path), and optionally
`~/Library/Application Support/reVC/` for the same switches and saves.

## Cloud backup updated

Release `mods-2026-12-12` in the private `RaccoonPie-314/vc-mods-backup`
repo, uploaded from `backups/mods-2026-12-10/` after the ADF swap:
`mods-2026-12-12.tar.zst` (3,779,788,667 B, sha256 `b0c4e7ae…`) split into
three parts ≤ 1.5 GB with `PARTS.sha256`, plus `MANIFEST.sha256`,
`ARCHIVE.sha256` and the backup README. The extracted
`billie-jean/AUDIO/FLASH.ADF` from the archive hashes to `65e8a316…`, so the
Billie Jean fix survives the trip. The earlier `mods-2026-12-10` release is
left in place but holds the old 55:34 overlay.

## Tests

Full suite 1133 OK from the `vc-mod` root. `vc-mods.patch` regenerated from a
clean tree (354 files, 64,691 insertions, 1,156 deletions).

## Do not touch

- `~/Games/VC/` and `~/Library/Application Support/reVC/` are read-only;
  `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp` carry `uchg`.
- Never push reVC's `origin` (upstream, read-only). Publish only through
  `scripts/sync.sh` + `scripts/publish.sh gta-vc-dream-mod`.
- Install only while `pgrep -f "reVC.app/Contents/MacOS/reVC"` is empty.
