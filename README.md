# SG-1000M3emu

An emulator of the Sega SG-1000, SC-3000 and Mark III / Master System, written in Forth for [FORTH/Sigma](https://github.com/fukuyori/ForthSigma) (0.15.1 or later, the full version). Work in progress: the plan is [docs/PLAN.md](docs/PLAN.md) (in Japanese).

To play a game (`.sg`, `.sc`, `.sms`, or a `.zip` with one), from the repository root:

```
sigma emu/sega/play.fs game.sms
```

Keys and the rest: [docs/emu/sega](docs/emu/sega/README.md).

Compatibility extensions: [plan](docs/MASTER_SYSTEM_PLAN.md) and [experimental VDP validation](docs/MASTER_SYSTEM_STAGE3.md) (Japanese). Existing command-line configurations remain unchanged; new real-machine presets are still reserved.

The Z80 CPU in `emu/z80` comes from ForthSigma (`90aa028`); see [docs/emu/z80](docs/emu/z80/README.md). Run from the repository root:

```
sigma emu/z80/tests/run.fs
```

No games and no BIOS are included. MIT License.
