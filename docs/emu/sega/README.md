# Sega SG-1000 and SC-3000 (work in progress)

Japanese version: [README.ja.md](README.ja.md). The plan is [docs/PLAN.md](../../PLAN.md) (in Japanese). Done so far: stage 1, the machine and the TMS9918A. Sound, cartridges, loading and the window come in later stages.

## The machine

`INCLUDE emu/sega/sega.fs` loads the Z80 ([emu/z80](../z80/README.md)), the TMS9918A (`emu/sega/tms9918.fs`) and the machine into the vocabulary `SEGA`.

| Word | |
|---|---|
| `SG-1000`, `SC-3000` | Choose the machine of the next `MACHINE-START` |
| `CART` | 48 KiB at $0000-$BFFF; `CART-CLEAR` fills it with $FF |
| `MACHINE-START` | Power on with the cartridge in `CART` |
| `FRAME` | Run one picture: 262 lines of 228 T-states (59736) |
| `PIXELS` | The picture: 256 x 192 bytes, colours 0-15 (0 black) |
| `PAD-A`, `PAD-B` | The pads as ports $DC and $DD read them, 0 when pressed |
| `KEYS-A`, `KEYS-B` | SC-3000 keyboard rows 0-6: port A, and port B bits 0-3 |
| `PAUSE` | The pause button: the NMI |

- Memory: the cartridge at $0000-$BFFF; RAM at $C000-$FFFF, 1 KiB on the SG-1000 and 2 KiB on the SC-3000, repeated.
- Ports, by A7 and A6: $00-$7F read $FF, and $40-$7F write the PSG (not yet heard). $80-$BF are the VDP: A0 low the data, high the control and the status. $C0-$FF: on the SG-1000, the pads ($DC, and $DD with bits 4-7 reading 1); on the SC-3000, the 8255. Its port C bits 0-2 choose the keyboard row; row 7 is the pads. Port B bits 4-7 read 0 1 1 1 from the top. A port is read or written 2 T-states into its I/O cycle.
- The 8255 works in mode 0. A control word with bit 7 set chooses the direction of each port and clears the output latches. A port that is an output reads its latch, and a half of port C that is an input reads 1s. The keyboard row is the latch of port C whatever its direction. At power on all ports are inputs.

## The TMS9918A

From the TI data sheet (1982) and Sean Young's "TMS9918A" (SMS Power). Where the two differ, the data sheet wins: the left block of a multicolour byte is its high 4 bits.

- Modes: Graphics I, Graphics II, multicolour and text. M1 with M3 shows bars: 4 dots of the text colour, then 2 of the backdrop. M1 with M2 is text, and M2 with M3 is multicolour.
- Sprites: 32 of them, at most 4 on a line. Y = 208 ends the list. They come in sizes 8 and 16, magnified or not, with the early clock (32 dots left).
- Status:
  - F is set at the end of the last line of the screen.
  - 5S and the sprite number are set by a fifth sprite on a line, but only while F is 0.
  - A line without a fifth sprite sets the number only while 5S is 0: to the last sprite looked at, the first with Y = 208, or 31.
  - C is set when two of the shown sprites have a dot of their pattern at the same place. Transparent ones count, and so do dots off the screen at the sides.
  - A read clears F, 5S and C.
- The interrupt is active while F and R1 bit 5 are both set.
- Times: line L of the screen shows the VRAM and the registers as they are at T-state 228 x L + 32. The data sheet gives no times inside a line, so a change in the middle of a line shows from the next line. The 32 is more than the last instruction of a picture can run past its end, so what it writes shows in line 0 of the next picture.
- Not done:
  - the 4K setting of R1 bit 7;
  - external video;
  - the time a VRAM access takes (the CPU never waits).

## Tests

From the repository root, with `sigma` of ForthSigma 0.15.1 or later:

- `python3 emu/sega/tests/test_model.py FOLDER` checks the Z80 of the model against SingleStepTests/z80 (MIT License, `ebe1875`; not part of this repository): 269 instructions, 269,000 cases, 0 different.
- `python3 emu/sega/tests/compare_sega.py SIGMA [programs] [seed] [pictures]` runs programs made at random in the Forth machine and in `sega_model.py`. The model is written apart and works dot by dot. After each picture the script compares every dot, every value IN read, the registers and the T-state, and the state of the VDP and the 8255: the address, latch, read-ahead byte, status, time of F, latches and directions. At the end it compares the RAM, the VRAM and the VDP registers.
  - The programs use all modes and sprite sizes, and the fifth sprite and collisions. They read the status and wait for F, use the read-ahead buffer and half pairs, read the pads, the keyboard and the 8255, and use HALT, IM 1 and the pause button. Half of them run on the SC-3000.
  - Seeds 1 to 3 with 400 programs of 8 pictures, and seed 7 with 48 programs of 40 pictures: 0 different. In 1,148 of the 1,248 programs the CPU went round the whole program more than once; the rest still wait in a loop at the end (for F with the interrupt reading it, for example).
  - 25 errors put in on purpose were all found.
  - A codex review found five points, all fixed (and a second review two more in the tests: a half pair could still keep the interrupt off before HALT, and the first byte of a pending pair was not compared): a write by the last instruction of a picture showed in line 0 of the next one; the 8255 had no directions; some programs stopped in HALT for good; the state of the VDP and the 8255 was not compared; the docs left out that the sprite number is kept while 5S is set.
