# TribesPad status

The detailed status, known issues and roadmap. The current release and a summary are in the
[README](../README.md#current-status).

## Release hold: TV/HDMI retest

TV and HDMI changes merged on `main` after `v0.3.1` are intentionally held from a public GitHub Release until verified by hand on a physical TV with a controller. TV display and audio behavior often needs iterative hardware fixes, so `v0.3.1` stays the latest public release until that check passes.

Merged PRs on `main` waiting on the next release:

- [#47](https://github.com/chrissotraidis/tribespad/pull/47): Show TribesPad correctly on an iPad TV (extended display).
- [#50](https://github.com/chrissotraidis/tribespad/pull/50): Fix Starsiege controller input ownership, fallback, and focus handling.
- [#51](https://github.com/chrissotraidis/tribespad/pull/51): Fix Mac UI Scale crash, Starsiege server-join crash, and missing Tribes 2 Mac log.

## To do: week of 7 December 2026

1. **TV retest (Chris).** 0.3.2 (8) with [#47](https://github.com/chrissotraidis/tribespad/pull/47) (the Tribes 2 crash on Play, TV display) is on Chris's iPad.
2. **Mac fullscreen ([#46](https://github.com/chrissotraidis/tribespad/pull/46), Mr-NET247).** The PR's Mac app builds and is signed. Try the fullscreen switch and the Vengeance resolution menu by hand, then merge.
3. **Open bug.** Starsiege stopping controller input has its fix merged in [#50](https://github.com/chrissotraidis/tribespad/pull/50) (releases quick-chat controller ownership on menu/leave-match/resign/detach/disconnect, fixes `GCController.current` fallback when its `extendedGamepad` is nil, sets main `handlerQueue` and clears handlers on detach, releases controller state on `SDL_EVENT_WINDOW_FOCUS_LOST`, and adds `GCEventInteraction` on iOS 18+ so UIKit focus cannot steal gamepad input); needs a physical iPad/TV retest.

## Status in detail

| Question | Answer |
|---|---|
| Is this an emulator or streaming? | Neither. The x86 game and DLLs are translated ahead of time into native ARM64 code. Memory permissions are enforced by the CPU's page protections, and any access that breaks them stops the game. |
| Can I play it today? | **Yes, if you build it.** [One command](../README.md#get-tribespad) builds an iPhone/iPad IPA or a Mac app from the official downloads. There is no prebuilt download. |
| Does it work on a real iPad or iPhone? | **Yes, early.** Tested on a 12.9-inch iPad Pro (6th generation) and an iPhone 14 on iOS 27: TribesNEXT sign-in, the internet server list, joining Classic CTF servers and playing with touch and an Xbox controller. |
| What has been played? | Offline Katabatic CTF with two bots: spawning, movement, aiming, firing, jets, skiing/jumping, weapon switching, grenades, inventory, an end-of-match map change, and a clean quit. A 30-minute session ran without a crash. |
| Does it match the original game? | In the one scenario measured so far, yes: a [reference trace](validation/reference-trace-katabatic.json) of the same Katabatic flight is bit-identical to the original Windows game in the air and differs by about 1 cm after landing, where the QoL collision patch applies (the Windows reference ran without QoL). |
| Online play? | **Yes.** TribesPad opens to the TribesNEXT login, remembers your password if you ask it to, and joins community servers. Most servers are empty outside North American evenings; see [Online servers](PLAYER-GUIDE.md#online-servers). |
| Controllers? | One Xbox, PlayStation or MFi extended gamepad maps to the original bindings, played on iPad with an Xbox controller. |
| Starsiege: Tribes? | **Yes.** Version 1.41 from the game picker: bot matches offline and community servers online, with the same touch, controller and ··· menu as Tribes 2. Played on iPad; Mac and the iPhone Simulator reach the menus and matches. See [Starsiege: Tribes](PLAYER-GUIDE.md#starsiege-tribes). |
| Tribes: Vengeance? | **Yes.** The campaign, online play through OpenSpy, and bot matches on four TRIBESai maps with Easy, Normal and Hard bots, with touch, a controller and the ··· menu. Played on a 12.9-inch iPad Pro with an Xbox controller; the Mac app runs it too. On iPhone and iPad it is an optional 3.1 GB download inside the app. See [Tribes: Vengeance](PLAYER-GUIDE.md#tribes-vengeance). |
| Is the game included? | **No.** Your build downloads the free official Tribes 2 installer, the TribesNEXT client, the Starsiege: Tribes installer and the Revengeance release, and checks them by SHA-256. See [Game data](ARCHITECTURE.md#game-data). |

### Performance

Performance went from unplayable to steady in the Simulator:

| Build | Offline Katabatic, iPad Air 11-inch (M4) Simulator |
|---|---|
| Software-checked memory (start) | 6–7 FPS, 221 s map load |
| Page-protection memory checks | ~20 FPS |
| + lighter GL checks, draw streaming, texture-upload ring, faster float paths | **~30 FPS** steady, worst frames 50–90 ms, ~70 s map load |

The steady 30 FPS is the vertical-sync pacing: with VSync off the same match runs
36–37 FPS. Details are in the [handoff](HANDOFF.md) and
[performance records](validation/ipad-hardware-permissions.json).

On a physical 12.9-inch iPad Pro (M2), online with maximum detail settings, menus run
at 74–104 FPS and matches at about 22–31 FPS. To go faster, try **··· → Graphics →
Balanced** (or **Fast**) and **Settings → Render Scale** below 100%. The
[performance notes](PERFORMANCE.md) explain the measurements and how to read the
FPS counter and session log.

## Known issues

- **Tribes: Vengeance terrain:** one terrain texture is reported not to tile correctly (it
  looks stretched); everything else on the maps draws as the original does.
- **Crashes in online play and Mac sessions.** Each crash so far was a Windows or OpenGL
  function the translated game had not reached before, or an unguarded NULL pointer in
  game/QoL code (such as `IFC22` `setUIScale` with legacy raster fonts and Starsiege
  datablock lookups while joining a server, both fixed for [#49](https://github.com/chrissotraidis/tribespad/issues/49)).
  TribesPad keeps a session log in its app data on iOS (`Library/Logs/TribesPad.log`,
  previous session beside it) and on macOS (`~/Library/Logs/TribesPad/TribesPad.log`,
  `Starsiege.log`, `Vengeance.log`, each with its `.previous.log` beside it); attach it
  to an issue. One mid-match Tribes 2 crash in [#49](https://github.com/chrissotraidis/tribespad/issues/49)
  (`Player::getVelocity` at `loc_5DA120`, guest `0x00300218`) had no Mac session log and
  remains open pending a log if it recurs. Every OpenGL 1.1 function the game loads is
  now either implemented or a logged no-op, so that family of crashes should be over.
- **Performance.** Online matches can lag on busy maps, and loading datablocks takes a
  while. High ping is usually distance: most servers are in North America.
- **Hosting.** HOST works for a local game with bots. Registering a hosted server on the
  internet list is new and lightly tested.
- **Not implemented:** clipboard paste with a hardware keyboard, joining by host name
  (the IP dialog), and deleting recorded demos stop the game.
- **Night maps are dark**, as in the original.
- **Starsiege: Tribes:** servers running mods (RPG and others) need the mods' own files,
  which the game cannot download; the game's IRC Chat points at Dynamix's closed server
  (the PlayT1 Discord is where players talk); a mission takes a few seconds to load.
- **Starsiege's download is slow from some places.** Its installer comes from PlayT1's host
  in New York; if it does not finish, the build completes with Tribes 2 alone and the picker
  says Starsiege is not in this build. Save `retro_141_installerv2.exe` from playt1.com
  into `ref/downloads` in the `tribespad` folder and build again; its SHA-256 is checked.
- **Tribes: Vengeance:** bots play only on the four TRIBESai maps (the game's other maps have no
  bot paths); every bot costs frames, so a Full bot game is slower than a Small one; opening the
  Escape menu in a match pauses for about a second; and the first visit to a new area can hitch
  briefly while its graphics load.

## Roadmap

- Fix crashes reported in session logs; measure frame rate and heat on iPad
- A server browser that sorts by human players, using the TribesNEXT server list
- Automatic map downloads for community map packs
- Touch layout editor
- Measure Mac performance
- Compare with the QoL client on Windows and add jet, weapon and bot scenarios to the reference trace
- Join TribesNEXT community servers
- Starsiege: mod packs, IRC chat, graphics presets and faster loading
  ([plan](STARSIEGE-TRIBES-PLAN.md), [validation](validation/starsiege-g2.md))
- Tribes: Vengeance: in PadMint's Build button, faster bot games and a measured clean build; Ascend after that
  ([plan](VENGEANCE-ASCEND-PLAN.md), [progress](validation/vengeance-progress.md))
- A headless dedicated server on a Mac, then Linux on ARM
  ([plan](DEDICATED-SERVER-PLAN.md))
- Raspberry Pi 5 / Linux on ARM, then Android, as personal builds
  ([plan](ANDROID-LINUX-PLAN.md))
