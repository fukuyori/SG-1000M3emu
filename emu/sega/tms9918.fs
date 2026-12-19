\ The TMS9918A of the SG-1000 and the SC-3000: 16 KiB of VRAM, the registers, the status, the four modes and the
\ sprites; loaded by emu/sega/sega.fs into the vocabulary SEGA. The picture is the 256 x 192 dots of the screen,
\ each a colour 0-15 (0 black, as the backdrop 0 shows).
\ Times, in T-states of the Z80 from the start of the picture (NTSC: 262 lines of 228): line L of the screen
\ (0-191) and its sprites show the VRAM and the registers as they are at T-state 228 * L + 32; a write at that
\ T-state or later is seen in the next picture. The TMS9918A data sheet gives no times inside a line, so changes in
\ the middle of a line are not shown there. The 32 is more than the last instruction of a picture can go past its
\ end, so that what it writes is seen in line 0 of the next. F is set at the end of the last line of the screen,
\ T-state 43776.
\ From the TI data sheet (1982) and Sean Young's "TMS9918A" (SMS Power):
\ - Status: F (128), 5S (64), C (32), the fifth sprite number (0-31). A read gives it and clears F, 5S and C.
\ - 5S and the number are set by a fifth sprite on a line only while F is 0. A line without a fifth sprite sets the
\   number only while 5S is 0: to the last sprite looked at, the first one with Y = 208, or 31.
\ - C: two of the sprites shown on a line (at most 4) have a dot of their pattern at the same place, transparent
\   (colour 0) or not, also off the screen at the sides.
\ - Multicolour: the high 4 bits of a byte are the left block (Figure 2-15 of the data sheet).
\ - Modes: M1 (R1 bit 4) text, M2 (R0 bit 1) Graphics II, M3 (R1 bit 3) multicolour. M1 with M3 shows bars of
\   4 dots of the text colour and 2 of the backdrop; M1 with M2 is text; M2 with M3 is multicolour.
\ - Not done: the 4K setting of R1 bit 7 (16 KiB always), the external video of R0 bit 0, the time a VRAM access
\   takes (the CPU never has to wait).
\ With SMS-VDP set, the same words are the VDP of the Mark III and the Master System (315-5124): emu/sega/mode4.fs
\ gives it mode 4, the colour RAM, the line interrupt and the times of its lines; in the old modes it draws as the
\ TMS9918A, in the colours of LEGACY.

CREATE VRAM 16384 ALLOT
CREATE VDP-REGS 16 ALLOT
VARIABLE SMS-VDP \ -1: the VDP of the Mark III and the Master System
CREATE CRAM 32 ALLOT \ its colours: bits 5-4 blue, 3-2 green, 1-0 red
VARIABLE VDP-CODE \ the code of the last pair: 3 makes data writes go to CRAM
VARIABLE VDP-ADDR   \ 14 bits
VARIABLE VDP-LATCH  \ -1 after the first byte of a pair
VARIABLE VDP-BUFFER \ the byte read ahead
VARIABLE VDP-STATUS \ 5S, C and the number; F is F-AT
228 CONSTANT LINE-T
262 VALUE LINES \ 313 in PAL (sega.fs: PAL!)
LINE-T LINES * VALUE FRAME-T
LINE-T 192 * VALUE F-T \ the T-state at which F is set: on the Mark III that of line 193 (mode4.fs)
32 CONSTANT LINE-AT \ the T-state of a line at which it is drawn
2 CONSTANT FRAME-LATE 3 CONSTANT LINE-LATE \ Mark III: the frame and the line interrupt come so late after their events
VARIABLE LINE-PENDING \ the T-state at which the line interrupt became pending, NEVER when it is not (mode4.fs)
VARIABLE F-AT \ the T-state at which F is set (or was, when it is not after CYCLES); never sooner than the read
: R@V ( n -- byte ) VDP-REGS + C@ ;

\ ---- The picture
VARIABLE VDP-KIND \ 0 TMS, 1 compatible early, 2 late, 3 masked early
61440 CONSTANT MAX-PICTURE-BYTES
VARIABLE DISPLAY-LINES 192 DISPLAY-LINES !
: PICTURE-BYTES ( -- n ) DISPLAY-LINES @ 256 * ;
CREATE PIXELS MAX-PICTURE-BYTES ALLOT
-4624 CONSTANT UNSUPPORTED-VDP-MODE
: LATE-VDP? ( -- flag ) VDP-KIND @ 2 = ;
: REQUESTED-LINES ( -- n )
 LATE-VDP? 0 R@V 6 AND 6 = AND IF
  1 R@V 24 AND DUP 16 = IF DROP 224 EXIT THEN 8 = IF 240 EXIT THEN
 THEN 192 ;
