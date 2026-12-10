# Road gloss switch, rain droplet lifetime

Date: 2026-12-04. Build: local Release, built after the startup heap fix and the
status report. Workspace: `vc-mod`.

Covers three fixes: the road gloss switch, the world pipe switch (both read only
a legacy Graphics-menu flag), and the rain droplet slot leak.

Your two notes from the last play pass:

> raindrop idk if u talking ab the one stuck on the screen on the raining rain.
> The road glossy not sure either, just has the light reflection and das all.

**Yes** — the "raindrop" in the play checks is the screen-droplet overlay: water
beads that sit on the camera during rain and slide off when you drive. It is the
`NEO WATER DROPS` row (SkyGFX owns it; ParticleEx yields). There is only one such
system in this build, so what you saw stuck is that one.

Two defects came out of looking at it.

## 1. NEO GLOSS PIPE changed nothing (`custompipes_gl.cpp`, `custompipes_d3d9.cpp`)

The panel row writes `bVCModSkyGfxNeoGlossPipe`, and the status report printed it
as `gloss 1`, but neither render callback ever read it. Both asked only
`GlossEnable`, a flag left over from the stock Graphics menu option
`NeoRoadGloss` (written in `re3.cpp`), which is off unless you open that menu.
So the switch flipped a value nobody used, the gloss pass bailed on its first
line, and the only thing on a wet road was the ordinary lighting you described.

- `VCModSkyGfxRoadGloss()` (`vcmodskygfx.cpp/.h`) is the effective value:
  `bVCModSkyGfx && bVCModSkyGfxNeoGlossPipe`. `VCModSkyGfxNeoCars()` (the status
  column) forwards to it, so the readout and the draw agree.
- Both `glossRenderCB`s now draw when `GlossEnable || VCModSkyGfxRoadGloss()`.
  The legacy menu option still works; the panel switch finally does too.

What gloss needs to be visible, so a check can tell "switch works" from "no data":

- the atomic must carry the wet-road flag from the IDE (`m_wetRoadReflection`,
  `flags & 1` in the model parser) — only those roads get the gloss pipe;
- that road's texture needs a partner named `<texture>_gloss` inside
  `neo/neo.txd`. The shipped dictionary has 16 of them
  (`road2_256_gloss`, `roadLOD_gloss`, `Tar_1line256HV_gloss`, …), so some road
  textures still have no gloss layer even with the switch on;
- `WORLD PIPE` (and `SKYGFX`) must be on, because the gloss pipe is the
  wet-road variant of the world pipe and the attach site is gated by it.

## 2. Rain droplets ran out for the rest of the session (`screendroplets.cpp`)

`NewDrop` takes one of 2000 slots and counts it in `ms_numDrops`. `Fade` released
a slot only when the drop faded — `else if(fades)`. Splash drops are created with
`fades=false` and a 10 s lifetime (`SprayDrops`, hydrants, splashes), so each one
kept its slot forever after its alpha ran out. A rainy drive spawns hundreds of
them; once `MAXDROPS` was full `NewDrop` returned nil and no rain drop appeared
again until the level reloaded. That is the "stops raining on the lens" feeling,
and it is also why the overlay could look frozen: the live drops stopped
replacing themselves.

`Fade` now ends every drop at its lifetime, fading or not, and clamps the fading
alpha instead of letting it run past 0:

```
if(time >= lifetime){ ms_numDrops--; active = false; return; }
if(fades){ color.a = (uint8)Clamp(255.0f - time/lifetime*255.0f, 0.0f, 255.0f); }
```

A non-fading drop now holds full alpha and then goes; a fading one leaves as
before.

## 3. WORLD PIPE had the same dead switch (`custompipes_gl.cpp`, `custompipes_d3d9.cpp`)

