# Handoff — 2026-12-05 — PS2 SFX bank validator

## Repo state
- Workspace `vc-mod`; engine checkout `reVC/`, branch `vcmods`, HEAD `1fc71479` plus the
  uncommitted integration tree (136 status entries: 78 modified, 58 untracked
  modules/tests).
- No git action taken: no commit, stage, branch, tag, push, reset, checkout, clean or
  stash.
- Installed build: `vcmods build 1055` in `~/Games/VC/reVC.app`, unchanged this
  session. No engine code was touched, so no rebuild or install was needed for this
  change.
- No game session was running while the checks ran, and the game was not launched.

## What shipped
### `scripts/validate_ps2_bank.py` (new)
Strict validator for a prepared VC SFX bank pair (`sfx.SDT` + `sfx.RAW`):

* 20-byte little-endian records (`offset`, `size`, `frequency`, `loopStart`,
  `loopEnd`), exactly `expected_count` of them.
* Contiguous offsets from zero (no gaps/overlaps), even sizes, every sample inside
  the raw file, and the last sample ending exactly at the raw size (no trailing
  bytes).
* Sample rates 1000–96000 Hz.
* Loop points are relative to their own sample; `0xFFFFFFFF` is the no-loop
  sentinel; both sentinels, a sentinel start with a finite end, an inverted range,
  or a point past the sample are errors.
* Allowlist: explicit `{index|sample, field, kind}` entries suppress named stock
  anomalies; suppressed entries are reported separately and never silently
  accepted. A malformed/missing member raises `BankError`; a rejected bank returns
  a report with `ok: false`.
* CLI: `--desc`, `--raw`, `--expected-count`, optional `--allowlist` and
  `--report`. Exit 0 valid, 1 rejected, 2 unreadable/usage. The report is flat
  text (`format`, `version`, `ok`, sizes, record count, CRC32 of both members,
  error/suppressed counts) for the native resolver to check later.

### `reVC/utils/test_vc_ps2audio.py` (new, 15 tests)
Covers the plan's two synthetic cases (gap/out-of-range loop; contiguous exact
coverage), count mismatch, odd size, sample-rate bounds, a sample outside the raw
file, loop inversion, both sentinels, missing-member `BankError`, allowlist
matching/suppression and allowlist files, the flat report and CLI exit codes, plus
a live stock-bank test.

## Verification
- Full harness from the workspace root:
  `python3 -m unittest discover -s reVC/utils -t reVC/utils -p "test_vc_*.py"`
  → **`Ran 1096 tests … OK`** (1081 before, +15 new).
- `python3 -m py_compile` on both new files: clean. No trailing whitespace.
- Stock PC bank (`~/Games/VC/audio/sfx.SDT` / `sfx.RAW`, read-only reads only):
  9,941 records, 198,820-byte description, 340,245,502-byte raw. Without an
  allowlist it exits 1 with exactly one anomaly: sample 439, offset 12,784,736,
  field `loopEnd`, value 134,678, expected 78,174 (that sample's size). With the
  reviewed allowlist entry it exits 0 with `suppressed: 1`, `errors: 0`.
- Synthetic gap/raw-too-small case: exit 1, error kinds `{"offset", "loop"}` as
  the plan expects.
- No build/install: the change is Python tooling plus a harness, not engine code.

## Blocker / next
- Task 9 (native resolver + panel switch) is blocked by `MAX_MODS = 8`:
  `mods/mods.ini` already has 8 packs. A `foundry-audio` pack needs a
  slot-consolidation decision (or an approved slot change) before it can be
  enabled. The validator's flat report is the format the resolver should check
  (sizes, CRC32, record count, `ok`).
- The stock PC bank is structurally valid but is not a PS2 bank; it is a baseline
  only. A real PS2 candidate must be validated with its own report before the
  resolver is enabled.
- Once a slot decision and a candidate exist: implement `VCModPs2AudioResolveBank`
  to resolve `foundry-audio/audio/sfx.SDT`/`.RAW` through
  `CFileMgr::FindModFile`, verify the report, copy the paths, set a named reason on
  every failure and keep the unchanged stock `fcaseopen` path; add the
  `PS2SFXOverride` row/ini hook; build/install; then play-check.

## Files not to touch
- `~/Games/VC/` game data (only `mods/` through the installer), `~/Library/Application Support/reVC/` saves/settings.
- `anim/cuts.img`, `anim/cuts.dir`, `anim/ped.ifp`.
- `.freebuff/foundry-archives/`, `.freebuff/foundry-real/output-final/` (evidence),
  `local-sources/*` (untracked snapshots).
- The downloaded source folders in Downloads (read-only references).

## Paste-ready next-session prompt
Continue in `vc-mod`, `reVC/` branch `vcmods`, HEAD `1fc71479` plus the uncommitted
tree. The PS2 SFX bank validator is implemented (`scripts/validate_ps2_bank.py`)
with 15 harness tests; full harness is 1096 OK, and the stock PC bank validates as
9,941 records with one allowlisted anomaly at sample 439. No engine change, so build
1055 is current. Next is Task 9, but it is blocked by `MAX_MODS=8` with
`mods/mods.ini` at 8 packs: decide the slot consolidation (or approve a slot
change), then implement the gated resolver and panel row, validate a real PS2 bank
with `--report`, and build/install. Do not commit/mutate git, do not launch the
game, do not modify stock game data.