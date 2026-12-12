# Docs index — read this first

This file compresses 220 docs (~39k lines: 183 handoffs, 19 plans, 13 specs)
into the rebuild steps, rules, and bug lessons that matter. Read this, then
open the one linked handoff a symptom points at — not the whole folder.
Canonical full texts stay where they are: `AGENTS.md` (workspace invariants),
`docs/architecture.md` (code-shape rules 1–17), `docs/verification.md` (the
single live play-check list — never fork it into handoffs).

## Rebuild from zero

1. **Code.** Source of truth is `reVC/` on local branch `vcmods` (HEAD
   `6ebc8641`); upstream `mrxenginner/reVC` `miami` is pinned at `a26fff4`
   and read-only. Off-machine carrier is `vc-mods.patch` in the public repo
   `gta-vc-dream-mod/` (patch only — no source tree, no Rockstar data).
   From scratch: `scripts/bootstrap.sh [dest]` clones `miami`, inits only
   `vendor/librw` (ogg/opus stay empty; audio from Homebrew), detaches the
   pin, applies the patch.
2. **Patch rules.** Never hand-edit the patch. Regenerate only from a clean
   `vcmods` tree with `scripts/sync.sh`: it diffs `--binary` (the five GXT
   diffs must apply) and excludes the librw gitlink, appending the librw
   submodule diff with `vendor/librw/` prefixes if the pointer moved. A
   gitlink-only bump leaves stock librw, which does not compile against the
   SkyGFX hooks. Match the patch to `vcmods` HEAD before trusting it.
3. **Build.** `scripts/build.sh` (plain CMake Release; brew cmake/openal/
   mpg123/glfw). The Conan and premake routes fail here — don't retry them.
   Build needs `DEBUGMENU` (non-`MASTER` in `src/core/config.h`); CMake
   globs recursively, premake5 does not — a new `src/extras/` subdir needs
   a `premake5.lua` line. Windows exe: `premake-vs2022.cmd` in a portable
   folder with `scripts/windows/Play.bat` (`cd /d "%~dp0"`).
4. **Install.** Only with no session running (`pgrep -f
   "reVC.app/Contents/MacOS/reVC"` empty — AGENTS.md guard). Either
   `scripts/install.sh` into the game folder, or the Dock-pinned
   `Vice City Mods.app`, whose launcher rebuilds, installs, prints the
   sha256 to `build-launch.log`, then execs. Regenerate the launcher with
   `scripts/make-launcher.sh` if the checkout moves; never pin the
   build-tree app (same bundle id, no game data → folder chooser).
5. **Mods (no re-downloading).** Local backup `backups/mods-2026-12-10/`
   (6.1 GB) and cloud copy: private repo `RaccoonPie-314/vc-mods-backup`,
   release `mods-2026-12-10` (tar.zst in 3 parts + manifests; archive
   sha256 `7d02a69a…`). Restore is one rsync of its `mods/` into the game
   folder with the game quit; verify with its `MANIFEST.sha256`. The local
   folder was updated 2026-12-12: its `billie-jean/AUDIO/FLASH.ADF` is the
   rebuilt 60:06 encode (sha256 `65e8a316…`, also at
   `backups/billie-jean-2026-12-11/`) and its manifest was regenerated, so it
   matches the installed tree byte for byte. The cloud release predates that
   one-file swap; copy the local ADF over after a cloud restore until it is
   re-uploaded. Cloud
   restore: `gh release download mods-2026-12-10 -R
   RaccoonPie-314/vc-mods-backup -p 'mods-2026-12-10.tar.zst.part-*'`,
   concat in aa/ab/ac order, `zstd -d`, untar, rsync as above.
   `mods.ini` order is data (later lines win), cap is 8 packs
   (`MAX_MODS` in `FileMgr.h`). Current order: `foundry-base, wheels,
   billie-jean, foundry-models, foundry-world, foundry-ui, hd-icons,
   ai-weapon-upscale`. Disabled on disk (not in the manifest):
   `firetruck, jpvercetti, stockpolice, vehicles, foundry-models.drifted`
   (stale — do not use). Overlays: build/check only via
   `scripts/mk-overlay.py`; never hand-edit `.dir/.img`. After any pack
   change: `scripts/backup-mods.sh`, then tar/zstd/split/`gh release
   create` for the cloud copy.