: DISPLAY-TIMES ( -- )
 DISPLAY-LINES @ SMS-VDP @ IF 1+ LINE-T * LINE-AT + ELSE LINE-T * THEN TO F-T ;
CREATE EXPAND 256 CELLS ALLOT \ the 8 bits of a byte as 8 bytes of 255 or 0, bit 7 first
:NONAME 256 0 DO 0 8 0 DO J 128 I RSHIFT AND IF 255 I 8 * LSHIFT OR THEN LOOP EXPAND I CELLS + ! LOOP ; EXECUTE
: EIGHT ( byte -- cell ) $0101010101010101 * ;
: BACKDROP ( -- colour ) 7 R@V 15 AND ;
: SHOWN ( colour -- colour ) ?DUP 0= IF BACKDROP THEN ; \ 0 is transparent
: TWO ( pattern fg bg -- cell ) SHOWN EIGHT SWAP SHOWN EIGHT OVER XOR ROT CELLS EXPAND + @ AND XOR ;
: V@ ( address -- byte ) 16383 AND VRAM + C@ ;
: NAMES ( -- address ) 2 R@V 15 AND 10 LSHIFT ;
: COLOURS ( -- address ) 3 R@V 6 LSHIFT ;
: PATTERNS ( -- address ) 4 R@V 7 AND 11 LSHIFT ;
: BORDERS ( row -- ) BACKDROP EIGHT SWAP 2DUP ! 248 + ! ;
: GRAPHICS-1 ( row line -- )
 { row line } NAMES line 3 RSHIFT 5 LSHIFT + { at }
 32 0 DO at I + V@ { name } name 3 LSHIFT PATTERNS + line 7 AND + V@
  COLOURS name 3 RSHIFT + V@ DUP 4 RSHIFT SWAP 15 AND TWO row I 8 * + ! LOOP ;
: GRAPHICS-2 ( row line -- )
 { row line } NAMES line 3 RSHIFT 5 LSHIFT + { at } line 6 RSHIFT 8 LSHIFT { third }
 4 R@V 3 AND 8 LSHIFT 255 OR { pmask } 3 R@V 127 AND 3 LSHIFT 7 OR { cmask }
 4 R@V 4 AND 11 LSHIFT line 7 AND + { pbase } 3 R@V 128 AND 6 LSHIFT line 7 AND + { cbase }
 32 0 DO at I + V@ third + { name } name pmask AND 3 LSHIFT pbase + V@
  name cmask AND 3 LSHIFT cbase + V@ DUP 4 RSHIFT SWAP 15 AND TWO row I 8 * + ! LOOP ;
: MULTICOLOUR ( row line -- )
 { row line } NAMES line 3 RSHIFT 5 LSHIFT + { at } PATTERNS line 3 RSHIFT 3 AND 2* + line 2 RSHIFT 1 AND + { base }
 32 0 DO at I + V@ 3 LSHIFT base + V@ DUP 4 RSHIFT SHOWN EIGHT $FFFFFFFF AND
  SWAP 15 AND SHOWN EIGHT $FFFFFFFF00000000 AND OR row I 8 * + ! LOOP ;
: TEXT ( row line -- )
 { row line } NAMES line 3 RSHIFT 40 * + { at } PATTERNS line 7 AND + { base } 7 R@V 4 RSHIFT { fg }
 40 0 DO at I + V@ 3 LSHIFT base + V@ fg 0 TWO row I 6 * + 8 + ! LOOP row BORDERS ;
: BARS ( row -- ) \ M1 and M3
 { row } 7 R@V 4 RSHIFT SHOWN EIGHT $FFFFFFFF AND BACKDROP EIGHT $FFFFFFFF00000000 AND OR
 40 0 DO DUP row I 6 * + 8 + ! LOOP DROP row BORDERS ;

\ ---- Sprites
CREATE ON-LINE 4 CELLS ALLOT VARIABLE ON-LINE# \ the numbers of the sprites shown on the line
CREATE SEEN 320 ALLOT \ for each dot from -32 to 287: 1 a sprite has a dot there, 2 one is drawn there
: F-SET? ( t -- flag ) F-AT @ < 0= ;
: SPRITE-TABLE ( -- address ) 5 R@V 127 AND 7 LSHIFT ;
: SPRITE-HEIGHT ( -- n ) 1 R@V 2 AND IF 16 ELSE 8 THEN 1 R@V 1 AND LSHIFT ;
: FIND-SPRITES ( line -- ) \ the sprites shown on it, the fifth sprite
 0 ON-LINE# ! SPRITE-HEIGHT { line height } SPRITE-TABLE { table } 31 { last }
 32 0 DO table I 4 * + V@ DUP 208 = IF DROP I TO last LEAVE THEN
  1+ line SWAP - 255 AND height < IF
   ON-LINE# @ 4 = IF VDP-STATUS @ 64 AND 0= line LINE-T * LINE-AT + F-SET? 0= AND IF VDP-STATUS @ $E0 AND I OR 64 OR VDP-STATUS ! THEN
    -1 TO last LEAVE THEN
   I ON-LINE ON-LINE# @ CELLS + ! 1 ON-LINE# +! THEN LOOP
 last 0< 0= VDP-STATUS @ 64 AND 0= AND IF VDP-STATUS @ $E0 AND last OR VDP-STATUS ! THEN ;
