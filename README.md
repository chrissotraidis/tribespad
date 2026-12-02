# TribesPad

<p align="center">
  <img src="port/apple/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png" width="128" height="128" alt="TribesPad app icon">
</p>

<p align="center">
  <a href="https://github.com/chrissotraidis/tribespad/releases/latest"><img alt="Release 0.3.1" src="https://img.shields.io/badge/release-0.3.1-FF9F0A"></a>
  <img alt="iPad, iPhone and Apple Silicon Mac" src="https://img.shields.io/badge/platform-iPad%20%7C%20iPhone%20%7C%20Mac-0A84FF?logo=apple">
  <img alt="Metal renderer through ANGLE" src="https://img.shields.io/badge/renderer-Metal%20(ANGLE)-5E5CE6">
  <img alt="Ahead-of-time translation" src="https://img.shields.io/badge/x86-ahead--of--time%20translation-FF9F0A">
  <img alt="Early release" src="https://img.shields.io/badge/status-early%20release-FFD60A">
  <img alt="TribesNEXT" src="https://img.shields.io/badge/client-TribesNEXT%20%2B%20QoL-2EC4C9">
  <img alt="Game data not included" src="https://img.shields.io/badge/game%20data-not%20included-FF453A">
  <a href="https://github.com/chrissotraidis/padmint"><img alt="Build TribesPad with PadMint" src="https://img.shields.io/badge/PadMint-build%20your%20own-3EB489"></a>
  <a href="https://discord.gg/xwHfUD2bxW"><img alt="Join the community on Discord" src="https://img.shields.io/badge/Discord-Join%20the%20community-5865F2?logo=discord&amp;logoColor=white"></a>
</p>

**The original Starsiege: Tribes, Tribes 2 and Tribes: Vengeance on iPad, iPhone and Mac, translated ahead of time from x86 to native ARM64.**
Jetpacks, skiing and capture the flag, rendered through Metal. On iPhone and
iPad TribesPad adds an analog touch layout, gamepad mapping and a small
TribesPad menu for settings. On Mac it runs as a normal app with mouse and
keyboard, on the same Metal renderer. It opens to a picker with all three games
and how many people are playing each right now.

TribesPad runs the **original Tribes 2 executable and the TribesNEXT / QoL
client**, **Starsiege: Tribes** (1998) version 1.41, the one the community
plays online, and **Tribes: Vengeance** (2004), Irrational Games' Unreal Engine 2
sequel, with its campaign, online play on the community's OpenSpy servers and
bot matches on the community's TRIBESai maps.
It does not run a CPU emulator and is not a remake: the game's x86 code is
translated ahead of time into native ARM64, and TribesPad supplies the Windows,
OpenGL, audio, input and networking services the game expects. The original
menus, maps, weapons, physics, bots and scripts are all the game's own. See
[how TribesPad works](docs/ARCHITECTURE.md).

Tribes 2 never had a released Mac version: a Mac port was announced and then
put on hold before the 2001 Windows launch, and only Loki's Linux port shipped.
As far as we know, TribesPad is the first native Tribes 2 for Mac, iPhone and
iPad.