6. **Tests.** From the `vc-mod` root (cwd matters — `test_vc_trails.py`
   reads a relative path):
   `python3 -m unittest discover -s reVC/utils -p 'test_vc_*.py'`
   (1133 OK at 2026-12-12). New panel row ⇒ update row-count and
   master-sweep pins and the compiled stubs in `test_vc_adrenaline.py` /
   `test_vc_character.py`. Prove a gate by inverting it and watching the
   focused harness fail.
7. **Publish.** Commit on `vcmods` → `scripts/sync.sh` →
   `VC_MODS_OPERATOR=RaccoonPie-314 scripts/publish.sh gta-vc-dream-mod`
   → restore the hand-added source-lock block in the generated
   `UPSTREAM.md` → commit/push **inside** `gta-vc-dream-mod/` only.
   Never push the upstream remote. Check `git rev-parse --show-toplevel`
   inside `reVC/` before any `git add` (a home-dir repo otherwise sweeps).

## Invariants (full text: AGENTS.md + architecture.md)

- Game data is read-only: `~/Games/VC/` install tree and
  `~/Library/Application Support/reVC/` — never delete/move/truncate;
  free space from build output only. `anim/cuts.img|.dir`, `ped.ifp`
  carry `uchg`; `cuts.img` exists only in this install and the Steam
  copy (115,083,264 B, sha256 `1a020de3…`, restored 2026-11-07 after its
  loss segfaulted cutscenes). Replace via `chflags nouchg` → install →
  `chflags uchg`.
- A change ships when the Dock launcher runs it; repo-only ≠ delivered.
- Nothing published names a tool/model or an absolute workspace path
  (write `vc-mod`); provenance `System: macOS arm64` is owned by
  `publish.sh`. A leak into a published repo is fixed by rewriting
  history, never a cleanup commit.
- Portability: platform APIs only in `src/skel/`, `FileMgr.*`,
  `CdStream_*`; no `#ifdef __APPLE__` in `src/extras/`; assets resolve
  through `mods/mods.ini`, never hardcoded paths; every flow needs the
  Windows portable equivalent; public packages carry no Rockstar data.
- One feature = `src/extras/vcmod<feature>.{cpp,h}` with its flag in the
  header; engine files get hook calls only. Feature-off must be
  byte-identical stock. Take-and-restore every borrowed field (vehicle
  AutoPilot/seats/status, ped stats/objective/anim/group, player
  timescale/camera/wanted, model requests). Pool handles, never raw
  pointers across frames. One config registry row per persisted switch
  (reader **and** writer, clamped defaults); panel/debug menu are
  consumers. Gate refusals say why in-game and in the log — never silent.
  Probes behind `VCMOD_DIAG` only (one ungated wander probe made a
  143 MB log in 25 min). Naming: `VCMod<Feature><Thing>`, `bVCMod…`
  flags, `VCMOD_<FEATURE>_<DETAIL>`, ini CamelCase, rows UPPER SHORT.

## Bug & conflict catalogue

Symptom → cause → durable rule. Open the linked handoff for detail.

### BECOME NPC (highest recurrence — read before touching)

- Body owned twice when features restored together → single suspend
  table `vcmodnpcsuspend.cpp`, enum order = data; switches staggered
  500 ms, crew/driver re-summoned ≥1 s later via own entry points,
  chase aborted never restarted; panel/pins show the *saved* value.
  New conflicting feature joins the table, not its own restore path.
  (`2026-11-17-become-npc-suspend`)
- Saved switch read after the mode already forced it off → restore
  wrong value. `VCModNpcSuspendBegin()` runs before the mode touches
  the body. (same doc)