: SPRITE-DOT ( row x colour -- ) \ x from -32
 { row x colour } SEEN x + 32 + DUP C@ DUP 1 AND IF VDP-STATUS @ 32 OR VDP-STATUS ! THEN
 colour IF DUP 2 AND 0= x 256 U< AND IF 2 OR colour row x + C! THEN THEN 1 OR SWAP C! ;
: DRAW-SPRITE ( row line n -- )
 SPRITE-TABLE SWAP 4 * + { row line at } at V@ 1+ line SWAP - 255 AND 1 R@V 1 AND RSHIFT { y }
 at 1+ V@ at 3 + V@ DUP 128 AND IF SWAP 32 - SWAP THEN 15 AND { x colour }
 6 R@V 7 AND 11 LSHIFT at 2 + V@ 1 R@V 2 AND IF 252 AND THEN 3 LSHIFT + y + { pat }
 pat V@ 8 LSHIFT 1 R@V 2 AND IF pat 16 + V@ OR 16 ELSE 8 THEN { bits width } 1 R@V 1 AND { mag }
 width 0 DO bits 32768 I RSHIFT AND IF
   mag IF row x I 2* + colour SPRITE-DOT row x I 2* + 1+ colour SPRITE-DOT ELSE row x I + colour SPRITE-DOT THEN
  THEN LOOP ;
: SPRITES ( row line -- )
 { row line } line FIND-SPRITES ON-LINE# @ 0= IF EXIT THEN SEEN 320 ERASE
 ON-LINE# @ 0 DO row line ON-LINE I CELLS + @ DRAW-SPRITE LOOP ;

: TMS-LINE ( line -- )
 { line } line 256 * PIXELS + { row }
 1 R@V 64 AND 0= IF row 256 BACKDROP FILL EXIT THEN
 1 R@V 16 AND IF 1 R@V 8 AND IF row BARS ELSE row line TEXT THEN EXIT THEN
 1 R@V 8 AND IF row line MULTICOLOUR ELSE 0 R@V 2 AND IF row line GRAPHICS-2 ELSE row line GRAPHICS-1 THEN THEN
 row line SPRITES ;
\ The colours of the TMS9918A modes on the Mark III (SMS Power, "Palette"): 6-bit colours as in CRAM
CREATE LEGACY $00 C, $00 C, $08 C, $0C C, $10 C, $30 C, $01 C, $3C C, $02 C, $03 C, $05 C, $0F C, $04 C, $33 C, $15 C, $3F C,
DEFER LATE-BITS ( t -- bits ) :NONAME DROP 0 ; IS LATE-BITS \ mode4.fs: collision and overflow, when they are due
DEFER MODE4-LINE ( line -- ) DEFER LINES-NOW ( t -- ) DEFER LINE-INT-AT ( -- t ) DEFER VSCROLL-LATCH ( -- )
: MODE4? ( -- flag ) SMS-VDP @ 0 R@V 4 AND 0<> AND
 LATE-VDP? 0 R@V 2 AND 0<> AND IF TRUE ELSE 1 R@V 16 AND 0= THEN AND ; \ late R0.1 admits all four R1.3/R1.4 combinations
: DRAW-LINE ( line -- )
 SMS-VDP @ 0= IF TMS-LINE EXIT THEN DUP 0= IF VSCROLL-LATCH THEN MODE4? IF MODE4-LINE EXIT THEN
 DUP TMS-LINE 256 * PIXELS + 256 OVER + SWAP DO I C@ LEGACY + C@ I C! LOOP ;
VARIABLE NEXT-LINE \ the first line not drawn
: VDP-NOW ( t -- ) \ draw the lines that start at or before this T-state
 SMS-VDP @ IF DUP LINES-NOW THEN BEGIN NEXT-LINE @ DISPLAY-LINES @ < WHILE DUP NEXT-LINE @ LINE-T * LINE-AT + < IF DROP EXIT THEN NEXT-LINE @ DRAW-LINE 1 NEXT-LINE +! REPEAT DROP ;