Both `worldRenderCB`s opened with `if(!LightmapEnable){ stock draw; return; }`, and
`LightmapEnable` is only written by the stock Graphics menu's `NeoLightMaps`
option (`re3.cpp`) and the debug menu. The world pipe is attached only while
`WORLD PIPE` is on, so the callback always bounced straight back to the stock
draw: the switch changed which pipeline the atomic pointed at and nothing else.

Both callbacks now read the panel switch next to the legacy flag:

```
if(!LightmapEnable && !VCModSkyGfxWorldPipe()){ stock draw; return; }
```

`VCModSkyGfxWorldPipe()` already existed and gates the attach sites, so panel
row and draw now agree. This also feeds the gloss pipe, which draws its world
pass through `worldRenderCB` before the gloss overlay.

## 4. The gloss had no textures at all (`custompipes.cpp`)

Play after the switch fixes still showed ordinary lighting on a wet road in the
rain. `CustomPipeInit` opened `neo/neo.txd` with
`RwStreamOpen(rwSTREAMFILENAME, …)`, which resolves against the game directory.
There is no `neo/` in `~/Games/VC` — the dictionary sits in the app bundle's
`gamefiles` (or would sit in a mod pack) — so the open failed, `neoTxd` stayed
nil, and `GetGlossTex` returned nil for every material. The gloss pass has been
drawing nothing since the Neo data was first wired, no matter which switch was
on. The same nil dictionary also cost `EnvMaskTex`
(`CarReflectionMask` in the same txd) for the vehicle reflections.

It now reads the file through `CFileMgr::LoadFile` (mod packs first, then the
bundled gamefiles, the same resolver as every other asset) and parses it from an
`rwSTREAMMEMORY` stream. The launch report gained a readiness line so "switch on
but no data" can be told apart from "looks the same":

```
[VCMOD status] neo.txd 1 textures 18
```

## Verification

- `scripts/build.sh` clean (Release, librw rebuilt, app re-signed).
- New `reVC/utils/test_vc_screendroplets.py` (7 tests): slot released without a
  fade, release ordered before the fade branch, bounded alpha, `ms_numDrops++`
  in `NewDrop`, `VCModSkyGfxRoadGloss` reads the panel switch, both backends ask
  for it, accessor declared, panel row writes the switch.
- `test_vc_skygfx.py` green (20 + 2 world-draw tests); its neo-gate test now
  checks the gloss switch where the flag actually lives. `test_vc_status.py`
  unchanged and green. The world-draw tests pin the `WORLD PIPE` gate and that
  the stock fallback stays behind it, on both backends.
- Full harness: `Ran 1062 tests … OK`. `test_vc_screendroplets.py` also pins
  that `CustomPipeInit` resolves `neo/neo.txd` through `CFileMgr` (no
  `rwSTREAMFILENAME`), that the readiness accessors exist, and that the report
  prints them.
- Installed into `~/Games/VC/reVC.app` with `scripts/install.sh`; a 32 s run
  stayed alive and the launch report now shows `world 1`, `gloss 1` and
  `neo.txd 1 textures 18`, so the gloss pass has its textures for the first time.
  No new crash report.
- Not done: no play pass. Gloss visibility and droplet behaviour after a long
  rain drive are still hands-on checks.

## Play check

1. Launch from `~/Games/VC/Vice City Mods.app`, panel `WORLD` page.
2. `NEO GLOSS PIPE` on (your ini already has it), drive a wet road in the rain
   at night: gloss shows as a specular sheen sliding along the tarmac as the
   camera moves. Turn it off: sheen gone, lighting unchanged. Roads whose
   texture has no `_gloss` partner look the same either way — that is data, not
   the switch.
3. `WORLD PIPE` off/on (it is on in your ini): off is the stock world draw, on
   draws the Neo world pass with dual textures and lightmaps where the txd has
   them. Toggle it while looking at a lit street and at a non-vertex-coloured
   building; the atomics must not get stuck on one pipeline.
4. Rain: stay out in the rain for a few minutes, drive to splash hydrants, then
   watch the beads. They must keep arriving the whole time instead of thinning
   out and stopping.