- Civilians ignore NPC-mode Tommy → player ped is `MISSION_CHAR`, whose
  reactions early-out. Let the ped gates run.
  (`2026-11-11-npc-civilian-reactions`)
- Toggle-off left the ped possessed → off-edge drops objective, attractor,
  threat, sit, path, speed residue. (`2026-11-12-npc-toggle-reset`)
- Melee never lands → player branch never enters fight anims; take the
  ped fight path. (`2026-11-12-npc-melee-open`)
- Seat objective looped forever → verify the waits (21–24) actually run,
  not just that the objective was issued.
  (`2026-11-12-npc-seat-objective`)
- Hands-behind-back: lock → over-suppression (build 443, undone) → the
  shipped five-piece rule is load-bearing as a set: stock wander waits +
  fight seek radius (`SetSeek(wepRange/3)`) only; never force a pose at
  kill completion; civil/gang take the ped blocked branch, cop keeps
  the player branch; one double-back per wander start; pose ends into
  node-to-node walk at radius 1.0. (`2026-11-17-after-kill-pose` is
  canonical; `…-stock` and `2026-11-12-cop-doubleback-fix` superseded)
- Wander restart twitch → pose re-issued at same node; fix the hold,
  never suppress the pose. (`2026-11-14-npc-wander-twitch`)
- Blocking-car branch swap froze the player (tried 476, reverted 478) →
  ped branch sets `PED_FOLLOW_PATH`, player has no objective layer.
  Retry only with NPC-side path-end recovery.
  (`2026-11-13-npc-1to1-audit`)
- Standstill after ID check / armed chase → don't gate on `bIsStuck`;
  stock cop standoff logic stays as stock. (`2026-11-13-npc-wait-freeze`)
- Gang body never fought rivals → threat scan returned 0; worn gang
  registers rival-side (kin still spared).
  (`2026-11-16-gang-rival-sight-fight`)
- Corpse-flag crash `EXC_BAD_ACCESS 0x38` → `DEADPEDS` kept alive via
  stale threat when the event entity is gone; clear on null event
  regardless. (`2026-11-27-civilian-ai-corpse-flag-crash`)
- Stock gaps are player gates, not bugs to suppress: on-fire flee,
  horn cower, evasive step, aim bark all gate `!IsPlayer()` — NPC mode
  needs the ped package per case, one at a time.
  (`2026-11-18-npc-mode-stock-gaps`)

### Panel, keys, config

- Pinned switch did nothing (`CarFirstPerson` written, never read;
  `TrafficAI` same class) → every row needs a reader and a writer.
- Master sweep/pin clobbered a suspended switch → read the saved value
  everywhere (panel, counts, `VCModRowValue`).
- Passenger press silently cancelled → lock-on latch re-asserts the
  shoulder button; boarding must clear it (`VCModPassengerReleaseAim`),
  refusals noticed. (`2026-11-12-passenger-key`)
- Key capture fired the action being bound → handlers check
  `VCModKeyCapturing()`; pad binds are physical buttons.
  (`2026-11-16-keys-pads-combos`)
- Log explosion from per-frame probes → events unconditional, probes
  behind `VCMOD_DIAG` only. (`2026-11-12-diagnostics-gated`)

### Camera, combat, anims

- Anim-group swap crash (`oldman`/`jogger` out-of-range ids) → bounds
  check + fallback chain player→`std`; engine-wide side effect known.
- Lock lost walking / doom-aim retargeting → doom aim and lock agree;
  plant-frame torso clamp keeps the lock.
  (`2026-11-10-lockon-doomaim-and-wasd-unlock`)
- Gun never lowered after a burst (player only) → unified recovery
  tail, planted before aim-walk resumes. (`2026-11-09-weapon-recovery`)
- Two-hand Colt wrong everywhere but stock police → restrict the cop
  clip to stock police bodies. (`2026-11-28-colt-cop-body`)
- Cockpit via `ReqMode=MODE_1STPERSON` showed nothing → move the zoom
  ring stop only; VC shells are single-sided. (`2026-11-09-cockpit-view`)