\ ---- The ports, at the T-state CYCLES
: INT-UPDATE ( -- )
 1 R@V 32 AND IF F-AT @ SMS-VDP @ IF FRAME-LATE + THEN ELSE NEVER THEN SMS-VDP @ IF 0 R@V 16 AND IF LINE-INT-AT LINE-LATE + MIN THEN THEN NEVER INT-SET ;
: VDP-STATUS@ ( -- byte )
 CYCLES @ DUP VDP-NOW DUP F-SET? 128 AND SWAP LATE-BITS OR VDP-STATUS @ OR 0 VDP-LATCH !
 CYCLES @ DUP F-SET? IF F-T < IF F-T ELSE F-T FRAME-T + THEN F-AT ! ELSE DROP THEN \ the next F
 VDP-STATUS @ 31 AND VDP-STATUS ! NEVER LINE-PENDING ! INT-UPDATE ;
: VDP-DATA@ ( -- byte )
 0 VDP-LATCH ! VDP-BUFFER @ VDP-ADDR @ DUP VRAM + C@ VDP-BUFFER ! 1+ 16383 AND VDP-ADDR ! ;
: VDP-DATA! ( byte -- )
 0 VDP-LATCH ! CYCLES @ VDP-NOW DUP VDP-BUFFER ! VDP-ADDR @ DUP >R
 SMS-VDP @ VDP-CODE @ 3 = AND IF 31 AND CRAM ELSE VRAM THEN + C! R> 1+ 16383 AND VDP-ADDR ! ;
VARIABLE VDP-LOW
: SMS-CONTROL ( byte -- ) \ the second byte on the Mark III: the address and the code, then by the code
 DUP 63 AND 8 LSHIFT VDP-LOW @ OR VDP-ADDR ! DUP 6 RSHIFT DUP VDP-CODE ! CASE
  0 OF DROP VDP-ADDR @ DUP VRAM + C@ VDP-BUFFER ! 1+ 16383 AND VDP-ADDR ! ENDOF
  2 OF CYCLES @ VDP-NOW 15 AND DUP 11 < IF VDP-LOW @ SWAP VDP-REGS + C! ELSE DROP THEN INT-UPDATE ENDOF
  NIP ENDCASE ;
: VDP-CONTROL! ( byte -- )
 VDP-LATCH @ 0= IF DUP VDP-LOW ! VDP-ADDR @ $3F00 AND OR VDP-ADDR ! -1 VDP-LATCH ! EXIT THEN
 0 VDP-LATCH ! SMS-VDP @ IF SMS-CONTROL EXIT THEN
 DUP 128 AND IF CYCLES @ VDP-NOW VDP-LOW @ SWAP 7 AND VDP-REGS + C! INT-UPDATE EXIT THEN
 DUP 63 AND 8 LSHIFT VDP-LOW @ OR VDP-ADDR !
 64 AND 0= IF VDP-ADDR @ DUP VRAM + C@ VDP-BUFFER ! 1+ 16383 AND VDP-ADDR ! THEN ;

: VDP-POWER ( -- )
 VRAM 16384 ERASE VDP-REGS 16 ERASE CRAM 32 ERASE 0 VDP-CODE ! NEVER LINE-PENDING ! 0 VDP-ADDR ! 0 VDP-LATCH ! 0 VDP-BUFFER ! 0 VDP-STATUS ! 0 VDP-LOW !
 192 DISPLAY-LINES ! DISPLAY-TIMES F-T F-AT ! 0 NEXT-LINE ! PIXELS MAX-PICTURE-BYTES ERASE INT-UPDATE ;
\ Height changes are a project approximation, sampled before CPU execution of a frame.
: VDP-FRAME-START ( -- )
 REQUESTED-LINES DUP 240 = LINES 262 = AND IF DROP UNSUPPORTED-VDP-MODE THROW THEN
 DUP DISPLAY-LINES @ <> IF DISPLAY-LINES ! DISPLAY-TIMES
  F-AT @ CYCLES @ > IF F-T F-AT ! THEN INT-UPDATE ELSE DROP THEN ;
DEFER VDP-FRAME-HOOK ( -- ) ' NOOP IS VDP-FRAME-HOOK \ mode4.fs: the line counter starts again
: VDP-FRAME-END ( -- ) \ after the picture: the lines left, and the times of the next one
 FRAME-T VDP-NOW 0 NEXT-LINE ! FRAME-T NEGATE F-AT +! LINE-PENDING @ NEVER < IF FRAME-T NEGATE LINE-PENDING +! THEN
 VDP-FRAME-HOOK INT-UPDATE ;
