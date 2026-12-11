# SG-1000M3emu

An emulator of the Sega SG-1000, SC-3000 and Mark III / Master System, written in Forth for [FORTH/Sigma](https://github.com/fukuyori/ForthSigma) (0.15.1 or later, the full version). Work in progress: the plan is [docs/PLAN.md](docs/PLAN.md) (in Japanese).

The Z80 CPU in `emu/z80` comes from ForthSigma (`90aa028`); see [docs/emu/z80](docs/emu/z80/README.md). Run from the repository root:

```
sigma emu/z80/tests/run.fs
```

No games and no BIOS are included. MIT License.