- Drive-cam hold: instant drag-behind and instant centring were played
  and rejected; shipped shape freezes at held beta, re-couples past
  the stock 20° deadzone. Plus the Dec-2026 `DRIVE FREE CAM` switch
  with stock precedence. (`2026-11-14-drive-cam-stock-hold`,
  `2026-12-10-drive-free-cam-toggle`)
- Free-cam lock sweep never converged → heading owned by firing
  stance, raise stops on pose alone. (`2026-11-14-lockon-free-camera`)
- Coach exit crash → evicted `coach` anim block, not vehicle logic.
  (`2026-11-18-coach-exit-crash`)

### Crew, ride, gangs, chase, empire

- Crew spawned linked while Tommy on foot → `LEAVE_CAR` loop; link
  only when aboard with Tommy. (`2026-11-10-vercetti-crew-built`)
- On-rails car dragged sideways / "ramming" → a live `RideStyle=1` ini
  was the cause, not a bug; promotion order + `MISSION_STOP_FOREVER`
  release (30 m / 15 s / other car / re-press) rules in README.
  (`2026-11-12-crew-ride-style-and-pickup` supersedes `…-crew-rails-pickup`)
- AUTO DRIVE aggressive unreachable (key ring missed it, traffic cap
  re-imposed pace); SPEED LIMIT braked at cap → ring `OFF→SAFE→AGGRESSIVE`,
  throttle-only cut. (`2026-11-19-autodrive-cycle-speedlimit`)
- Gang-hunt convoy explosions → pairwise ≥12 m spawn spacing
  (`2026-11-29-gang-hunt-convoy-spacing`); tower hunts never arrived →
  spawn must share the road graph component or put men out
  (`2026-11-29-gang-hunt-tower-spawn`, `2026-11-27-army-base-hunt-traffic`
  — treat persistences as play-unconfirmed); press while dead is held
  for respawn (`2026-11-22-gang-hunt-death`).
- Fort Baxter U-turns → loader trim of unpaired external nodes;
  regression = invert the guard. (`2026-11-29-fort-baxter-traffic-path-repair`)
- Kin read as immune → gang index past a byte (GANG9 `0x100`) masked;
  index >byte is never masked. (`2026-11-15-army-gang-and-kin-side`)
- Chase use-after-free → pool handles only; dismount gated on the
  transport car (air start has none). (`2026-11-07-swat-chase`)

### Foundry assets, startup, rendering

- Startup heap corruption → `CDirectory::AddItem` past fixed 256-entry
  table (assert compiled out in Release); `Grow()` doubling, ASAN-verified.
  Same session: trails must use `RwRasterGetStride`, not 4 B/px.
  (`2026-12-04-startup-heap-corruption`)
- EntryInfo pool exhaustion (~68 min) → enlarged pools in `config.h`
  (entryinfos 3200→40000 etc.), no save impact.
  (`2026-11-15-entryinfo-pool-crash`)
- Untextured surfaces → TXD collision kept one whole dictionary;
  engine resolves own dict + `GENERIC` only → `foundry_txd_union.py`
  per-dictionary union before overlay build. (`2026-12-05-foundry-txd-union`)
- Airport slabs, three separate causes — do not conflate: (1) broken
  overlay `ISLANDLOD1`/`CDSEABED*` geometry dropped 2026-12-09
  (`2026-12-09-airport-fort-baxter-slabs`); (2) merge keyed instances by
  exact position → 2nd `IslandLOD1` hull + 498 doubled instances,
  fixed by 1 cm one-to-one pairing in `scripts/foundry_assets.py`
  (`2026-12-10-island-lod-double`); (3) still open: `NO BACKFACE CULL=1`
  shows stock LOD sheet inside-out over the airport — stock data.
- Removing the seven terminal-A "extras" broke the airport — reverted,
  do not reapply. (`2026-12-08-airport-terminal-parts`)
- HUD crosshairs silently stock → later-line loose `HUD.TXD` winning
  31/48 textures; fix is a per-texture merge (`build_hud_merge.py`),
  not reordering. (`2026-12-05-mod-load-order-audit`)
