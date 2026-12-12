# Where this came from

Built against [https://github.com/mrxenginner/reVC](https://github.com/mrxenginner/reVC), branch `miami`, commit `a26fff4`.

Rendering source locks:

- **ViceMips v1.1 Fixed** — DK. [Release](https://github.com/DK22Pac/ViceMips/releases/tag/v1.1),
  source commit `9b2fdf898c775575316db83fdea89140468a4b54`.
  `ViceMips_v1.1.zip`: 54,669 bytes,
  SHA-256 `36451d14e8404dca39779aef7aaa605e0652619382333183e0d33398562fbc66`.
  `ViceMips_byDK.asi`: 98,304 bytes,
  SHA-256 `e6c7d59926296100379cd6c1e893526447112c73f09c1a3b84fab8d1af47506f`.
  Acquired from the official GitHub release after the MixMods page returned a
  browser-verification challenge; the ASI was inventoried and hashed, never run.
- **Sharp Trails v2.0a** — aap; MIT; source commit
  `a0297a77df70e958d4b2e7d666da28a6cb0b3654`.
  [Source](https://github.com/aap/sharptrails/tree/a0297a77df70e958d4b2e7d666da28a6cb0b3654).
- **SkyGFX** — aap; source commit
  `bfc5ab40899c5ea082859537ed6a545364ea97e9`.
  [Source](https://github.com/aap/skygfx_vc/tree/bfc5ab40899c5ea082859537ed6a545364ea97e9).

Mod commits on top of it:

    a21afa96 Bank police bodies' stock loadout; re-grant a missing banked gun
    e274514d Add the WEAPON BANK switch: a worn gang skin locks in its gun
    fbe8b60a Keep Tommy's player idle animations out of NPC mode
    03e4f1c5 Hold the spawned gang on the leader's target through his aim pauses
    e626329d Give EMPIRE, GANG HUNT and 1ST PERSON pins startup readers
    6ebc8641 Ship SkyGFX, Foundry rendering and the drive free cam switch
    1fc71479 Ship the accumulated gameplay updates
    1bba5b6f Stand the attack crew off the marker and keep them hunting
    54f91a22 Let rivals take a racket and let the player take it back
    949719db Sell racket upgrades at the counter
    3c3059ff Answer the empire key when there is nothing to do
    47d2df51 Offset the empire marker off the story marker and stop re-arming the help line
    bdcd13da Require a picked racket before the empire buys
    c6725275 Run the empire loop at the door: marker, buy, collect, pay day
    dc0a406f Give the empire its panel page, key slot and debug actions
    cd8e9b96 Read empire ownership from the story blips and persist it in the ini
    b5377067 Add the empire business tables and economy
    3ffb18c1 Let the NPC-mode body panic and flee when it catches fire
    b0165f0c Let the NPC-mode body bark when it aims
    a4476645 Let the NPC-mode body step aside from a car bearing down
    c70189ac Add the NPC FIRE switch, wired to nothing yet
    6157e4c5 Ship follow anims and follow safety, the health key and the army side
    de225b9c Ship the NPC spawner, the BECOME NPC suspend table and panel housekeeping
    bfc0d4d0 Add autodrive, the speed limit and per-feature key slots
    46e9f0ff Ship NPC stock combat, the BECOME NPC walk, ped range and bigger pools
    aebb665e Ship CALL GANG, infinite ammo, saves and the army gang
    3f62c78d Ship the drive camera's stock deadzone hold
    ff1f9847 Ship body-type banking for BECOME NPC
    c0477aa5 Ship NPC combat parity, the wander fixes and the module slices
    1641b0fb Ship free-camera lock-on and the RIDE TO map-marker destination
    4fc7fcd9 Ship the NPC-mode module split and the standstill fix
    bb3fe88b Ship NPC mode, the Vercetti crew, panel help and diagnostics
    8d57f7c9 Ship lit car lamp textures, the vehicle spawner and fitted sirens - LIGHT TEXTURES: a replaced model's lamp material swaps to its lit texture   while that car's lights are on, back to the unlit face when they are off;   DRIVING row, default on - Car light cubes fade from 15 m to 8 m, so no translucent box hugs a parked car - FBI Car, FBI Rancher and Vice Cheetah run the stock four-corona siren seated   per model; the police bar narrows to its roof blocks - Tail lamps stay red in reverse; the white reversing marker is gone - SPAWN VEHICLE on DEBUG lists every car model and queues a spawn ahead - Rebindable mod keys with a KEYS page; direct key reads skip while capturing - Firetruck cannon fires from the muzzle and the barrel turns with the aim - Harnesses: test_vc_lighttex, test_vc_carlights, test_vc_spawn, test_vc_keys
    d6070c52 Add gun recovery tails and free movement while locked on
    57f4568f Ship the vanilla fixes, world fixes, tabbed panel and two-hand stance
    d01bb3c2 Add traffic AI, path probe and interior mods
    d812138b Mount asset mods from a portable mods folder
    287138f9 Name the crime and its dispatch line per tier
    d61bfd36 Give the player's ride its own seat rule for later backup cars
    133e2cca Ride the vice tier as a pair regardless of the car's seat data
    3f589c60 Scale the squad response to the crew size and the tier
    23596aa8 Ride the squad in the tier transport instead of following on foot
    bbda9b99 Stop the squad's cop AI from arresting the player during the mission
    ac521791 Lay the chase route out by distance so the leader never starts at the station
    92a5fab1 Walk chase lanes forward only and unlock the mission cars
    62b324c0 Keep the chase route off boat lanes so the leader does not drown at spawn
    3aa21eb5 Track the chase leader by handle so the engine's death cleanup cannot double free
    ea842db1 Clean up mission objects without freeing live references
    f1cd5ced Add the marina boat escape and the U capture key
    35ef2a8f Log the player's position with K for authoring the marina
    996d3923 Add never-wanted, friendly fire, and the ground squad
    18175ce2 Add the leader's car swap and the accomplice pickup
    bf219668 Give the leader a 200 m head start with a 10 second delay
    207f1f3f Drive the leader along a two-stop route with the pressure rule
    bfa3895b Spawn the chase leader with a blip and a leash fail
    69cdda45 Cycle the eight VICE uniforms with repeated 3 presses
    adf04c0c Teleport to the station forecourt with J
    8ce27997 Add COP and VICE tiers and pin the chase station to VCPD HQ
    558259cc Add chase cleanup and marker return
    dd4e4218 Add chase tier selection and uniform swap
    a14aad04 Add chase station marker and blip
    e83756e5 Add chase mission state machine skeleton
    ca60b70b Add street idle, chauffeur, ride style and passenger fixes
    6d5f67da Add adrenaline, character selection and passenger riding mods
    bd9cbc5e Add player-animation, aiming and control-surface mods

reVC is MIT with a proof-of-usage condition (see LICENSE.md). That condition
also covers systems that read this repository, so the use is recorded in
upstream's PROOF_OF_USAGE.md.

Usage record for the build of this folder:

    System:   macOS arm64
    Operator: RaccoonPie-314
    Date:     2026-12-12T13:54:44Z
    Target:   https://github.com/mrxenginner/reVC
    Hash:     cba031929329789e0d0632bfd7fb016bcc305a42af46ccffeaf14a239b67d0f9

## Rebuilding

```
scripts/bootstrap.sh [dest]   # clone upstream, detach to a26fff4, apply vc-mods.patch
scripts/build.sh              # cmake, Release
scripts/install.sh            # drop the bundle into the game folder, re-sign
```

Game data is not here and can't be: it's Rockstar's. Bring your own licensed copy.
