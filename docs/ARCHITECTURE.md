# How TribesPad works

How TribesPad turns the original games into native Apple apps, and how it handles game data.

## Recompiled, not decompiled

TribesPad contains no Tribes 2 source code, original or reconstructed. It works
from the game's shipped Windows machine code:

1. **Input.** The original x86 binaries: `Tribes2.exe`, the TribesNEXT/QoL client
   DLL and the Miles audio DLL and codec plugins.
2. **Lift.** Each x86 code block is converted into compiler intermediate code
   (LLVM IR), one function per original block, keeping the game's exact 32-bit
   memory layout.
3. **Compile.** That code is compiled ahead of time to native ARM64 and linked
   with the TribesPad runtime. Nothing is interpreted or just-in-time compiled
   while you play.

Around the translated game, TribesPad supplies what Windows and the PC used to:
the Windows API functions the game calls (files, threads, timers, memory,
sockets), OpenGL through GL4ES and ANGLE to Metal, exact x87 floating point,
DirectInput through SDL3, and Miles audio through OpenAL. The QoL client patches
the engine's code while it runs; each of those patches was captured and
translated in advance, so code written at run time is never executed.

This differs from decompilation ports, which rebuild readable C source and
then modify it. TribesPad keeps the original program's behavior instruction for
instruction, which keeps it faithful to the original and compatible with TribesNEXT
servers.

## How it works

```mermaid
flowchart LR
  A[Tribes2.exe + TribesNEXT/QoL DLLs<br/>original x86] -->|ahead-of-time translation| B[Native ARM64 code<br/>32-bit guest address space]
  B --> C[Checked memory<br/>CPU page protections]
  B --> D[Windows services<br/>files, threads, timers, Winsock]
  B --> E[OpenGL 1.x → GL4ES → ANGLE → Metal]
  B --> F[Miles audio → OpenAL]
  B --> G[DirectInput → SDL3<br/>touch, gamepad, keyboard]
```

- **Memory checks the CPU enforces.** The game's 32-bit address space keeps exact 4 KiB
  Windows page permissions. Pages are protected in hardware, mixed pages are checked in a
  fault handler, and any violation stops the game.
- **Original rendering.** The game's fixed-function OpenGL runs through GL4ES and ANGLE
  on Metal, with streaming paths added for draws and texture uploads.

## Game data

No Tribes 2, TribesNEXT, Starsiege: Tribes or Tribes: Vengeance files, and nothing from the
TRIBESai bot mod, are stored in this repository or published by it. The
build keeps the downloads in the ignored `ref/` folder and its own work in `generated/`.
The accepted files are listed by SHA-256 in [inputs-manifest.json](../inputs-manifest.json)
and [config/game-inputs.json](../config/game-inputs.json), Starsiege's in
[config/starsiege/inputs.json](../config/starsiege/inputs.json) and Vengeance's in
[config/vengeance/inputs.json](../config/vengeance/inputs.json). That a game is free to
download does not grant the right to redistribute it.

To recreate the exact translated code the engine was tested with, the build lifts your
downloaded binaries with the pinned recompiler and then applies small binary differences
from [patches/translation](../patches/translation) (about 3.5 MB, recorded in
[config/translation-patches.json](../config/translation-patches.json)). Each result is
checked by SHA-256. The patches are useless without your own lift of the official files.
How this works, stage by stage, is in [Reproducible build](REPRODUCIBLE-BUILD.md).