- Dead SkyGFX switches (read, never consumed) → wire through librw or
  close as named-inactive: `REPLACE PIPE` / `PS2 LIGHT` are inactive
  by decision — do not re-wire blindly. Droplet slots leak if not
  released. (`2026-12-04-matfx-texgen-blend` et al.)
- Neons load crash → nil `CColModel` from COLFILE ordering; path must
  match importer output. (`2026-12-03-neons-stage-particleex-flame`)
- Taxi paint wrong → 27 materials > 24 allowed; enlarge arrays.
  (`2026-11-28-taxi-door-color`)

### Audio, publish

- Radio silence = missing ADF data (restored); Flash FM's scrubbed
  track lives only in a local overlay, never shipped.
  (`2026-11-14-radio-adf-restore`, `2026-11-19-billie-jean-flash-fm`)
- An appended ADF is not heard even when it loads: the stock first-frame
  LAME `Info` tag still declares the old frame/byte count, `mpg123_length`
  reports the stock length, and `m_aTracks[].m_nLength` wraps before the
  new audio. Rebuild as one encode (correct tag) and place the track at a
  `NewGameRadioTimers` slot. (`2026-12-11-billie-jean-rebuild`)
- Cutscene `<KEY> missing` text is stock Rockstar table gaps.
  (`2026-11-16-cutscene-subtitles`)
- Patch/bootstrap failures and Dock-pin-to-build-tree: see Rebuild.
  Log is buffered — empty log on startup crash is normal; decode the
  `.ips`, and grep `[VCMOD status] packs` to confirm what loaded.

## Superseded — do not re-implement

- Deleted plan `ped-ai-overhaul` + the declined list in
  `2026-11-17-feature-scope-prune` (NPC inspector, BECOME NPC in
  vehicle, cop pursuit driving, time/weather systems…). Note: spawner
  shipped the same day; per-gang spawn weapons shipped 2026-11-22
  despite the prune line.
- Passenger gunner/driveby experiment (reverted whole); `PASSENGER
  MODE` toggle replaced by one-shot key.
- Per-lamp light cast (dropped in play); native-resolution fullscreen
  (reverted); `ReqMode`-forced cockpit (→ ring stop).
- Pose chain: cooldown → suppression+forced pose → stock poses → clamp
  → final five-piece rule (see catalogue). Blocking-car player branch
  (476→478), one armed-chase attempt (468).
- Crew rails → Nov-12 ride-style doc. Nov-12 NPC round-by-round docs →
  the roundup. Dec-02 Foundry micro-handoffs → Dec-02 final + Dec 3–5.
  Nov-16 private-repo backup → removed 2026-11-18; public patch flow.
- SkyGFX `REPLACE PIPE` / `PS2 LIGHT`: closed named-inactive, not TODOs.
- Specs saying "awaiting review" are usually stale — trust the later
  handoff + CHANGELOG over the plan date.

## Handoff digest (one line per cluster; full files in handoff/)

