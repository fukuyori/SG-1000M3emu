# Sega SG-1000, SC-3000 and Mark III (work in progress)

Japanese version: [README.ja.md](README.ja.md). The plan is [docs/PLAN.md](../../PLAN.md) (in Japanese). Done: stage 1, the machines and the TMS9918A; stage 2, the VDP of the Mark III; stage 3, the sound (PSG); stage 4, the cartridges and loading games; stage 5, playing in a window; stage 6, public tests, PAL, speed and these docs. After them: saving the state of the machine (F9, F12; its slots F10, F11).

For current support and limitations, see [compatibility](../../COMPATIBILITY.md). For test prerequisites and dated results, see [testing](../../TESTING.md); both pages are in Japanese. The FM optimisation was validated with 64-bit Sigma 0.15.6. Distinguish the initial-stage descriptions below from the later compatibility configurations.

## The machine

`INCLUDE emu/sega/sega.fs` loads the Z80 ([emu/z80](../z80/README.md)), the TMS9918A (`emu/sega/tms9918.fs`), mode 4 of the Mark III (`emu/sega/mode4.fs`), the PSG (`emu/sega/psg.fs`) and the machines into the vocabulary `SEGA`.

| Word | |
|---|---|
| `SG-1000`, `SC-3000`, `MARK-III` | Choose the machine of the next `MACHINE-START` |
| `CART`, `CART-SIZE` | The cartridge, up to 2 MiB; `CART-CLEAR` fills it with $FF |
| `LOAD-GAME` | ( c-addr u -- ) Load a game file and its save file (`emu/sega/cartridge.fs`); then `MACHINE-START` |
| `CHOOSE-KIND` | ( kind -- ) 0, 1 or 2 to choose the machine, -1 to go by the ending of the file |
| `CHOOSE-MODEL`, `CHOICES-RESET` | `0 CHOOSE-MODEL` selects the existing SMS-compatible configuration; 12–15 select the NTSC compatibility models below. `CHOICES-RESET` clears machine, model and mapper overrides |
| `CHOOSE-MAPPER` | ( mapper -- ) SMS mapper IDs 1–8, or SG expansion IDs 9/10. See `--mapper` below; `CHOICES-RESET` clears it |
| `SAVE-STORE` | Write the cartridge RAM to game.sav when it has changed |
| `STATE-SAVE`, `STATE-LOAD` | Save and restore the whole machine in the selected slot (`emu/sega/state.fs`): game.state for slot 0, game.state1–game.state9 for slots 1–9 |
| `MACHINE-START` | Power on with the cartridge in `CART` |
| `FRAME` | Run one picture: 262 lines of 228 T-states (59736); PAL 313 (71364) |
| `SAMPLES`, `SAMPLE#` | The sound of the picture: `SAMPLE#` samples of 16 bits, 48000 a second |
| `PIXELS` | Buffer for 256 x 240 bytes; the visible picture uses `PICTURE-BYTES`. TMS9918A: colours 0-15; SMS: 6-bit colours, bits 5-4 blue, 3-2 green, 1-0 red |
| `DISPLAY-LINES`, `PICTURE-BYTES` | Effective height and its byte count (height x 256). Public compatibility configurations use 192 lines |
| `PAD-A`, `PAD-B` | The pads as ports $DC and $DD read them, 0 when pressed |
| `KEYS-A`, `KEYS-B` | SC-3000 keyboard rows 0-6: port A, and port B bits 0-3 |
| `PAUSE` | The pause button: the NMI |
| `RESET-BUTTON` | The reset button of the Master System: -1 while pressed |

