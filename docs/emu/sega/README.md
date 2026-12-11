# Sega SG-1000, SC-3000 and Mark III (work in progress)

Japanese version: [README.ja.md](README.ja.md). The plan is [docs/PLAN.md](../../PLAN.md) (in Japanese). Done so far: stage 1, the machines and the TMS9918A; stage 2, the VDP of the Mark III; stage 3, the sound (PSG). Cartridges, loading and the window come in later stages.

## The machine

`INCLUDE emu/sega/sega.fs` loads the Z80 ([emu/z80](../z80/README.md)), the TMS9918A (`emu/sega/tms9918.fs`), mode 4 of the Mark III (`emu/sega/mode4.fs`), the PSG (`emu/sega/psg.fs`) and the machines into the vocabulary `SEGA`.

| Word | |
|---|---|
| `SG-1000`, `SC-3000`, `MARK-III` | Choose the machine of the next `MACHINE-START` |
| `CART` | 48 KiB at $0000-$BFFF; `CART-CLEAR` fills it with $FF |
| `MACHINE-START` | Power on with the cartridge in `CART` |
| `FRAME` | Run one picture: 262 lines of 228 T-states (59736) |
| `SAMPLES`, `SAMPLE#` | The sound of the picture: `SAMPLE#` samples of 16 bits, 48000 a second |
| `PIXELS` | The picture: 256 x 192 bytes. TMS9918A: colours 0-15 (0 black); Mark III: 6-bit colours, bits 5-4 blue, 3-2 green, 1-0 red |
| `PAD-A`, `PAD-B` | The pads as ports $DC and $DD read them, 0 when pressed |
| `KEYS-A`, `KEYS-B` | SC-3000 keyboard rows 0-6: port A, and port B bits 0-3 |
| `PAUSE` | The pause button: the NMI |
| `RESET-BUTTON` | The reset button of the Master System: -1 while pressed |

- Memory: the cartridge at $0000-$BFFF; RAM at $C000-$FFFF, 1 KiB on the SG-1000, 2 KiB on the SC-3000 and 8 KiB on the Mark III, repeated. The Sega mapper comes in stage 4.
- Ports, by A7 and A6: $00-$7F read $FF, and $40-$7F write the PSG. $80-$BF are the VDP: A0 low the data, high the control and the status. $C0-$FF: on the SG-1000, the pads ($DC, and $DD with bits 4-7 reading 1); on the SC-3000, the 8255. Its port C bits 0-2 choose the keyboard row; row 7 is the pads. Port B bits 4-7 read 0 1 1 1 from the top. A port is read or written 2 T-states into its I/O cycle.
- The 8255 works in mode 0. A control word with bit 7 set chooses the direction of each port and clears the output latches. A port that is an output reads its latch, and a half of port C that is an input reads 1s. The keyboard row is the latch of port C whatever its direction. At power on all ports are inputs.
- The Mark III is an export Master System, NTSC (SMS Power, "I/O port map", "Peripheral ports", "Reset button"). By A7, A6 and A0:
  - $00-$3F read $FF. Writes go to $3E (memory control: kept for stage 4) or $3F (I/O control).
  - $40-$7F read the V counter or the H counter, and write the PSG.
  - $80-$BF are the VDP. $C0-$FF read $DC or $DD and write nothing.
  - $DC is as on the SG-1000. $DD bits 0-3 are as on the SG-1000; bit 4 is the reset button, bit 5 reads 1, and bits 6 and 7 are the TH pins of pads 1 and 2.
  - $3F bits 0-3 make TR and TH of pad 1 and TR and TH of pad 2 inputs (1) or outputs; bits 4-7 are the levels of the outputs, in the order TR 1, TH 1, TR 2, TH 2. A pin that is an output reads its level, and a TH that is an input reads 1. At power on $3F is $FF.
  - When a TH changes, $7F keeps the H counter of that moment (0 at power on).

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

## The VDP of the Mark III

From Charles MacDonald's "Sega Master System VDP documentation" (2002) and the SMS Power pages "VDP Registers", "Palette" and "Scanline counter". The chip is the 315-5124 of the Mark III and the first Master System: 192 lines only.

