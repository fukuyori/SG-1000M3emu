# SG-1000M3emu

An emulator of the Sega SG-1000, SC-3000 and Mark III / Master System, written in Forth for [FORTH/Sigma](https://github.com/fukuyori/ForthSigma) (0.15.1 or later, the full version). Work in progress: the plan is [docs/PLAN.md](docs/PLAN.md) (in Japanese).

The experimental [YM2413 core](docs/MASTER_SYSTEM_FM_CORE.md) is connected to FM ports and player audio in the explicit NTSC compatibility models `jp-fm-compat` and `mark3-fm-compat`. These use documented digital approximations, including audio gain and resampling; they are not verified physical-hardware presets. See the [adopted compatibility design](docs/MASTER_SYSTEM_COMPAT_DESIGN.md). The native Forth core has been compared with a pinned emu2413 reference using Sigma 0.15.5.

To play a game (`.sg`, `.sc`, `.sms`, or a `.zip` with one), from the repository root:

```
sigma emu/sega/play.fs game.sms
```

For the Japanese FM compatibility model: `sigma emu/sega/play.fs --model jp-fm-compat game.sms`. FM-free counterparts are `jp-compat` and `mark3-compat`.

For cartridges using the ordinary MSX/Zemina bank layout, select `--mapper msx`. The default mapper stays Sega; the MSX option is explicit and does not cover distinct multicart layouts. See the [MSX results](docs/MASTER_SYSTEM_MSX_RESULT.md).

Keys and the rest: [docs/emu/sega](docs/emu/sega/README.md).

Compatibility extensions: [plan](docs/MASTER_SYSTEM_PLAN.md) and [experimental VDP validation](docs/MASTER_SYSTEM_STAGE3.md) (Japanese). Existing command-line configurations remain unchanged; new real-machine presets are still reserved.

The Z80 CPU in `emu/z80` comes from ForthSigma (`90aa028`); see [docs/emu/z80](docs/emu/z80/README.md). Run from the repository root:

```
sigma emu/z80/tests/run.fs
```

No games and no BIOS are included. MIT License.