> [!IMPORTANT]
> **TribesPad is an early release.** One command (or PadMint's **Build** button) downloads the
> free official Tribes 2 and TribesNEXT files, the community's Starsiege: Tribes 1.41 installer
> and the community's free Revengeance release of Tribes: Vengeance, and builds your own copy
> for iPhone, iPad and Mac. On a real iPad and iPhone it signs in to TribesNEXT and joins online
> matches with touch or a controller. Expect rough edges: some crashes are still being
> found in online play, and every fix so far came from a session log.

## Get TribesPad

TribesPad never ships the games. You build your own copy: the build downloads the free
official Tribes 2 and TribesNEXT files, PlayT1's Starsiege: Tribes installer and the
Revengeance release of Tribes: Vengeance, checks them by SHA-256, and turns them into one
app on your Mac (add `--games tribes2` to build Tribes 2 alone). It needs a Mac with Apple
Silicon and about an hour the first time (clean PadMint builds took 51 minutes for iPhone and
iPad and 69 for the Mac). With all three games, allow **40 GiB (about 43 GB) of free build
space** for iPhone and iPad, or **60 GiB (about 64 GB)** for the Mac, after installing Xcode
and the tools below. With `--games tribes2,starsiege`, 20 GiB (about 22 GB) is enough. Xcode and the build tools
need their own space, so keep more free if you retain builds for multiple targets or versions.
See the [measurement record](docs/validation/build-disk-space.md).

### Mac

1. Install **Xcode** from the App Store and open it once.
2. Install [Homebrew](https://brew.sh), then run:
   ```sh
   brew install llvm@20 cmake ninja sevenzip zstd innoextract unar
   ```
   `innoextract` unpacks Tribes: Vengeance and `unar` the community's TRIBESai bot maps.
3. Build:
   - **With [PadMint](https://github.com/chrissotraidis/padmint) (0.5.13 or newer):** choose TribesPad and press **Build**.
   - **Or in Terminal:**
     ```sh
     git clone https://github.com/chrissotraidis/tribespad.git
     cd tribespad
     scripts/build-tribespad.sh --platform macos
     ```
4. Double-click `build/output/TribesPad-mac.zip` in Finder, drag **TribesPad** to Applications
   and open it. With all three games the zip is about 4.9 GB, which the `unzip` command can't
   read. In Terminal use `ditto -x -k TribesPad-mac.zip .` instead.

No Apple account is needed for the Mac.

### iPhone and iPad (experimental)

1. Do steps 1–2 above, then build with PadMint, or in the `tribespad` folder in Terminal:
   ```sh
   scripts/build-tribespad.sh
   ```
   No Mac? Build it on GitHub's free Mac from Windows, Linux or any computer with a web
   browser: follow [PadMint's steps](https://github.com/chrissotraidis/padmint#no-mac-build-on-githubs-mac).
   Tribes 2 and Starsiege: Tribes are checked there. Tribes: Vengeance is not yet confirmed on
   GitHub's Mac, and if it doesn't fit, the app keeps the other two.
2. Install `build/output/TribesPad.ipa` with [Sideloadly](https://sideloadly.io) or
   your usual signing tool. The IPA contains the game, so keep it to yourself.

TribesPad runs without Apple's *Extended Virtual Addressing* permission. It was tested with a
paid Apple Developer account. A free Apple ID should work (apps then expire after seven days)
but has not been tried. The app is about 1 GB with the game data, and Tribes: Vengeance is an
optional 3.1 GB download inside the app when you pick it.

### First launch

Accept the license, create a warrior, then choose **LAN GAME → HOST → START GAME** for a
match against bots. On iPhone and iPad, tap the controller button to show touch controls.
In Tribes: Vengeance, choose **MULTIPLAYER → HOST**, Capture the Flag and **FortBots**, then
**START SERVER**: both teams' bots switch on a few seconds after you are in. The
[player guide](docs/PLAYER-GUIDE.md) covers touch controls, the ··· menu, controllers, bots,
online servers, keyboards and skins.

## Current status

TribesPad 0.3.1 is the current release. It fixes the game's size in Split View, Stage Manager
and on other displays such as a TV, and makes **Auto-hide Touch Controls with Controller** and
**Show Touch Controls** apply at once. These fixes have not been tried on an external display or
with a physical controller yet
([release notes](https://github.com/chrissotraidis/tribespad/releases/latest)).

- **Tribes 2:** tested on a 12.9-inch iPad Pro (6th generation) and an iPhone 14 on iOS 27:
  TribesNEXT sign-in, the internet server list, joining Classic CTF servers and playing with
  touch and an Xbox controller. A 30-minute offline session ran without a crash.
- **Starsiege: Tribes:** bot matches offline and community servers online, played on iPad.
- **Tribes: Vengeance:** the campaign, online play through OpenSpy and bot matches on four
  TRIBESai maps, played on a 12.9-inch iPad Pro with an Xbox controller. The Mac app runs it too.
- **Performance:** on a 12.9-inch iPad Pro (M2), online at maximum detail, Tribes 2 menus run at
  74–104 FPS and matches at about 22–31 FPS. **··· → Graphics → Balanced** (or **Fast**) and a
  lower **Settings → Render Scale** go faster ([performance notes](docs/PERFORMANCE.md)).

Known issues include crashes in online play (attach your session log), lag on busy maps, and
Vengeance bots only on the four TRIBESai maps. See [status, known issues and roadmap](docs/STATUS.md).

## Frequently asked questions

<details>
<summary><strong>Is this an emulator or streaming?</strong></summary>

Neither. The x86 game and DLLs are translated ahead of time into native ARM64 code. Memory
permissions are enforced by the CPU's page protections, and any access that breaks them stops
the game. TribesPad contains no Tribes 2 source code, original or reconstructed. See
[how TribesPad works](docs/ARCHITECTURE.md).

</details>

<details>
<summary><strong>Is there a download, or do I have to build it?</strong></summary>

You build your own copy on an Apple Silicon Mac, with [PadMint](https://github.com/chrissotraidis/padmint)
or one command (see [Get TribesPad](#get-tribespad)). TribesPad never ships the games: the build
downloads the free official installers and community releases and checks them by SHA-256.

</details>

<details>
<summary><strong>Is the game included?</strong></summary>

No. No Tribes 2, TribesNEXT, Starsiege: Tribes or Tribes: Vengeance files, and nothing from the
TRIBESai bot mod, are stored in this repository or published by it. That a game is free to
download does not grant the right to redistribute it. See [game data](docs/ARCHITECTURE.md#game-data).

</details>

<details>
<summary><strong>Does it run on iPhone? How much space does it need?</strong></summary>

Yes, on iPhone and iPad. The app is about 1 GB with Starsiege and Tribes 2. Tribes: Vengeance is
an optional 3.1 GB download inside the app: it needs about 15 GB free while it installs and keeps
11 GB, so a newer device with plenty of free space works best. On the Mac, the build needs about
40 GiB free for iPhone and iPad or 60 GiB for the Mac.

</details>

<details>
<summary><strong>Can I play online?</strong></summary>

Yes. Tribes 2 joins TribesNEXT servers, Starsiege: Tribes the community's tribes1.co masters, and
Tribes: Vengeance the community's OpenSpy servers. Most Tribes 2 servers are empty outside North
American evenings, and **··· → Play Online** shows who is playing now and the regular game nights
in your time zone. See [online servers](docs/PLAYER-GUIDE.md#online-servers).

</details>

<details>
<summary><strong>How do I get bots in Tribes: Vengeance?</strong></summary>

There is no spawn menu: the bots start by themselves. Choose **MULTIPLAYER → HOST**, set the game
type to **Capture the Flag**, pick one of the four bot maps (**FortBots**, **EmeraldBots**,
**Tropics** or **Feigned Beliefs Bots**) and press **START SERVER**. A few seconds after you are
in, TribesPad puts you on a team and both teams' bots switch on. Set difficulty and size in
**··· → Options → Bots** (the Mac: **Game → Bots**). If no bots appear, follow the
[checklist](docs/PLAYER-GUIDE.md#faq).

</details>

<details>
<summary><strong>Do Tribes 2 and Starsiege: Tribes have bots?</strong></summary>

Yes, in their own screens. Tribes 2's **HOST** screen has Bots, a count and a difficulty range,
on any map. In Starsiege: Tribes, host a game, then **Tab → Options → Bots…** adds two or four at
a time and sets Easy, Normal or Hard.

</details>

<details>
<summary><strong>Where are the other answers?</strong></summary>

The [player guide FAQ](docs/PLAYER-GUIDE.md#faq) covers bot difficulty, slower Full bot games,
missing bot maps and whether this approach could run the 1999 Starsiege mech game.

</details>

## Report a problem

[Open an issue](https://github.com/chrissotraidis/tribespad/issues) with your device, the game,
the map or screen and the steps that led to it. Attach the session log from TribesPad's app data
(`Library/Logs/TribesPad.log`, with the previous session's log beside it). Every crash fixed so
far came from one.

Never attach game files, the IPA or Mac app you built (they contain the game), or signing
material.

## Build and contribute

The same script PadMint runs builds every target from a checkout:

```sh
scripts/build-tribespad.sh                    # iPhone and iPad IPA
scripts/build-tribespad.sh --platform macos   # Mac app
```

Downloads stay in the ignored `ref/` folder and build work in `generated/`. The
[reproducible build](docs/REPRODUCIBLE-BUILD.md) explains how the build recreates the tested
translated code from the official downloads.

[Development guide](docs/DEVELOPMENT.md) · [Handoff](docs/HANDOFF.md) ·
[Documentation index](docs/README.md) · [Status and roadmap](docs/STATUS.md)

## Community and support

[Join the Discord](https://discord.gg/xwHfUD2bxW) for help and news. It is one community for
TribesPad and its sibling projects, such as KartPad, BlueWake and SunPad. Ask about setup,
building with PadMint and installing, share how it runs on your device, and hear about new
releases first.

## License

TribesPad's own code is released under the [MIT License](LICENSE). Tribes 2, TribesNEXT,
Starsiege: Tribes, Tribes: Vengeance, TRIBESai and their files belong to their owners and are
not covered by it. This repository contains none of them. The translation patches in
`patches/translation` apply only to your own lift of the official downloads.

Tribes 2 was developed by Dynamix and published by Sierra. Thanks to the
[TribesNEXT](https://www.tribesnext.com) community, which keeps the game and its
servers alive. Starsiege: Tribes was developed by Dynamix. Thanks to
[PlayT1](https://playt1.com) and the Tribes 1 community. Tribes: Vengeance was developed by
Irrational Games and published by Vivendi Universal Games. Thanks to
[tribesrevengeance.net](https://tribesrevengeance.net/) for the free Revengeance release,
[OpenSpy](https://openspy.net) for its servers, and airfranse for the TRIBESai bot mod.
Touch control design follows HaloPad /
[ProjectReach](https://github.com/chrissotraidis/projectreach) and SunPad.

## Legal

TribesPad is an unofficial fan project and is not affiliated with or endorsed by
the owners of the Tribes games. Report problems in [issues](https://github.com/chrissotraidis/tribespad/issues).
