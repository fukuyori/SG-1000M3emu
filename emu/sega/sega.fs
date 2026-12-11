\ Sega SG-1000 and SC-3000: the Z80 of emu/z80 at 3579545 Hz, the TMS9918A (tms9918.fs), the cartridge at
\ $0000-$BFFF, the RAM at $C000-$FFFF (1 KiB on the SG-1000, 2 KiB on the SC-3000, each repeated), the pads and on
\ the SC-3000 the keyboard through an 8255. INCLUDE emu/sega/sega.fs loads the words into the vocabulary SEGA.
\ SG-1000 or SC-3000 choose the machine of the next POWER.
\ Ports (SMS Power, "SG-1000 / SC-3000 I/O port map"), by A7 and A6: $00-$7F read $FF, $40-$7F write the PSG;
\ $80-$BF the VDP (A0: data or control and status); $C0-$FF on the SG-1000 the pads (A0: $DC or $DD), on the
\ SC-3000 the 8255 (A1 A0: port A, port B, port C, control). A port is read or written 2 T-states into its cycle.
\ Pads, 0 when pressed: $DC bit 0 up, 1 down, 2 left, 3 right, 4 button 1, 5 button 2 of pad 1, 6 up and 7 down of
\ pad 2; $DD bit 0 left, 1 right, 2 button 1, 3 button 2 of pad 2, bits 4-7 read 1. The SC-3000 reads them as row
\ 7 of the keyboard: port C bits 0-2 choose the row; port A gives 8 keys of it, port B bits 0-3 4 more, its bits
\ 4-7 read 0 1 1 1 from the top (nothing on the cassette and the printer).
\ The 8255 in mode 0 (the other modes are not used): the control word with bit 7 set chooses the directions (bit 4
\ port A, bit 1 port B, bit 3 the high half of port C, bit 0 the low half; 1 input) and clears the three output
\ latches; with bit 7 clear it sets or clears one bit of port C. A port that is an output reads its latch; an input
\ half of port C reads 1s. The keyboard row is the latch of port C, whatever its direction. At power on all are
\ inputs ($9B) and the latches are 0.
\ The pause button (PAUSE) is the NMI.
INCLUDE emu/z80/z80.fs
BASE @ DECIMAL
VOCABULARY SEGA
ALSO Z80 ALSO SEGA DEFINITIONS
INCLUDE emu/sega/tms9918.fs

VARIABLE SC? \ the machine of the next POWER: 0 the SG-1000, -1 the SC-3000
: SG-1000 ( -- ) 0 SC? ! ;
: SC-3000 ( -- ) -1 SC? ! ;
VARIABLE IS-SC \ the machine running

\ ---- Memory
CREATE CART 49152 ALLOT \ the cartridge; $FF where it has nothing
CREATE WRAM 2048 ALLOT
: MEMORY-MAP ( -- )
 BUS-RESET CART 0 192 MAP-ROM IS-SC @ IF 2048 ELSE 1024 THEN { size }
 64 0 DO WRAM I 256 * size MOD + $C0 I + 1 MAP-RAM LOOP ;

\ ---- Pads and keyboard, 0 when pressed
VARIABLE PAD-A VARIABLE PAD-B \ as $DC and $DD read them (PAD-B: bits 0-3)
CREATE KEYS-A 8 ALLOT CREATE KEYS-B 8 ALLOT \ the keyboard rows 0-6: port A, port B bits 0-3
VARIABLE PORT-C VARIABLE PORT-A-OUT VARIABLE PORT-B-OUT \ the output latches
VARIABLE PPI-MODE \ the last control word with bit 7 set
: KEYS-UP ( -- ) KEYS-A 8 255 FILL KEYS-B 8 15 FILL 255 PAD-A ! 15 PAD-B ! ;
: ROW ( -- n ) PORT-C @ 7 AND ;
: PPI-A ( -- byte ) PPI-MODE @ 16 AND 0= IF PORT-A-OUT @ EXIT THEN ROW 7 = IF PAD-A @ ELSE ROW KEYS-A + C@ THEN ;
: PPI-B ( -- byte )
 PPI-MODE @ 2 AND 0= IF PORT-B-OUT @ EXIT THEN ROW 7 = IF PAD-B @ ELSE ROW KEYS-B + C@ THEN 15 AND $70 OR ;
: PPI-C ( -- byte ) \ input halves read 1s
 PPI-MODE @ DUP 8 AND IF $F0 ELSE 0 THEN SWAP 1 AND IF $0F OR THEN PORT-C @ OR ;
: PPI-CONTROL ( byte -- )
 DUP 128 AND IF PPI-MODE ! 0 PORT-A-OUT ! 0 PORT-B-OUT ! 0 PORT-C ! EXIT THEN
 DUP 2/ 7 AND 1 SWAP LSHIFT SWAP 1 AND IF PORT-C @ OR ELSE INVERT PORT-C @ AND THEN PORT-C ! ;

\ ---- Ports
DEFER PSG-WRITE ( byte -- ) \ the sound: a later step
' DROP IS PSG-WRITE
: IN-NOW ( port -- byte )
 255 AND DUP 128 < IF DROP 255 EXIT THEN
 DUP 192 < IF 1 AND IF VDP-STATUS@ ELSE VDP-DATA@ THEN EXIT THEN
 IS-SC @ IF 3 AND CASE 0 OF PPI-A ENDOF 1 OF PPI-B ENDOF 2 OF PPI-C ENDOF >R 255 R> ENDCASE EXIT THEN
 1 AND IF PAD-B @ 15 AND $F0 OR ELSE PAD-A @ THEN ;
: OUT-NOW ( byte port -- )
 255 AND DUP 64 < IF 2DROP EXIT THEN
 DUP 128 < IF DROP PSG-WRITE EXIT THEN
 DUP 192 < IF 1 AND IF VDP-CONTROL! ELSE VDP-DATA! THEN EXIT THEN
 IS-SC @ 0= IF 2DROP EXIT THEN
 3 AND CASE 0 OF PORT-A-OUT ! ENDOF 1 OF PORT-B-OUT ! ENDOF 2 OF PORT-C ! ENDOF 3 OF PPI-CONTROL ENDOF NIP ENDCASE ;
: SEGA-IN ( port -- byte ) 2 CYCLES +! IN-NOW -2 CYCLES +! ;
: SEGA-OUT ( byte port -- ) 2 CYCLES +! OUT-NOW -2 CYCLES +! ;

\ ---- The machine
VARIABLE FRAMES \ pictures since POWER
: MACHINE-START ( -- ) \ power on with the cartridge in CART
 SC? @ IS-SC ! MEMORY-MAP PORTS-RESET ['] SEGA-IN PORT-IN-XT ! ['] SEGA-OUT PORT-OUT-XT !
 WRAM 2048 ERASE KEYS-UP 0 PORT-C ! 0 PORT-A-OUT ! 0 PORT-B-OUT ! $9B PPI-MODE ! POWER-ON 255 BUS-BYTE ! VDP-POWER 0 FRAMES ! ;
: CART-CLEAR ( -- ) CART 49152 255 FILL ;
: PAUSE ( -- ) CYCLES @ NMI-SET ;
: FRAME ( -- ) \ one picture in PIXELS
 FRAME-T RUN VDP-FRAME-END FRAME-T NEGATE CYCLES +! 1 FRAMES +! ;

PREVIOUS PREVIOUS DEFINITIONS BASE !