- Modes: R0 bit 2 (M4) without R1 bit 4 is mode 4. With R1 bit 4 it is the "invalid text mode" (the table of section 6), drawn as the text mode in fixed colours. Without M4 the old modes are drawn as on the TMS9918A, in fixed colours (the table of the "Palette" page).
- Colour RAM: 32 colours of 6 bits, written with code 3. 0-15 are the background palette and 16-31 the sprite palette.
- Control port: the second byte always sets the address and the code. Code 0 reads ahead, code 2 writes a register (0-10), code 3 makes data writes go to the colour RAM. A data write also goes to the read-ahead byte.
- Background: 32 x 28 tiles of 8 x 8 dots in 4 bit planes. Each name has 9 bits of pattern, flips, the palette and the "in front of the sprites" bit.
  - R8 moves the picture right, and the first R8 AND 7 dots of a line show the backdrop. R0 bit 6 keeps lines 0-15 from moving sideways.
  - R9 moves it up and wraps at 224. Line 0 takes R9, so a change in the middle of a picture shows in the next one. R0 bit 7 keeps the columns drawn 24-31 from moving up.
  - R0 bit 5 shows the backdrop in dots 0-7. The backdrop is colour 16 + R7.
  - R2 bit 0 clear takes bit 4 of the row as 0, as on the 315-5124.
- Sprites: 64, at most 8 on a line. A 9th sets status bit 6. Y = 208 ends the list, and Y + 1 is the first line.
  - Sizes 8 x 8 and 8 x 16, and twice as large. On the 315-5124 only the first 4 on a line are wider; all of them are taller.
  - R0 bit 3 moves them 8 dots left. They do not wrap at the sides.
  - The first sprite on the line is in front. Two opaque dots at the same place on the screen set status bit 5.
  - R5 bit 0 clear takes the X and the pattern from SA + 2n.
- Interrupts:
  - The frame flag (status bit 7) is set at line 193 ($C1).
  - Lines 0-192 count the line counter down. From 0 it becomes R10 and the line interrupt is pending. Lines 193-261 load it with R10.
  - Reading the status clears bits 7-5 and the pending line interrupt.
  - INT is active while (bit 7 and R1 bit 5) or (pending and R0 bit 4).
- Counters: $7E gives the line, 0-218 and then 213-255. $7F gives what was kept when TH changed: dot / 2 from the first dot of the screen, $00-$93 and then $E9-$FF.
- Times: as on the TMS9918A, every event of line L happens at T-state 228 x L + 32. That covers the drawing with the registers of that moment, the line counter and the frame flag. The document gives no times inside a line.
- Chosen where the documents say nothing, or do not agree:
  - The times above.
  - The frame flag at line 193: the table of section 12 gives $C1, section 4 "the first line after" the screen.
  - The order of the H counter: the document's table does not fit 342 dots.
  - Status bits 0-4 are left as they are; the document says they read garbage.
  - Collisions count only dots on the screen, including those under the left column blank.
  - Reads of $00-$3F give $FF, though the document calls them open bus.
  - A TR set as an output reads its level.
- Not done: the colours from CRAM, repeated tiles and scroll of the invalid text mode; the masks of R3, R4 and R6 bits 0-1; 224 and 240 lines; sprite #0 in the dots left by R8; the zoom of the later chips.

## The PSG

The SN76489 of the SG-1000 and the SC-3000, and the one in the VDP of the Mark III. From Maxim's "SN76489" (SMS Power).

- Writes: a byte with bit 7 set chooses the register (channel, volume or tone) and sets its low 4 bits. A byte with bit 7 clear sets the high 6 bits of a tone, or the low bits of a volume or of the noise. A tone changes at once. Writing the noise register starts the shift register again.
- One step every 16 T-states. A counter goes down when it is not 0. When it then is 0, it is loaded again and the output bit of its channel turns over.
  - Tones are 10 bits, and a tone of 0 or 1 gives a steady 1.
  - The noise is loaded with $10, $20, $40 or tone 2. When its bit goes from 0 to 1 the shift register moves.
  - The input bit of the shift register is its bit 0 ("periodic" noise) or the parity of the taps (white noise).
  - SG-1000 and SC-3000: 15 bits, taps $0003. Mark III: 16 bits, taps $0009.
