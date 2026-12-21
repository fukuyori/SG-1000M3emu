# SG-1000M3emu

An emulator of the Sega SG-1000, SC-3000 and Mark III / Master System, written in Forth for [FORTH/Sigma](https://github.com/fukuyori/ForthSigma) (0.15.1 or later, the full version). Work in progress: the plan is [docs/PLAN.md](docs/PLAN.md) (in Japanese).

The experimental [YM2413 core](docs/MASTER_SYSTEM_FM_CORE.md) is connected to FM ports and player audio in the explicit NTSC compatibility models `jp-fm-compat` and `mark3-fm-compat`. These use documented digital approximations, including audio gain and resampling; they are not verified physical-hardware presets. See the [adopted compatibility design](docs/MASTER_SYSTEM_COMPAT_DESIGN.md). The latest [performance and PCM/state checks](docs/MASTER_SYSTEM_FM_PERFORMANCE.md) used 64-bit Sigma 0.15.6.

Current scope and outstanding limitations: [compatibility](docs/COMPATIBILITY.md). Test commands, prerequisites and dated results: [testing](docs/TESTING.md). Both pages are in Japanese. User manuals: [English](docs/emu/sega/README.md) / [日本語](docs/emu/sega/README.ja.md). On Windows, F10 slot selection needs the Sigma fix included in the tested 0.15.6 version.

To play a game (`.sg`, `.sc`, `.sms`, or a `.zip` with one), from the repository root:

```
sigma emu/sega/play.fs game.sms
```

For a raw `.bin` file, choose the machine explicitly, for example `sigma emu/sega/play.fs --sms --mapper codemasters --pal "game.bin"`. Choose the mapper and TV setting for the cartridge. This normal CLI configuration uses 192 lines; 224 lines require the internal late-VDP configuration described in the manual.

For the Japanese FM compatibility model: `sigma emu/sega/play.fs --model jp-fm-compat game.sms`. FM-free counterparts are `jp-compat` and `mark3-compat`.

For cartridges using the ordinary MSX/Zemina bank layout, select `--mapper msx`. The default mapper stays Sega; the MSX option is explicit and does not cover distinct multicart layouts. See the [MSX results](docs/MASTER_SYSTEM_MSX_RESULT.md).

Korean multicarts use separate options: `korean-188` for the tested 128 Hap, `korean-msx` for 75/125 in 1, `korean-32k` for 11 Hap, and `hicom` for the tested Hi-Com 3-in-1 A/E. SMS ROMs now support up to 2 MiB; SG/SC remain limited to 48 KiB. See the [multicart results](docs/MASTER_SYSTEM_MULTICART_RESULT.md) and [75-file audit and limits](docs/MASTER_SYSTEM_STAGE6_RESULT.md).

Keys and the rest: [docs/emu/sega](docs/emu/sega/README.md).

SG expansion cartridges are explicit: `--mapper sg-castle` for The Castle (Japan), or `--mapper sg-taiwan-a` for King's Valley (Taiwan). Both require an SG configuration and a 32 KiB ROM; the default SG layout stays unchanged. See the [adopted RAM compatibility policy](docs/SG_RAM_COMPAT.md), including the unverified physical decode of Castle's upper region.

Compatibility extensions: [plan](docs/MASTER_SYSTEM_PLAN.md) and [experimental VDP validation](docs/MASTER_SYSTEM_STAGE3.md) (Japanese). Existing command-line configurations remain unchanged; new real-machine presets are still reserved.

The Z80 CPU in `emu/z80` comes from ForthSigma (`90aa028`); see [docs/emu/z80](docs/emu/z80/README.md). Run from the repository root:

```
sigma emu/z80/tests/run.fs
```

Windows standalone and Inno Setup build scripts: [distribution instructions](docs/DISTRIBUTION.md) (Japanese). Signing uses `-Sign` and `CODESIGN_CERT`. Distribution is not currently planned.

No games and no BIOS are included. MIT License.
