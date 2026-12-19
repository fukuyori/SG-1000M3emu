\ Sega SG-1000, SC-3000, and Mark III / Master System: the Z80 of emu/z80 at 3579545 Hz, the TMS9918A (tms9918.fs)
\ or the VDP of the Mark III (mode4.fs), the cartridge at $0000-$BFFF, the RAM at $C000-$FFFF (1 KiB on the SG-1000,
\ 2 KiB on the SC-3000, 8 KiB on the Mark III, each repeated), the pads and on the SC-3000 the keyboard through an
\ 8255. INCLUDE emu/sega/sega.fs loads the words into the vocabulary SEGA.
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
\ The Mark III and the Master System (SMS Power, "I/O port map", "Peripheral ports", "Reset button"; an export
\ Master System, NTSC), by A7, A6 and A0: $00-$3F read $FF, write $3E (memory control: kept, used in a later
\ step) or $3F (I/O control); $40-$7F read the V counter or the H counter, write the PSG; $80-$BF the VDP; $C0-$FF
\ read $DC or $DD and write nothing. $DC as on the SG-1000; $DD bits 0-3 as on the SG-1000, bit 4 the reset
\ button, bit 5 1, bits 6 and 7 the TH pins of pads 1 and 2. $3F: bits 0-3 make TR and TH of pad 1 and TR and TH
\ of pad 2 inputs (1) or outputs, bits 4-7 the levels of the outputs (in the order TR 1, TH 1, TR 2, TH 2). A pin
\ that is an output reads its level, a TH that is an input reads 1. When a TH goes from 0 to 1 (FluBBa's "SMS VDP
\ Test"), the H counter is kept for
\ $7F (0 at power on). At power on $3F is $FF.
INCLUDE emu/z80/z80.fs
BASE @ DECIMAL
VOCABULARY SEGA
ALSO Z80 ALSO SEGA DEFINITIONS
INCLUDE emu/sega/tms9918.fs
INCLUDE emu/sega/mode4.fs
INCLUDE emu/sega/psg.fs

VARIABLE KIND \ the machine of the next MACHINE-START: 0 the SG-1000, 1 the SC-3000, 2 the Mark III
VARIABLE IS-SC VARIABLE IS-SMS \ the machine running

\ ---- Memory
\ The Sega mapper of the Mark III (SMS Power, "Mappers" and "Memory Map"): writes to $FFFC-$FFFF go to the RAM
\ and to the mapper. $FFFD-$FFFF choose the 16 KiB banks of slots 0-2 ($0000-$3FFF, but its first 1 KiB is always
\ the start of the cartridge; $4000-$7FFF; $8000-$BFFF), plus the shift of $FFFC bits 1-0 ($00, $18, $10, $08)
\ as it is when one of them is written. A bank past the end of the cartridge: the number is taken modulo the next
\ power of 2, then modulo the number of banks. $FFFC bit 3 puts the cartridge RAM in slot 2, bit 2 its second
\ 16 KiB. At power on $FFFC-$FFFF are 0, 0, 1, 2 (the 315-5235). Not done: $FFFC bit 4 (cartridge RAM at $C000),
\ bit 7 (writes to the ROM); port $3E; mappers other than Sega and Codemasters.
\ The SG-1000 and the SC-3000 see the first 48 KiB of the cartridge at $0000-$BFFF, without a mapper. Chosen here,
\ without a source on which cartridges had RAM where: a cartridge of 32 KiB or less has 16 KiB of RAM at
\ $8000-$BFFF (the first 16 KiB of CART-RAM, not kept in a file).
1048576 CONSTANT CART-LIMIT
CREATE CART CART-LIMIT ALLOT \ the cartridge; $FF where it has nothing
VARIABLE CART-SIZE \ in bytes, from 16 KiB up
INCLUDE emu/sega/profiles.fs
: SG-1000 ( -- ) 0 KIND ! ;
: SC-3000 ( -- ) 1 KIND ! ;
: MARK-III ( -- ) 2 KIND ! ;
CREATE WRAM 8192 ALLOT
CREATE CART-RAM 32768 ALLOT VARIABLE CART-RAM-USED \ -1 once the game put it in slot 2
CREATE MAPPER 4 ALLOT \ $FFFC-$FFFF as written
CREATE BANKS 3 CELLS ALLOT \ of slots 0-2
: BANK# ( n -- bank ) \ past the end: modulo
 CART-SIZE @ 16383 + 14 RSHIFT 1 MAX { count } 1 BEGIN DUP count < WHILE 2* REPEAT 1- AND count MOD ;
: SHIFT ( -- n ) MAPPER C@ 3 AND CASE 0 OF 0 ENDOF 1 OF $18 ENDOF 2 OF $10 ENDOF 3 OF 8 ENDOF ENDCASE ;
: BANK-AT ( slot -- host ) CELLS BANKS + @ 14 LSHIFT CART + ;
: MAP-SEGA-SLOTS ( -- )
 CART 0 4 MAP-ROM 0 BANK-AT 1024 + 4 60 MAP-ROM 1 BANK-AT 64 64 MAP-ROM
 MAPPER C@ 8 AND IF CART-RAM MAPPER C@ 4 AND 12 LSHIFT + 128 64 MAP-RAM -1 CART-RAM-USED !
 ELSE 2 BANK-AT 128 64 MAP-ROM THEN ;
: MAP-CM-SLOTS ( -- ) \ Codemasters: all of slot 0 is banked; slot 1 bit 7 selects optional RAM
 3 0 DO I BANK-AT I 64 * 64 MAP-ROM LOOP
 MAPPER-KIND @ 3 = MAPPER 2 + C@ 128 AND 0<> AND IF
  CART-RAM 160 32 MAP-RAM -1 CART-RAM-USED ! THEN ;
: MAP-SLOTS ( -- ) MAPPER-KIND @ 1 = IF MAP-SEGA-SLOTS ELSE MAP-CM-SLOTS THEN ;
: CM-MAPPER! ( byte slot -- )
 { value slot } value MAPPER slot 1+ + C!
 value slot 1 = MAPPER-KIND @ 3 = AND IF 127 AND THEN BANK# BANKS slot CELLS + ! MAP-CM-SLOTS ;
: MAPPER! ( byte register -- ) \ 0-3 for $FFFC-$FFFF
 TUCK MAPPER + C! IF 3 0 DO MAPPER I + 1+ C@ SHIFT + BANK# BANKS I CELLS + ! LOOP THEN MAP-SLOTS ;
: SEGA-WRITE ( byte address -- ) \ writes that are not plain RAM: the cartridge, and $FF00-$FFFF on the Mark III
 DUP $C000 < IF MAPPER-KIND @ 1 > IF 14 RSHIFT CM-MAPPER! ELSE 2DROP THEN EXIT THEN
 2DUP $1FFF AND WRAM + C! MAPPER-KIND @ 1 <> IF 2DROP EXIT THEN
 DUP $FFFC < IF 2DROP EXIT THEN $FFFC - MAPPER! ;
: MEMORY-MAP ( -- )
 BUS-RESET ['] SEGA-WRITE IO-WRITE-XT ! CART 0 192 MAP-ROM IS-SMS @ IF 8192 ELSE IS-SC @ IF 2048 ELSE 1024 THEN THEN { size }
 64 0 DO WRAM I 256 * size MOD + $C0 I + 1 MAP-RAM LOOP
 0 MAPPER C! 0 1 MAPPER + C! 1 2 MAPPER + C! 2 3 MAPPER + C! 0 BANKS ! 1 BANK# BANKS CELL+ ! 2 BANK# BANKS 2 CELLS + !
 MAPPER-KIND @ 1 > IF 0 3 MAPPER + C! 0 BANKS 2 CELLS + ! THEN
 IS-SMS @ IF WRAM $1F00 + 255 1 MAP-ROM MAP-SLOTS EXIT THEN CART-SIZE @ 32768 > 0= IF CART-RAM 128 64 MAP-RAM THEN ;

: PSG-WRITE ( byte -- ) CYCLES @ PSG-NOW PSG-WRITE-NOW ;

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

\ ---- The ports of the Mark III
VARIABLE IO-CONTROL VARIABLE MEMORY-CONTROL VARIABLE H-LATCH VARIABLE RESET-BUTTON \ RESET-BUTTON: -1 when pressed
: TH-LEVELS ( -- n ) \ bit 0 TH of pad 1, bit 1 TH of pad 2
 IO-CONTROL @ DUP 2 AND IF 1 ELSE DUP 5 RSHIFT 1 AND THEN SWAP DUP 8 AND IF DROP 2 ELSE 6 RSHIFT 2 AND THEN OR ;
: IO-CONTROL! ( byte -- ) TH-LEVELS SWAP IO-CONTROL ! TH-LEVELS SWAP INVERT AND IF CYCLES @ H-COUNTER H-LATCH ! THEN ;
: PORT-DC ( -- byte ) PAD-A @ IO-CONTROL @ 1 AND 0= IF 223 AND IO-CONTROL @ 16 AND 1 LSHIFT OR THEN ;
: PORT-DD ( -- byte )
 PAD-B @ 15 AND IO-CONTROL @ 4 AND 0= IF 7 AND IO-CONTROL @ 64 AND 3 RSHIFT OR THEN
 RESET-BUTTON @ 0= 16 AND OR 32 OR TH-LEVELS 6 LSHIFT OR ;
: SMS-IN ( port -- byte )
 255 AND DUP 64 < IF DROP 255 EXIT THEN
 DUP 128 < IF 1 AND IF H-LATCH @ ELSE CYCLES @ V-COUNTER THEN EXIT THEN
 DUP 192 < IF 1 AND IF VDP-STATUS@ ELSE VDP-DATA@ THEN EXIT THEN
 1 AND IF PORT-DD ELSE PORT-DC THEN ;
: SMS-OUT ( byte port -- )
 255 AND DUP 64 < IF 1 AND IF IO-CONTROL! ELSE MEMORY-CONTROL ! THEN EXIT THEN
 DUP 128 < IF DROP PSG-WRITE EXIT THEN
 DUP 192 < IF 1 AND IF VDP-CONTROL! ELSE VDP-DATA! THEN EXIT THEN 2DROP ;

\ ---- Ports
: IN-NOW ( port -- byte )
 IS-SMS @ IF SMS-IN EXIT THEN
 255 AND DUP 128 < IF DROP 255 EXIT THEN
 DUP 192 < IF 1 AND IF VDP-STATUS@ ELSE VDP-DATA@ THEN EXIT THEN
 IS-SC @ IF 3 AND CASE 0 OF PPI-A ENDOF 1 OF PPI-B ENDOF 2 OF PPI-C ENDOF >R 255 R> ENDCASE EXIT THEN
 1 AND IF PAD-B @ 15 AND $F0 OR ELSE PAD-A @ THEN ;
: OUT-NOW ( byte port -- )
 IS-SMS @ IF SMS-OUT EXIT THEN
 255 AND DUP 64 < IF 2DROP EXIT THEN
 DUP 128 < IF DROP PSG-WRITE EXIT THEN
 DUP 192 < IF 1 AND IF VDP-CONTROL! ELSE VDP-DATA! THEN EXIT THEN
 IS-SC @ 0= IF 2DROP EXIT THEN
 3 AND CASE 0 OF PORT-A-OUT ! ENDOF 1 OF PORT-B-OUT ! ENDOF 2 OF PORT-C ! ENDOF 3 OF PPI-CONTROL ENDOF NIP ENDCASE ;
: SEGA-IN ( port -- byte ) 2 CYCLES +! IN-NOW -2 CYCLES +! ;
: SEGA-OUT ( byte port -- ) 2 CYCLES +! OUT-NOW -2 CYCLES +! ;

\ ---- The machine
VARIABLE FRAMES \ pictures since POWER
VARIABLE PAL? \ -1: a PAL machine, 313 lines of 228 T-states at 3546893 Hz (50 pictures a second); taken at power on
: TV-TIMES ( -- ) PAL? @ IF 313 3546893 ELSE 262 3579545 THEN TO CPU-HZ DUP TO LINES LINE-T * TO FRAME-T ;
: MACHINE-START ( -- ) \ power on with the cartridge in CART
 PROFILES-APPLY TV-TIMES IO-KIND @ 1 = IS-SC ! IO-KIND @ 2 = IS-SMS ! VDP-KIND @ 0<> SMS-VDP ! MEMORY-MAP PORTS-RESET ['] SEGA-IN PORT-IN-XT ! ['] SEGA-OUT PORT-OUT-XT !
 MAPPER-KIND @ 3 = IF CART-RAM 8192 ERASE THEN \ reproducible power-on contents of volatile CM RAM; not an asserted physical value
 WRAM 8192 ERASE 0 CART-RAM-USED ! KEYS-UP 0 RESET-BUTTON ! $FF IO-CONTROL ! 0 MEMORY-CONTROL ! 0 H-LATCH ! LC-POWER IS-SMS @ 0= PSG-POWER 0 PORT-C ! 0 PORT-A-OUT ! 0 PORT-B-OUT ! $9B PPI-MODE ! POWER-ON 255 BUS-BYTE ! VDP-POWER 0 FRAMES !
 IS-SMS @ IF $DFF0 R.SP ! THEN ; \ as the BIOS of the Master System (v1.3) leaves it: games of Europe need it
: CART-CLEAR ( -- ) CART CART-LIMIT 255 FILL 49152 CART-SIZE ! CART-RAM 32768 ERASE ;
: PAUSE ( -- ) CYCLES @ NMI-SET ;
: FRAME ( -- ) \ one picture in PIXELS, its sound in SAMPLES (SAMPLE# of them)
 VDP-FRAME-START 0 SAMPLE# ! FRAME-T RUN VDP-FRAME-END FRAME-T PSG-FRAME-END FRAME-T NEGATE CYCLES +! 1 FRAMES +! ;

PREVIOUS PREVIOUS DEFINITIONS BASE !