- Volume: 2 dB a step, from the table of the page. 15 is silence.
- Chosen here, where the page leaves it open:
  - At power on the tones and the noise are 0 and the volumes 15. The page says this of the Sega VDP; it says the discrete chip may start at random.
  - A tone gives plus or minus its level (the page suggests -0.5/+0.5). The noise gives twice its level, or 0.
  - The steps are at T-states 16, 32, 48, ... from power on, and a write comes after the steps at its T-state or before. Sample n is the mean of the steps whose T-state x 48000 / 3579545 is n, divided by 8: -12288 to 20479.
- Not done: the slow fall of the output of a real chip (the page's "imperfect SN76489"), the Game Gear stereo.

## Tests

From the repository root, with `sigma` of ForthSigma 0.15.1 or later:

- `python3 emu/sega/tests/test_model.py FOLDER` checks the Z80 of the model against SingleStepTests/z80 (MIT License, `ebe1875`; not part of this repository): 269 instructions, 269,000 cases, 0 different.
- `python3 emu/sega/tests/compare_sega.py SIGMA [programs] [seed] [pictures]` runs programs made at random in the Forth machine and in `sega_model.py`. The model is written apart and works dot by dot. After each picture the script compares every dot, every value IN read, every sound sample, the registers and the T-state, the state of the PSG, and the state of the VDP and the 8255: the address, latch, read-ahead byte, code, status, time of F, line counter and its pending interrupt, the R9 taken, ports $3E and $3F, the kept H counter, and the latches and directions of the 8255. At the end it compares the RAM, the VRAM, the VDP registers and the colour RAM.
  - A third of the programs run on each machine.
  - On the SG-1000 and the SC-3000 the programs use all modes and sprite sizes, and the fifth sprite and collisions. They read the status and wait for F, use the read-ahead buffer and half pairs, read the pads, the keyboard and the 8255, and use HALT, IM 1 and the pause button.
  - On all three machines they write the PSG: tones (also 0 and 1), volumes, the noise in all its modes, and data bytes.
  - On the Mark III they use mode 4 (and now and then the old modes) and the colour RAM. They set registers 0-10: scroll, the locks, the left column and the line counter. They write sprite tables of 64, and use the line and the frame interrupt, the V and H counters, port $3F with its TH and TR pins, port $3E, the pads and the reset button.
  - Seeds 1 to 3 with 400 programs of 8 pictures, and seed 7 with 48 programs of 40 pictures: 0 different. In 1,146 of the 1,248 programs the CPU went round the whole program more than once; the rest still wait in a loop at the end (for F with the interrupt reading it, for example).
  - 82 errors put in on purpose were all found: 25 in stage 1, 41 in stage 2 and 16 in stage 3. With 192 programs of 8 pictures 79 were found; the other 3 with 400. Two errors of stage 3 had at first been written so that they changed nothing, and were written again.
- Speed, i7 without a window, with the sound: about 4.7 ms a picture in Graphics II and 8.2 ms in mode 4 with sprites (a real picture is 16.7 ms). The PSG alone takes about 1.9 ms.
- Seed 9 with 24 programs of 130 pictures (over 2 seconds, past the point where the count of samples is brought back each second): 0 different.
- Stage 3: a codex review found one point, fixed: after about 621 days the time of the next sample overflowed 64 bits. The count now goes back by 48000 each second.
- Stage 2: a codex review found two points. The order of the bits of $3F in the docs was wrong, and is fixed. It also said that M1 does not change mode 4 on the 315-5124; the table of section 6 says it does ("Invalid text mode" in the SMS VDP column), so that is kept.
- Stage 1: a codex review found five points, all fixed (and a second review two more in the tests: a half pair could still keep the interrupt off before HALT, and the first byte of a pending pair was not compared): a write by the last instruction of a picture showed in line 0 of the next one; the 8255 had no directions; some programs stopped in HALT for good; the state of the VDP and the 8255 was not compared; the docs left out that the sprite number is kept while 5S is set.