- Memory: the cartridge at $0000-$BFFF; RAM at $C000-$FFFF, 1 KiB on the SG-1000, 2 KiB on the SC-3000 and 8 KiB on the Mark III, repeated. Cartridges: see below.
- Ports, by A7 and A6: $00-$7F read $FF, and $40-$7F write the PSG. $80-$BF are the VDP: A0 low the data, high the control and the status. $C0-$FF: on the SG-1000, the pads ($DC, and $DD with bits 4-7 reading 1); on the SC-3000, the 8255. Its port C bits 0-2 choose the keyboard row; row 7 is the pads. Port B bits 4-7 read 0 1 1 1 from the top. A port is read or written 2 T-states into its I/O cycle.
- The 8255 works in mode 0. A control word with bit 7 set chooses the direction of each port and clears the output latches. A port that is an output reads its latch, and a half of port C that is an input reads 1s. The keyboard row is the latch of port C whatever its direction. At power on all ports are inputs.
- The existing SMS-compatible configuration (`--sms`, `--model compat`) uses export-SMS I/O (SMS Power, "I/O port map", "Peripheral ports", "Reset button"). The following describes this configuration; the Japanese and Mark III compatibility models are described below. By A7, A6 and A0:
  - $00-$3F read $FF. Writes go to $3E (the value is retained only in this legacy configuration) or $3F (I/O control).
  - $40-$7F read the V counter or the H counter, and write the PSG.
  - $80-$BF are the VDP. $C0-$FF read $DC or $DD and write nothing.
  - $DC is as on the SG-1000. $DD bits 0-3 are as on the SG-1000; bit 4 is the reset button, bit 5 reads 1, and bits 6 and 7 are the TH pins of pads 1 and 2.
  - $3F bits 0-3 make TR and TH of pad 1 and TR and TH of pad 2 inputs (1) or outputs; bits 4-7 are the levels of the outputs, in the order TR 1, TH 1, TR 2, TH 2. A pin that is an output reads its level, and a TH that is an input reads 1. At power on $3F is $FF.
  - When a TH goes from 0 to 1, $7F keeps the H counter of that moment (0 at power on). Only this edge (FluBBa's SMS VDP Test; at first both edges were taken).
- The SMS-family compatibility configurations set SP to $DFF0 for game entry, matching the US/European SMS BIOS v1.3 handoff. This is a synthetic startup policy; the Mark III has no BIOS. Japanese BIOS v2.1 follows a different call path and hands off with SP=$DFEB, as derived from its published instructions. Some European games call a subroutine before setting SP; starting with $FFFF would write the return address into mapper register $FFFD (Shadow Dancer, Ace of Aces). See the [version-specific comparison](../../MASTER_SYSTEM_BOOT_RESEARCH.md).
- PAL: `PAL?` (or `--pal`) makes any of the three machines a PAL one at the next power on: 313 lines of 228 T-states at 3546893 Hz, 50 pictures a second. In the legacy 192-line configuration, the screen, the frame flag and the line counter are as in NTSC; lines 193-312 load the line counter. The V counter goes 0-242, then 186-255.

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

## Cartridges and files

- `emu/sega/cartridge.fs` loads `.sg` (SG-1000), `.sc` (SC-3000) and `.sms` (Mark III) files, or a `.zip` with exactly one of them. Case is ignored, and the `._` files of macOS are left out. `CHOOSE-KIND` overrides the ending.
- A file whose size is 512 more than a multiple of 16 KiB starts with a header of 512 bytes from a copier; it is left out.
- At most 48 KiB on the SG-1000 and the SC-3000, and 2 MiB on the Mark III.
- SG-1000 and SC-3000 default to the legacy unbanked cartridge layout at $0000-$BFFF.
  - The legacy approximation gives cartridges of 32 KiB or less 16 KiB RAM at $8000-$BFFF. This default is preserved; it is not a cartridge-specific hardware specification.
  - BASIC Level III B (32 KiB of RAM) may need more than this.
- Explicit SG-only expansion layouts require exactly 32 KiB ROM: `sg-castle` places 8 KiB RAM at $8000-$9FFF; `sg-taiwan-a` at $2000-$3FFF. Both retain separate 1 KiB mirrored work RAM. Other cartridge addresses use a repeating 32 KiB ROM. Castle's $A000-$BFFF ROM mirror follows the pinned MAME compatibility policy, not a measured physical decode. Power-on clears the expansion RAM; CPU reset preserves it. Only `.state`, never `.sav`, persists it. See the [complete contract](../../SG_RAM_COMPAT.md).
- Mark III: the Sega mapper (SMS Power, "Mappers") is the default. Use `--mapper` to choose another mapper explicitly.
  - $FFFD-$FFFF choose the 16 KiB banks of slots 0-2; the first 1 KiB always stays the start of the cartridge. They are written to the RAM too.
  - $FFFC bits 1-0 add $18, $10 or $08 to the banks. The shift takes effect at the next write to any of $FFFD-$FFFF, and then on all three slots.
  - A bank past the end is taken modulo the next power of 2 (SMS Power), then modulo the number of banks (chosen here, for sizes that are not a power of 2).
  - $FFFC bit 3 puts 16 KiB of the 32 KiB of cartridge RAM in slot 2, and bit 2 chooses which.
  - At power on $FFFC-$FFFF are 0, 0, 1, 2, as on the 315-5235.
- Sega cartridge RAM is kept in game.sav beside the game, once the game has put it in slot 2. No header says whether a cartridge has a battery. A file of another size is not used and stays as it is, even one that appears while the game runs. A new file is written first and then renamed, as on the NES.
- A game that cannot be loaded (its file, its size, or its save) changes nothing: the game before goes on.
- No BIOS is run. The Mark III has none. SMS BIOS v1.3 leaves $3E at $C000 ($AB for a cartridge). It does not initialise all paging registers, but its checksum path for ROMs of 64 KiB or larger writes $FFFF without restoring it. The mapper defaults above therefore do not describe every post-BIOS state. BOOT0 clears RAM including $C000; BOOT3 clears RAM and then sets $C000 and $3E to $A8. Both use SP=$DFF0 and cleared video memory as a reproducible compatibility policy, rather than a complete BIOS handoff. See the [comparison and source references](../../MASTER_SYSTEM_BOOT_RESEARCH.md).
- Codemasters: `--mapper codemasters` switches all three 16 KiB slots, including the first 1 KiB. Initial banks are 0, 1, 0. Writes anywhere in a ROM slot select its bank. $FFFC-$FFFF are ordinary work RAM.
- `--mapper codemasters-ram` adds 8 KiB of RAM at $A000-$BFFF when bit 7 of the slot 1 register is set. $8000-$9FFF remains ROM. Disabling and enabling RAM retains its contents; F5 clears it to zero. Zero is an initialisation policy, not a measured hardware power-on value. The RAM is saved in `.state`; no `.sav` is read or written. This implements the circuit used by the GG version of Ernie Els Golf, not the Game Gear itself.
- Not done: Sega $FFFC bits 4 and 7 and additional mapper types outside the explicit list. Memory control is implemented in the documented compatibility models. There is no automatic mapper detection based on a filename or ROM size.

## The VDP of the Mark III

From Charles MacDonald's "Sega Master System VDP documentation" (2002) and the SMS Power pages "VDP Registers", "Palette" and "Scanline counter". This section describes the existing SMS-compatible 315-5124-style, 192-line configuration. Additional early/late VDP differences and 224/PAL-240 lines are described under "Experimental VDP configurations" below.

- Modes: R0 bit 2 (M4) without R1 bit 4 is mode 4. With R1 bit 4 it is the "invalid text mode" (the table of section 6), drawn as the text mode in fixed colours. Without M4 the old modes are drawn as on the TMS9918A, in fixed colours (the table of the "Palette" page).
- Colour RAM: 32 colours of 6 bits, written with code 3. 0-15 are the background palette and 16-31 the sprite palette.
- Control port: the second byte always sets the address and the code. Code 0 reads ahead, code 2 writes a register (0-10), code 3 makes data writes go to the colour RAM. A data write also goes to the read-ahead byte.
- Background: 32 x 28 tiles of 8 x 8 dots in 4 bit planes. Each name has 9 bits of pattern, flips, the palette and the "in front of the sprites" bit.
  - R8 moves the picture right, and the first R8 AND 7 dots of a line show the backdrop. R0 bit 6 keeps lines 0-15 from moving sideways.
  - R9 moves it up and wraps at 224. Line 0 takes R9, so a change in the middle of a picture shows in the next one. R0 bit 7 keeps the columns drawn 24-31 from moving up.
  - R0 bit 5 shows the backdrop in dots 0-7. The backdrop is colour 16 + R7.
  - R2 bit 0 clear takes bit 4 of the row as 0, as on the 315-5124.
- Sprites: 64, at most 8 on a line. A 9th sets status bit 6. Y = 208 ends the list, and Y + 1 is the first line. With the display off (R1 bit 6) the sprites of lines 0-191 are still looked at, and a 9th still sets bit 6 (below the screen it does not, as with the display on).
  - Sizes 8 x 8 and 8 x 16, and twice as large. On the 315-5124, of the N sprites on a line only the first N - 4 are wider (none when there are 4 or fewer); all of them are taller. SMS Test Suite tells the chip by this.
  - R0 bit 3 moves them 8 dots left. They do not wrap at the sides.
  - The first sprite on the line is in front. Two opaque dots at the same place on the screen set status bit 5.
  - In the lines below the screen (192 to the end) with the display on, the sprites are looked at for the line the V counter gives, and their collisions set bit 5 (FluBBa's SMS VDP Test: the Master System does this). They are not drawn, and a 9th does not set bit 6.
  - Bit 6 is set at the T-state of the event of its line. Bit 5 is set 24 T-states after it, and 2/3 of a T-state later for each dot from the left of the screen to the dot of the collision. A status read before that time does not see the bit and does not clear it; a read clears the collisions due by then, and a later one of the same line sets bit 5 again.
  - R5 bit 0 clear takes the X and the pattern from SA + 2n.
- Interrupts:
  - The frame flag (status bit 7) is set at line 193 ($C1).
  - Lines 0-192 count the line counter down. From 0 it becomes R10 and the line interrupt is pending. Lines 193-261 (PAL 193-312) load it with R10.
  - Reading the status clears bits 7-5 and the pending line interrupt.
  - INT is active from 2 T-states after the frame flag is set while the flag and R1 bit 5 are set, and from 3 T-states after the line interrupt became pending while it is pending and R0 bit 4 is set (`FRAME-LATE`, `LINE-LATE`). The flag itself reads as set at once, so a status read in those 2 T-states clears it, and that picture's frame interrupt never comes.
- Counters: $7E gives the line, 0-218 and then 213-255 (PAL: 0-242, then 186-255). $7F gives the H counter kept when a TH went from 0 to 1. It is 0 at T-state 48 of a line and goes 3 steps in 4 T-states: n T-states later it is (3n + 2) / 4 rounded down, $00-$93 and then $E9-$FF.
- Times: as on the TMS9918A, every event of line L happens at T-state 228 x L + 32. That covers the drawing with the registers of that moment, the line counter and the frame flag. The document gives no times inside a line.
- Chosen where the documents say nothing, or do not agree:
  - The times above.
  - The frame flag at line 193: the table of section 12 gives $C1, section 4 "the first line after" the screen.
  - The times of the H counter, of the interrupts and of status bits 5 and 6 inside a line: none of the documents gives them. They were chosen so that all 60 tests of FluBBa's "SMS VDP Test" pass. For the H counter's T-state 48, the 2 and 3 T-states of the interrupts and the 24 of bit 5, the values next to them each fail a test. Bit 6 may come at the T-state of its line or earlier (1 later fails); the T-state of the line was taken.
  - Status bits 0-4 are left as they are; the document says they read garbage.
  - Collisions count only dots on the screen, including those under the left column blank.
  - Reads of $00-$3F give $FF, though the document calls them open bus.
  - A TR set as an output reads its level.
- Missing from the legacy configuration: CRAM colours, repeated tiles and scrolling in invalid text mode, sprite #0 in the dots left by R8, and other special behaviour. R3/R4/R6 masks, late VDP behaviour, 224/PAL-240 lines, memory control and synthetic startup values are implemented in separate internal or compatibility configurations. Executing a BIOS remains unsupported. See [current support](../../COMPATIBILITY.md).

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
  - The steps are at T-states 16, 32, 48, ... from power on, and a write comes after the steps at its T-state or before. Sample n is the mean of the steps whose T-state x 48000 / 3579545 (PAL 3546893) is n, divided by 8: -12288 to 20479.
- Not done: the slow fall of the output of a real chip (the page's "imperfect SN76489"), the Game Gear stereo.

## Playing

```
sigma emu/sega/play.fs [--sg | --sc | --sms | --model NAME] [--mapper NAME] [--pal] FILE
```

`emu/sega/play.fs` runs a game in a window with sound. The file is `.sg`, `.sc` or `.sms`, or a `.zip` with exactly one of them. The ending chooses the machine (`.sg` the SG-1000, `.sc` the SC-3000, `.sms` the Mark III / Master System); `--sg`, `--sc` and `--sms` choose it instead. `--pal` makes it a PAL machine (50 pictures a second), for European games that need one, such as Back to the Future Part III. An SG-1000 with the SK-1100 keyboard is the SC-3000 here (`--sc`). `INCLUDE emu/sega/play.fs` without an argument only loads the words: `ALSO SEGA S" game.sms" SEGA-PLAY`.

A raw `.bin` ROM can be loaded by specifying the machine, for example `sigma emu/sega/play.fs --sms --mapper codemasters --pal "game.bin"`. Select the mapper and TV setting for the cartridge. This normal command uses 192 lines; see the [Micro Machines record](../../MASTER_SYSTEM_DEMO_STAGE3.md) for starting internal model 5 with 224-line support.

`--model compat` selects the same configuration as the existing `.sms` or `--sms` path. An explicit choice overrides the file ending, including a `.sg` file inside a ZIP. Combining or repeating `--sg`, `--sc`, `--sms` and `--model` is an error. `--pal` changes only the video timing and may appear before or after the machine option.

The model names `mark3`, `mark3-fm`, `sms-jp`, `sms-export-early` and `sms-export-late` are reserved but rejected as unimplemented at this stage. Separating the configuration does not add support for those machines yet.

`--mapper NAME` accepts SMS layouts `sega`, `codemasters`, `codemasters-ram`, `msx`, `korean-188`, `korean-msx`, `korean-32k` and `hicom`; these require SMS. `sg-castle` and `sg-taiwan-a` require SG and an exact 32 KiB ROM. SC accepts no override. The defaults remain Sega on SMS and the legacy layout on SG/SC; choices do not carry over to the next game. Example: `sigma emu/sega/play.fs --sg --mapper sg-castle game.zip`.

| Key | |
|---|---|
| Arrows | Pad 1: the directions. On the SC-3000 they are also the cursor keys |
| Z, X | Pad 1: buttons 1 and 2 (not on the SC-3000, where they are letters) |
| Enter, F3 | The pause button (the NMI). On the SC-3000 only F3: its RESET key |
| F4 | The reset button of the Master System, while held (Mark III only) |
| F2 | Stop and go on |
| F5 | Power on again. Sega cartridge RAM stays; Codemasters and SG expansion volatile RAM is cleared |
| F9 | Save the state of the machine to the file of the slot (game.state, game.state1 - game.state9 beside the game) |
| F12 | Load the state from the file of the slot: the game goes on from where F9 was pressed |
| F10 | The next slot of the state (0-9; after 9 comes 0) |
| F11 | The slot before (before 0 comes 9) |
| Esc, the close button | Quit |

On Windows, F10 needs the Sigma fix included in the tested 0.15.6 version.

- Gamepads: the first is pad 1 (with the keys), the second pad 2. On a pad of the standard layout, button 1 is the lower or the left button (south, west), button 2 the right or the upper one (east, north), and start is the pause button. On other pads button 1 is button 0 or 3, button 2 is 1 or 2, and start 9 or 11. The stick, the cross and the hat all give the directions; both sides at once count as neither.
- Speed: the sound sets it, as in the ZX Spectrum player of ForthSigma. A picture is 59736 T-states of 3579545 Hz (16688 us, 59.92 a second), with about 801 samples of 48 kHz; in PAL 71364 T-states of 3546893 Hz (20120 us, 49.70 a second), about 966 samples. After each picture the player waits while the stream holds more than 2400 samples (50 ms), at most 34 ms. Without a sound device it keeps to the clock. A slow computer shows at least every third picture.
- Sega cartridge RAM goes to game.sav every 300 pictures when it has changed, before F5, and at the end.
- The state (F9, F12; `emu/sega/state.fs`): 10 slots for each game, their files beside the game file. Slot 0 is game.state (`OutRun (World).zip` gives `OutRun (World).state`), slots 1-9 are game.state1 - game.state9. F10 chooses the next slot and F11 the one before: after 9 comes 0, before 0 comes 9. A run always starts at slot 0. F9 writes over the state of the slot. After a change of the slot, and after F9 and F12, the top left of the picture shows `SLOT 3`, `SAVED 3`, `LOADED 3` or `ERROR 3` for 2 seconds (the digit is the slot). That line is drawn on a copy of the picture, so it is not in a state file. It holds the whole machine as it is between two pictures: the Z80 and its times, the RAM, the cartridge RAM, the mapper, the VDP (VRAM, registers, colour RAM, its times and the picture), the PSG, the pads and the ports. Its header gives the machine, NTSC or PAL, and the size and a sum of the cartridge, and F12 takes only a state of the same game on the same machine; the file is read whole before anything changes. The cartridge RAM comes back with the state, so the next game.sav holds the RAM of the state. F9, F10, F11 and F12 also work while stopped (F2). Each one prints a line in the terminal: "state saved, slot 3", "state loaded, slot 3", "slot 3", or why not; the game goes on as it was after an error. A file is first written with .new appended to the selected slot filename and then renamed. Version 8 is 127,638 bytes (about 125 KiB); its layout is that of the memory of `sigma` (cells of 8 bytes), so it is for this emulator only. On macOS, F11 may be taken by the system (show the desktop); use fn with it, or turn that off in the keyboard settings.
- Colours. TMS9918A: from Table 2-3 of the data sheet, which gives Y, R-Y and B-Y in volts (0.47 for no colour): R = Y + (R-Y - 0.47), B = Y + (B-Y - 0.47), G = (Y - 0.299 R - 0.114 B) / 0.587, each from 0 to 1. Colours 0-15: 000000, 000000, 21C842, 5EDC78, 5455ED, 7D76FC, D4524C, 42ECF5, FC5554, FF7978, D4C154, E6CE80, 21B03B, C95BBA, CCCCCC, FFFFFF. Mark III: each 2 bits of a colour are 0, 85, 170 or 255.

New state files use version 8 and check the model, I/O, VDP, FM, mapper, cartridge RAM capacity and boot policy as well as the existing identifiers. They include the YM2413 state, pending audio integration and compatibility I/O latches. Frozen version 1 through 7 readers accept only configurations available in their respective versions; version 4 retains `DATA-BUS` as its final cell. Versions 1 through 4 cannot be loaded into models 12 through 15; versions 1 through 5 cannot describe MSX; versions 1 through 6 cannot describe the multicart mappers or SMS ROMs larger than 1 MiB. Version 7 added the multicart linked-window cell. Version 8 retains the same body size while identifying the SG expansion layouts; versions 1 through 7 are rejected for those new configurations. A failed load leaves the running machine unchanged. This does not convert `.sav` files.

### Experimental VDP configurations

The public CLI accepts `--model compat` and the explicit compatibility models described below. Internal model 4 selects the early VDP with R3/R4/R6 address masks; internal model 5 selects the later VDP with 192/224 lines and PAL 240 lines. Both have boot policy 1, which identifies an experiment rather than a completed real-machine preset. The existing compatibility model keeps its earlier address-mask behaviour.

For library tests, load an SMS cartridge, then set `4 MODEL-ID !` or `5 MODEL-ID !` before `MACHINE-START`. Registers choose the display mode. `FRAME` samples the requested height before running its CPU; a height change during that frame takes effect on the next call. This is an approximation, not a claim about the hardware's latch timing. Other register updates retain their existing timing. NTSC 240 lines throw `UNSUPPORTED-VDP-MODE` (-4624). The window, PPM writers and comparison protocol use the effective height. See the [stage-3 results](../../MASTER_SYSTEM_STAGE3.md) for validation and limitations.

Internal control experiments 6/7/8 add export-early/export-late/Japanese I/O with boot policy 2. The behaviour of existing 0/4/5 remains compatible, and their v3 states have a frozen reader. These experiments support cartridge/base-RAM connection controls and the documented controller differences; they do not enable any public real-machine preset. Unconnected bus reads throw -4625, and unsupported Japanese I/O-disable settings throw -4626 before changing the control latch. Their synthetic boot uses $A8 at port $3E and RAM $C000. See [stage 4](../../MASTER_SYSTEM_STAGE4.md) for tests and unresolved hardware behaviour.

Internal held-bus experiments 9/10/11 use the same export-early/export-late/Japanese I/O and VDP choices as 6/7/8, with boot policy 3. The user approved a digital approximation that retains the last CPU data-bus value in `DATA-BUS`, separately from the interrupt-acknowledge `BUS-BYTE`. These new configurations use that retained value for unconnected reads; 6/7/8 still throw -4625. Unsupported Japanese I/O-disable settings still throw -4626. This does not model electrical decay, capacitance or cartridge pull-ups, and it does not enable the reserved real-machine CLI presets. Validation and limitations are recorded in the [bus results](../../MASTER_SYSTEM_BUS_RESULT.md).

### NTSC I/O and FM compatibility models

Use `--model jp-compat`, `jp-fm-compat`, `mark3-compat` or `mark3-fm-compat` for the new models 12 through 15. They require NTSC. For example: `sigma emu/sega/play.fs --model jp-fm-compat game.sms`. The reserved physical-hardware model names remain unavailable.

These models deliberately adopt compatibility behaviour: Japanese port $3E bit 2 disables the pads when set and enables them when clear, the Japanese FM counter advances once per scanline, and Mark III FM uses a digital PSG mute. Their startup, held data bus, relative audio gain and zero-order-hold resampling are approximations. FM-free models keep the existing PSG sampler; FM models use weighted sample windows for both chips. The differences and source evidence are recorded in the [adopted design](../../MASTER_SYSTEM_COMPAT_DESIGN.md). Hardware accuracy and analogue sound equivalence are not established by emulator agreement or a demo's model name.

### Ordinary MSX / Zemina cartridges

Use `--mapper msx` for the ordinary four-register 8 KiB bank layout, for example `sigma emu/sega/play.fs --mapper msx game.sms`. The default stays Sega, and no automatic mapper detection was added. MSX requires an SMS configuration, has no battery RAM, and leaves existing `.sav` files untouched. Its startup values and bank folding are documented compatibility policies. Distinct Nemesis and multicart layouts are excluded; see the [MSX validation](../../MASTER_SYSTEM_MSX_RESULT.md).

### Korean multicarts

The explicit multicart mappers are `korean-188` (tested 128 Hap), `korean-msx` (75/125 in 1), `korean-32k` (11 Hap), and `hicom` (Hi-Com 3 in 1 A/E). For example: `sigma emu/sega/play.fs --mapper korean-msx game.sms`. They have no battery RAM and do not change the default Sega selection. The SMS limit is 2 MiB including correct handling of optional copier headers; see the [contracts, startup approximations and tests](../../MASTER_SYSTEM_MULTICART_RESULT.md).

### Native YM2413 core

`emu/sega/ym2413.fs` provides a native mono core, most recently tested with 64-bit Sigma 0.15.6. Its `YM-STEP` advances one 72-master-clock model step, not one 48 kHz host sample. Models 13 and 15 connect it to FM ports, mixed player audio and machine state version 8. See the [core results and intentional reference correction](../../MASTER_SYSTEM_FM_CORE.md), the [optimisation and PCM/state regression results](../../MASTER_SYSTEM_FM_PERFORMANCE.md), and the upstream MIT notice in [LICENSES/emu2413.txt](../../../LICENSES/emu2413.txt). Run `python emu/sega/tests/test_ym2413.py` for the pinned C comparison; the C compiler is needed only for this test.

### The SC-3000 keyboard

From Charles MacDonald's "Sega SC-3000H hardware notes" (section 5). Each key of the PC is read where it is, so the keys of the SC-3000 are where they are on a Japanese keyboard; on a US keyboard the signs are on the keys in the same places. In a terminal, which gives only characters, the letters, digits, signs, Enter, Backspace, Home, Insert, Delete, End and the arrows count.

| Row | Port A bits 0-7 | Port B bits 0-3 |
|---|---|---|
| 0 | 1 Q A Z ENG DIER'S , K I | 8 |
| 1 | 2 W S X SPACE . L O | 9 |
| 2 | 3 E D C HOME CLR / ; P | 0 |
| 3 | 4 R F V INS DEL π : @ | - |
| 4 | 5 T G B (none) ↓ ] [ | ^ |
| 5 | 6 Y H N (none) ← CR (none) | ¥, (none), (none), FUNC |
| 6 | 7 U J M (none) → ↑ (none) | BREAK, GRAPH, CTRL, SHIFT |

| SC-3000 | PC |
|---|---|
| 1-0, A-Z | the same keys |
| - ^ ¥ | the three keys after 0 on a Japanese keyboard (- and = on a US keyboard); ¥ also the key left of 1 |
| @ [ | the two keys after P |
| ; : ] | the three keys after L (; ' and \ on a US keyboard, which has \ above Enter) |
| , . / π | the four keys after M (π is the key with \ and ろ on a Japanese keyboard) |
| CR, SPACE | Enter, the space bar |
| INS DEL | Backspace, Insert, Delete |
| HOME CLR | Home |
| BREAK | End, Pause |
| SHIFT, CTRL | Shift, Ctrl |
| GRAPH | left Alt |
| ENG DIER'S | right Alt, katakana/hiragana |
| FUNC | Tab |
| ↑ ↓ ← → | the arrows |

The RESET key of the SC-3000 is not in the matrix: it is the NMI, F3 here.

## Tests

The 2026-12-21 documentation pass reran the following tests. See [testing](../../TESTING.md) for conditions and prerequisites for other suites.

| Test | Result |
|---|---|
| `test_state.py` | 188 names, 0 missing |
| `test_cart.py sigma` | 21 checks, 0 wrong |
| `run-play.fs` | 365 checks, 0 failures |

From the repository root, with `sigma` of ForthSigma 0.15.1 or later:

The following commands use `sigma` from PATH and run generated data-bus and state tests. Run them from PowerShell:

```powershell
python emu/sega/tests/test_bus.py
python emu/sega/tests/test_bus_state.py
python emu/sega/tests/test_state_compat.py
python emu/sega/tests/test_io_state.py
```

See the [bus results](../../MASTER_SYSTEM_BUS_RESULT.md) for measured results; these commands do not establish physical bus accuracy. Current counts, required arguments and additional data are listed in [testing](../../TESTING.md).

### Test tools and historical results

The stage 1–6 results, CPU comparison, game-state continuations and multi-CPU speed measurements below come from their respective implementation stages. This documentation pass reran state coverage, cartridge loading and the player. It did not rerun all historical tests or games on the current version. Later mapper, expansion RAM, FM and VDP results are linked from the corresponding sections above.

- `python3 emu/sega/tests/test_model.py FOLDER` checks the Z80 of the model against SingleStepTests/z80 (MIT License, `ebe1875`; not part of this repository): 269 instructions, 269,000 cases, 0 different.
- `python3 emu/sega/tests/compare_sega.py SIGMA [programs] [seed] [pictures]` runs programs made at random in the Forth machine and in `sega_model.py`. The model is written apart and works dot by dot. After each picture the script compares every dot, every value IN read, every sound sample, the registers and the T-state, the state of the PSG, and the state of the VDP and the 8255: the address, latch, read-ahead byte, code, status, time of F, line counter and its pending interrupt, the R9 taken, ports $3E and $3F, the kept H counter, the times at which status bits 5 and 6 are due, and the latches and directions of the 8255. At the end it compares the RAM, the VRAM, the VDP registers and the colour RAM.
  - A third of the programs run on each machine. A quarter of them are PAL machines (drawn apart, so the programs are the same as before).
  - On the SG-1000 and the SC-3000 the programs use all modes and sprite sizes, and the fifth sprite and collisions. They read the status and wait for F, use the read-ahead buffer and half pairs, read the pads, the keyboard and the 8255, and use HALT, IM 1 and the pause button.
  - On all three machines they write the PSG: tones (also 0 and 1), volumes, the noise in all its modes, and data bytes.
  - On the SG-1000 and the SC-3000 the cartridges are 16, 32 or 48 KiB, and the programs use the RAM at $8000.
  - On the Mark III the cartridges are 32 KiB to 512 KiB; the programs write the mapper (banks, the shift, the cartridge RAM) and read what it shows.
  - On the Mark III they use mode 4 (and now and then the old modes) and the colour RAM. They set registers 0-10: scroll, the locks, the left column and the line counter. They write sprite tables of 64, and use the line and the frame interrupt, the V and H counters (also all through a wait), port $3F with its TH and TR pins, port $3E, the pads and the reset button.
  - Seeds 1 to 3 with 400 programs of 8 pictures, seed 7 with 48 programs of 40 pictures and seed 9 with 24 programs of 130 pictures (over 2 seconds, past the point where the count of samples is brought back each second): 0 different. In 1,189 of the 1,272 programs the CPU went round the whole program more than once; the rest still wait in a loop at the end (for F with the interrupt reading it, for example).
  - 102 errors put in on purpose were all found: 25 in stage 1, 41 in stage 2, 16 in stage 3 and 20 in stage 4 (10 of them by `test_cart.py`). With 192 programs of 8 pictures 101 were found; the other one with 400. Two errors of stage 3 had at first been written so that they changed nothing, and were written again.
  - Stage 6: 17 more, each found by 150 programs of 8 pictures (2 to 17 of them different), and 0 different with none put in: the times of status bits 5 and 6, of the two interrupts and of the H counter, the sprites below the screen and with the display off, the TH edge, a read that did not clear bit 5, a read that also cleared the collisions still to come, the zoom of the 315-5124, the V counter in NTSC and in PAL, PAL left out, and SP at power on. The one of the PAL V counter was missed at first: the programs read the V counter too seldom in the last lines. Now a wait often reads it all through.
- Speed, i7-8700K without a window, with the sound (`sigma emu/sega/bench/speed.fs [--sg | --sc | --sms] [--pal] FILE`, 600 pictures after 300): Zaxxon 5.0 ms a picture, Sega-Galaga 4.9, Elevator Action 4.9 (SG-1000); Alex Kidd in Miracle World 7.0, Fantasy Zone 7.3, OutRun 7.7, Golden Axe 7.9, Thunder Blade 8.2, Shadow Dancer (PAL) 8.0 (Mark III). A real picture is 16.7 ms (PAL 20.1). The PSG alone takes about 1.9 ms. Ryzen 7 7700 (Windows): Zaxxon 3.8, Sega-Galaga 3.7, Elevator Action 3.6; Alex Kidd 5.5, Fantasy Zone 5.7, OutRun 6.0, Golden Axe 6.3, Thunder Blade 6.1, Shadow Dancer (PAL) 6.2. Apple M5 (macOS): Zaxxon 2.1, Sega-Galaga 2.2, Elevator Action 2.0; Alex Kidd 3.0, Fantasy Zone 3.1, OutRun 3.3, Golden Axe 3.3, Thunder Blade 3.5, Shadow Dancer (PAL) 3.4.
- `python3 emu/sega/tests/test_cart.py SIGMA` makes game files and ZIP files and checks the loading, the sizes, the header, the endings, the mapper on a loaded game, the RAM at $8000, game.sav, and that a failed load leaves the game before: 21 checks, 0 wrong.
- `sigma emu/sega/tests/run-play.fs` runs the player with a scripted clock, keyboard, window, gamepads and sound device, without a window: every key of the SC-3000 in a window, and the characters of the signs, some letters and digits and the other keys in a terminal, the pads from the keys and from gamepads of both layouts, the files (.sg, .sc, .sms, ZIP, game.sav at the end), the speed with sound devices a little slow or fast, late or missing, a slow computer and a clock set back, the buttons (pause on each machine, start held, stop, F5, F4), F9 and F12 (a pause and pictures after F9 undone, a load in a new run and while stopped, no state yet, another machine, game, PAL or file, no .new left, game.sav after a state from before the RAM was used), the slots (F10 and F11, around at both ends, a file for each slot, slot 0 in a new run, the line on the picture gone after 2 seconds and PIXELS unchanged by it), the end and the command line (with `--pal`, and options given twice). 365 checks, 0 failures.
- `python3 emu/sega/tests/test_state.py` checks that every VARIABLE, 2VARIABLE, CREATE and VALUE of the machine files is in `state.fs`: a part of the state, or in its list of what is left out, with the reason. The 2026-12-21 run found 188 names, 0 missing.
- `sigma emu/sega/tests/state-try.fs [--sg | --sc | --sms] [--pal] FILE N M STATE` runs N pictures, saves the state and runs M more; then powers on, runs other pictures, loads the state and runs the same M. It sums all pictures, samples and the parts of the state at the end of both runs, and says "same" or "DIFFERENT" (exit code 1). `FILE load M STATE` loads the state in a new process and gives the sum of its M pictures.
- `sigma emu/sega/tests/try.fs [--sg | --sc | --sms] [--pal] FILE [pictures [picture.ppm]]` runs a game without a window or sound device, holds button 1 now and then from picture 300, prints the PC, the dots changed and the samples every 250 pictures, and can write the last picture.
- `sigma emu/sega/tests/press.fs [--sg | --sc | --sms] [--pal] FILE PICTURES OUT.ppm [N:KEY ...]` runs a test program of others and presses its buttons: `N:KEY` holds KEY (u d l r 1 2 of pad 1, p the pause button, R the reset button) for 6 pictures from picture N. It writes the last picture.
- The state (F9, F12): the 74 games that load (not the one of 4 MiB), saved at picture 700 and at 1500, then 300 pictures, with `state-try.fs`: in all 148 the run after a load, in the same process and in a new one, is the same as the run that went on. Of 19 errors put in on purpose (a part left out of the state, or a step of the load), 10 were found by 7 of the games (4 Mark III, 3 SG-1000), saved at picture 700 or 701: R.R, IFF1, CYCLES, the registers and the colour RAM of the VDP, the counters, the shift register and the time base of the PSG, the time of its next step (only when saved at an odd picture), and the mapping of the slots after a load; with none, 0 different. The other 9 changed nothing in these games: between two pictures they hold what the power on gives, or the next picture sets them before they are used (F-AT, LINE-PENDING, LC, STOP-AT, the read-ahead byte, port $3F, the mapper registers, WZ, the cartridge RAM of a game without it). That these are kept too is what `test_state.py` checks.
- The state: a codex review found three points, all fixed. A state from before the game used its cartridge RAM left `CART-RAM-USED` clear, so its RAM did not go to game.sav (now `RAM-LOADED`); `play.fs` did not load `state.fs` when `sega.fs` and `cartridge.fs` were loaded first; `state-try.fs` ended with exit code 0 after "DIFFERENT" or an error.
- Stage 6, the tests of others (public test programs, run on this computer only: none of them is part of this repository or goes with it):
  - FluBBa's "SMS VDP Test": all 60 tests pass (data, misc, sprites), and the X scroll column is straight. At first 3 of the misc tests and 3 of the sprite tests failed; the H counter, the interrupts, the TH edge, the times of status bits 5 and 6 and the sprites below the screen were made as above.
  - ZEXALL and ZEXDOC for the Master System (GPL-2.0): all tests OK, "Tests complete".
  - sverx's "SMS Test Suite" 0.38: at first it took the machine for a Game Gear (VDP 315-5378), as all sprites were wide. With the zoom of the 315-5124 it says Mark III, 315-5124, NTSC, NMOS Z80.
  - Charles MacDonald's "V counter test": the values go 0-$DA, then $D5-$FF, and in PAL 0-$F2, then $BA-$FF; the frame flag comes at $C1.
  - Also shown, and looked right: the scroll, palette, pause and port tests and the cycle and background tests of SMS Power, the SN76489 test ROM (MIT) on the SG-1000 and the Mark III, and nanochess's SG-1000 version of the 240p Test Suite (GPL-2.0+).
- Stage 6, the 75 games again (1500 pictures each): the same as in stage 5, but for the 3 European games. Ace of Aces and Shadow Dancer now play also on an NTSC machine, by SP at power on; Back to the Future Part III plays with `--pal` and still stops on an NTSC machine. The others that did not work still do not.
- Stage 6: a codex review found four points, all fixed. A status read cleared also the collisions of the same line still to come, so the next one never showed; the model did the same, and now keeps the times of all collisions, written apart from the Forth. `press.fs` took more than 64 `N:KEY` and wrote past its table. The docs gave NTSC numbers as if for all, and did not say that a 9th sprite with the display off counts only in the lines of the screen.
- Stage 5: 75 games (25 SG-1000, 50 Mark III; not part of this repository) ran 1500 pictures each with `try.fs`, and their last pictures were looked at. All 25 SG-1000 games and 41 of the Mark III games show their title or play. The others: 4 Korean multi-game cartridges with other mappers (one of 4 MiB is too large), Super Boy III (Korea, a black screen, not looked into), a Sonic image of a BIOS (BIOS not done), and 3 European games that stop on an NTSC machine: Ace of Aces, Back to the Future Part III (it ends in `JR $`) and Shadow Dancer (PAL is not done).
- Stage 4: a codex review found four points, all fixed. A game whose save could not be read had already replaced the game before; now everything is checked and read first. `SAVE-STORE` could write over a save of another size that appeared while the game ran. `test_cart.py` did not look at the exit code of sigma. The docs did not say that the shift acts on all three slots, nor that the modulo by the number of banks is a choice.
- Stage 3: a codex review found one point, fixed: after about 621 days the time of the next sample overflowed 64 bits. The count now goes back by 48000 each second.
- Stage 2: a codex review found two points. The order of the bits of $3F in the docs was wrong, and is fixed. It also said that M1 does not change mode 4 on the 315-5124; the table of section 6 says it does ("Invalid text mode" in the SMS VDP column), so that is kept.
- Stage 1: a codex review found five points, all fixed (and a second review two more in the tests: a half pair could still keep the interrupt off before HALT, and the first byte of a pending pair was not compared): a write by the last instruction of a picture showed in line 0 of the next one; the 8255 had no directions; some programs stopped in HALT for good; the state of the VDP and the 8255 was not compared; the docs left out that the sprite number is kept while 5S is set.