| Date | Files | Lesson |
|---|---|---|
| 11-07–08 | `swat-chase`, `batch1-verified`, `batch2-engine-medium`, `batch3-explosion-fbi`, `batch4-vehicle-visuals` | Chase + vanilla batches verified; bundled-path startup crash found. |
| 11-08 | `cop-pistol-fire-fix`, `drive-free-cam`, `no-strafe`, `panel-tabs-and-pins`, `passenger-driveby`, `vanilla-fixes-and-launcher` | Fire lookup, orbit, heading keys, tabs/pins (+ini-read bug), gunner removed, launcher. |
| 11-09 | `aim-walk`, `cockpit-view`, `cop-pistol-stance`, `light-cast`, `light-textures`, `rebindable-keys`, `review-and-publish`, `weapon-recovery` | Walk tail, ring-stop cockpit, stance, lamp cast dropped, pack lamps, keybinds, publish review. |
| 11-10 | `lockon-doomaim-and-wasd-unlock`, `native-fullscreen-reverted`, `vercetti-crew(-built)` | Doom-aim hijack; fullscreen reverted; crew spawn-link bug. |
| 11-11 | `crew-rails-pickup`, `gang-faction-membership`, `npc-civilian-reactions`, `npc-mode-full-ai`, `npc-probe-evidence`, `street-idle-wander` | Rails (superseded), GANG7/gaze, `MISSION_CHAR` root cause, 1:1 design, probes, wander. |
| 11-12 | extract series: `adrenaline/sit/street/npc/gang/ride-extract` | Pure moves to `vcmod*`; hooks only; play checks open. |
| 11-12 | `npc-seat-objective`, `npc-strong-personality`, `npc-toggle-reset`, `npc-melee-open`, `npc-mode-roundup`, `npc-double-shot`, `cop-behavior-extraction`, `cop-doubleback-fix` | Seat, personality, hand-back, melee path, burst, cop voice/ID, pose (later undone). |
| 11-12 | `crew-ride-style-and-pickup`, `passenger-key`, `ride-to-map-marker`, `diagnostics-gated`, `panel-help`, `layering-audit` | Crew live ini cause; latch cancel; marker; `VCMOD_DIAG`; row help; layering. |
| 11-13 | `character/player/combat-extract`, `chase-split`, `panel-split` | Module splits by sub-concern, harnesses follow. |
| 11-13 | `npc-1to1-audit`, `npc-armed-chase`, `npc-mode-fixes`, `npc-wait-freeze` | Branch swap reverted; armed chase; chat re-assert; no `bIsStuck`. |
| 11-14 | `body-type-banking`, `drive-cam-stock-hold`, `gang-group(-build)`, `infinite-ammo`, `lockon-free-camera` | Type from body; hold shape 3; CALL GANG built; ammo; free-cam stance. |
| 11-14 | `npc-combat-parity`, `npc-wander-twitch`, `radio-adf-restore`, `refactor-flow`, `ride-to-map-marker-auto`, `save-anywhere-autosave` | Parity census; twitch cause; ADF restore; flow rules; marker auto; autosave. |
| 11-15 | `army-gang-and-kin-side`, `audio-completeness`, `autodrive-speedlimit`, `entryinfo-pool-crash`, `gameplay-keybinds` | GANG9 mask; audio inventory; stock driving styles; pools; keybinds. |
| 11-15 | `npc-player-walk(-a,-b)`, `npc-stock-combat-design/-a/-b/-c` | WASD slices; melee/guns/receiving parity slices. |
| 11-16 | `autodrive-crew-pace`, `cutscene-subtitles`, `gang-rival-sight-fight`, `keys-pads-combos`, `lockon-walk-shot-windup` | Pace/weave; stock text gaps; threat fix; chords; wind-up back. |
| 11-16 | `npc-mission-target`, `npc-mode-aim-pose-after-kill`, `npc-ped-wounds-toggle`, `repo-backup` | Mission hunt; kill-frame lower; wounds; private backup (later removed). |
| 11-17 | `after-kill-pose(-stock)`, `become-npc-suspend`, `feature-scope-prune`, `follow-anims` | Pose rule final; suspend table; prune; follower shield. |
| 11-17 | `global-find`, `npc-spawner`, `panel-housekeeping`, `panel-nav-default-cell` | Find box; spawner refusals; per-tab sweeps; pad rest cell. |
| 11-18 | `chase-blip-hidden`, `coach-exit-crash`, `commit-and-publish`, `empire-business-slice-a`, `npc-mode-stock-gaps`, `npc-run-speed`, `npc-stock-gaps-build` | Blip in saves; anim eviction; publish; Empire A; stock gaps + build. |
| 11-19 | `autodrive-cycle-speedlimit`, `billie-jean-flash-fm`, `flash-fm-billie-jean`, `gang-hunt` | Key ring/throttle limit; scrubbed track overlay; hunt born. |
| 11-22 | `gang-hunt-convoy/-death/-npc/-offroad`, `gang-weapons`, `jp-vercetti`, `medic-revive`, `npc-crossfire-target` | Convoy, death-hold, exclusion, open ground, weapons, JP, revive, crossfire beat. |
| 11-23 | `empire-rival-crews`, `gang-hunt-compound-arrival`, `join-gang`, `street-wars` | Rivals at doors; put men out; JOIN flip; ambient wars. |
| 11-26–27 | `npc-spawner-pool-guard`, `army-base-hunt-traffic`, `civilian-ai-corpse-flag-crash`, `graphify-knowledge-graph`, `speed-limit-engine-audio` | Pool-free guard; hunt telemetry; corpse crash; graph; governed audio. |
| 11-28–29 | `colt-cop-body`, `diagnostic-gating`, `npc-panel-category`, `taxi-door-color`, `cinematic-camera`, `cinematic-fight-camera`, `fort-baxter-traffic-path-repair`, `gang-hunt-convoy-spacing`, `gang-hunt-tower-spawn` | Cop-only clip; log trims; NPC page; paint capacity; cinematics; U-turn trim; spacing; tower spawn. |
| 11-30–12-01 | `themodfoundry-slice0-preflight`, `themodfoundry-review-and-dryrun` | 6 packs→cap pressure; review fixes, dry-run validated. |
| 12-02 | 17 Foundry micro-handoffs (`slice2-*`, `slice4-*`, `slice5-real`, `slices6-9`, `vicemips-*`, deeps/finals) | Scaffold/policy, feature-off stock; collapse to `themodfoundry-final` + Dec 3–5. |
| 12-03 | `mod-integration-progress`, `neons-*`, `particleex-*`, `project2dfx-task1-finish`, `world-task2-neons` | Parity guard never below stock; importer + COLFILE crash; profiles gated. |
| 12-04 | `startup-heap-corruption`, `status-report-and-neo-rim-gate`, `skyfx-pipe-gates`, `skyfx-inactive-switches`, `skyfx-envmap-target`, `matfx-texgen-blend`, `road-gloss-and-droplet-life`, `foundry-ui-and-skygfx-switches`, `weapon-upscale` | `Grow()`; status block; pipe gates; named-inactive; envmap; dead switches wired; droplet leak; UI live. |
| 12-05 | `foundry-txd-union`, `mod-load-order-audit`, `foundry-panel-section`, `neons-verified`, `news-chopper-no-clothes-reset`, `ps2-bank-validator` | Union 53→3; HUD merge + cap; panel section; Neons 120/120; chopper; bank validator. |
| 12-06–09 | `airport-fort-baxter-fix`, `airport-terminal-parts`, `airport-fort-baxter-slabs` | Union live, slabs persist; extras removal reverted; geometry dropped. |
| 12-10 | `island-lod-double`, `drive-free-cam-toggle`, `mods-backup`, `cloud-backup-docs-index`, `final-audit` | 1 cm merge fix; switch + patch packaging; mods backup local+cloud; docs INDEX; reader-less pins (EMPIRE/GANG HUNT/1ST PERSON) fixed + guard test. |
| 12-11 | `billie-jean-rebuild`, `weapon-bank-npc-gate` | Appended ADF encodes inherit the stock LAME `Info` length → engine measured 55:34; rebuild as one encode with the song at the 7:32 new-game slot. Bank runs only in BECOME NPC, re-grants a missing gun, and banks police loadouts (SWAT/FBI/street/Vice). |
| 12-12 | `weapon-bank-publish-install-check` | Public push of `a21afa96`; patch re-applied and built on a fresh `miami` clone; installed build 1088; mods backup's Flash FM ADF refreshed so one rsync restores the installed tree. |

Plans/specs: SWAT chase P0/P1a, crew, gang faction, NPC full-AI, body
banking, CALL GANG, autodrive+speedlimit, player-walk, stock combat,
Empire slice A, gang weapons, Foundry foundation/frontend/world/rendering
— all implemented (see matching handoff rows above); their specs' status
lines may lag. `2026-11-08-vice-extended-picks` is the pack selection
record. Foundry asset provenance: `docs/assets/foundry/sources.json`.
