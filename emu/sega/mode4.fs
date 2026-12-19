\ The VDP of the Mark III and the Master System (315-5124), on top of tms9918.fs: mode 4, the line counter and its
\ interrupt, the V and H counters. Loaded by emu/sega/sega.fs; it works while SMS-VDP is set.
\ From Charles MacDonald's "Sega Master System VDP documentation" (2002) and the SMS Power pages "VDP Registers",
\ "Palette" and "Scanline counter". Times as in tms9918.fs: line L shows the state at T-state 228 * L + 32, and its
\ other events happen then too.
\ - Mode 4 is R0 bit 2 without R1 bit 4 (R1 bit 4 with it is the "invalid text mode", drawn as the text
\   mode in fixed colours: its own colours from CRAM, repeated tiles and scroll are not done). Only the
\   192 lines of the 315-5124.
\ - Background: the name table at (R2 bits 3-1) * $800, 32 x 28 words: bits 0-8 the pattern, 9 left-right, 10
\   upside down, 11 the second palette, 12 in front of the sprites. R2 bit 0 clear: bit 4 of the row is taken as 0.
\   A pattern is 32 bytes, 4 for each line, bit planes 0-3. R8 moves the picture right; the first R8 AND 7 dots of
\   the line are the backdrop. R0 bit 6: lines 0-15 are not moved sideways; R0 bit 7: the columns drawn 24-31 are
\   not moved up. R9, the line moved up to line 0, wraps at 224 and is taken at line 0 (a change in the picture
\   shows in the next one). R0 bit 5: dots 0-7 are the backdrop. The backdrop is colour 16 + R7.
\ - Sprites: 64. The Y of sprite n at SA + n, X and the pattern at SA + 128 + 2n, SA = (R5 bits 6-1) * $100; R5 bit
\   0 clear: the X and pattern at SA + 2n. Patterns at (R6 bit 2) * $2000; R1 bit 1 8 x 16 (bit 0 of the pattern
\   taken as 0), R1 bit 0 twice as large (on the 315-5124, of N sprites on a line only the first N-4 are wider; all are taller).
\   A sprite is on line L when (L - Y - 1) AND 255 < its height; Y = 208 ends the list. At most 8 on a line; a 9th
\   sets bit 6 of the status. Two opaque dots of sprites at the same place on the screen set bit 5. R0 bit 3: X - 8.
\   They do not wrap at the sides. A sprite dot is colour 16-31, drawn unless the background is in front there
\   with a colour other than 0 of its pattern. The first sprite on the line is in front.
\ - Frame interrupt: status bit 7 is set at line 193 ($C1, the table of section 12; section 4 says the first line
\   after the screen). Line counter: lines 0-192 count it down; from 0 it
\   becomes R10 and the line interrupt is pending until the status is read; lines 193-261 load it with R10.
\   INT is active while (bit 7 and R1 bit 5) or (pending and R0 bit 4).
\ VDP-KIND 1 preserves the existing early approximation; 3 adds R3/R4/R6 masks.
\ VDP-KIND 2 uses the later mode table, unmasked addresses, full sprite widening and extended tilemaps.
\ DISPLAY-LINES is frame-latched (project approximation); NTSC240 is rejected.
\ Not done: sprite #0 in the dots left by R8.

VARIABLE VSCROLL \ R9 as line 0 took it
VARIABLE LC VARIABLE LC-NEXT \ the line counter, the first line whose event has not happened
CREATE BG 288 ALLOT CREATE FRONT 288 ALLOT \ for dots -8 to 279: the colour 0-31, 255 where the background is in front
CREATE EXPAND-R 256 CELLS ALLOT \ as EXPAND, bit 0 first
:NONAME 256 0 DO 0 8 0 DO J 1 I LSHIFT AND IF 255 I 8 * LSHIFT OR THEN LOOP EXPAND-R I CELLS + ! LOOP ; EXECUTE
$0101010101010101 CONSTANT ONES
: BACKDROP4 ( -- colour ) 7 R@V 15 AND 16 + ;
: PLANES ( address table -- colours opaque ) \ 8 dots of 4 bit planes
 { a t } a C@ CELLS t + @ a 1+ C@ CELLS t + @ a 2 + C@ CELLS t + @ a 3 + C@ CELLS t + @ { p0 p1 p2 p3 }
 p0 ONES AND p1 ONES 2* AND OR p2 ONES 4 * AND OR p3 ONES 8 * AND OR p0 p1 OR p2 OR p3 OR ;
: BG-PLANES ( address table -- colours opaque )
 VDP-KIND @ 3 <> IF VRAM ROT + SWAP PLANES EXIT THEN
 { a t } a 3 R@V 6 LSHIFT 63 OR AND { lo } a 4 R@V 7 AND 11 LSHIFT 2047 OR AND { hi }
 lo V@ CELLS t + @ lo 1+ V@ CELLS t + @ hi 2 + V@ CELLS t + @ hi 3 + V@ CELLS t + @ { p0 p1 p2 p3 }
 p0 ONES AND p1 ONES 2* AND OR p2 ONES 4 * AND OR p3 ONES 8 * AND OR p0 p1 OR p2 OR p3 OR ;
: SPRITE-PATTERN ( address -- address )
 VDP-KIND @ 3 = IF 6 R@V 3 AND 11 LSHIFT $27FF OR AND THEN ;
: BACKGROUND ( line -- )
 { line } 8 R@V 0 R@V 64 AND line 16 < AND IF DROP 0 THEN { hs } hs 7 AND { fine }
 2 R@V { r2 } DISPLAY-LINES @ 192 = IF r2 14 AND 10 LSHIFT ELSE r2 12 AND 10 LSHIFT $700 + THEN { names } BG 8 + fine BACKDROP4 FILL FRONT 8 + fine ERASE
 32 0 DO
  0 R@V 128 AND I 23 > AND IF line ELSE line VSCROLL @ + DISPLAY-LINES @ 192 = IF 224 ELSE 256 THEN MOD THEN { y }
  y 3 RSHIFT 6 LSHIFT r2 1 AND 0= LATE-VDP? 0= AND IF 1023 AND THEN names + I hs 3 RSHIFT - 31 AND 2* + VRAM +
  DUP C@ SWAP 1+ C@ 8 LSHIFT OR { e }
  e 511 AND 5 LSHIFT y 7 AND e 1024 AND IF 7 XOR THEN 2 LSHIFT + e 512 AND IF EXPAND-R ELSE EXPAND THEN BG-PLANES
  e 4096 AND 0= IF DROP 0 THEN FRONT 8 + fine + I 8 * + !
  e 2048 AND IF ONES 16 * OR THEN BG 8 + fine + I 8 * + ! LOOP ;
CREATE ON8 8 CELLS ALLOT VARIABLE ON8# \ the sprites on the line
VARIABLE COL-AT VARIABLE OVR-AT \ when the collision and the overflow bits of the status are set; NEVER: not to come
VARIABLE COL-LINE \ the T-state of the last line with a collision, NEVER for none
VARIABLE SPRITE-T \ the T-state of the line whose sprites are looked at
VARIABLE BORDER? \ a line of the border: its sprites only collide
VARIABLE UNSHOWN? \ the display is off: the sprites of a line only overflow
24 CONSTANT COL-LATE 0 CONSTANT OVR-LATE \ T-states after the line (the collision: and after the dot, 3 dots in 2 T)
: COL-TIME ( x -- t ) 2* 3 / COL-LINE @ + COL-LATE + ;
CREATE COL-DOTS 256 ALLOT \ the dots of line COL-LINE where sprites collided: only its collisions can still be to come
: COLLIDED ( x -- )
 SPRITE-T @ COL-LINE @ <> IF COL-DOTS 256 ERASE SPRITE-T @ COL-LINE ! THEN
 1 OVER COL-DOTS + C! COL-TIME COL-AT @ MIN COL-AT ! ;
: COL-NEXT ( t -- ) \ after a read at t: the first collision still to come, or NEVER
 NEVER COL-AT ! COL-LINE @ NEVER = IF DROP EXIT THEN
 256 0 DO COL-DOTS I + C@ IF I COL-TIME 2DUP < IF COL-AT ! DROP UNLOOP EXIT THEN DROP THEN LOOP DROP ;
: DOT4 ( x colour -- ) \ one dot of a sprite
 OVER 256 U< 0= IF 2DROP EXIT THEN
 OVER SEEN + DUP C@ IF 2DROP COLLIDED EXIT THEN 1 SWAP C!
 OVER FRONT 8 + + C@ IF 2DROP EXIT THEN 16 + SWAP BG 8 + + C! ;
: SPRITES4 ( line -- )
 { line } 5 R@V 126 AND 7 LSHIFT { sa } 1 R@V 2 AND IF 16 ELSE 8 THEN 1 R@V 1 AND LSHIFT { height } 0 ON8# !
 64 0 DO sa I + VRAM + C@ DUP 208 = DISPLAY-LINES @ 192 = AND IF DROP LEAVE THEN
  1+ line SWAP - 255 AND height < IF ON8# @ 8 = IF BORDER? @ 0= IF SPRITE-T @ OVR-LATE + OVR-AT @ MIN OVR-AT ! THEN LEAVE THEN
   I ON8 ON8# @ CELLS + ! 1 ON8# +! THEN LOOP
 ON8# @ 0= UNSHOWN? @ OR IF EXIT THEN SEEN 256 ERASE
 ON8# @ 0 DO ON8 I CELLS + @ { n }
  sa n + VRAM + C@ 1+ line SWAP - 255 AND 1 R@V 1 AND RSHIFT { row }
  LATE-VDP? IF 128 ELSE 5 R@V 1 AND 7 LSHIFT THEN sa + n 2* + VRAM + { xa }
  xa C@ 0 R@V 8 AND IF 8 - THEN { x } 1 R@V 1 AND I ON8# @ 4 - < LATE-VDP? OR AND { wide }
  xa 1+ C@ 1 R@V 2 AND IF 254 AND THEN 5 LSHIFT row 2 LSHIFT + 6 R@V 4 AND 11 LSHIFT + SPRITE-PATTERN VRAM + EXPAND PLANES DROP { c }
  8 0 DO c I 8 * RSHIFT 15 AND ?DUP IF { colour }
    wide IF x I 2* + DUP colour DOT4 1+ colour DOT4 ELSE x I + colour DOT4 THEN THEN LOOP
 LOOP ;
: (MODE4-LINE) ( line -- )
 { line } 1 R@V 64 AND IF line BACKGROUND line LINE-T * LINE-AT + SPRITE-T ! FALSE BORDER? ! line SPRITES4 0 R@V 32 AND IF BG 8 + 8 BACKDROP4 FILL THEN
 ELSE line LINE-T * LINE-AT + SPRITE-T ! FALSE BORDER? ! TRUE UNSHOWN? ! line SPRITES4 FALSE UNSHOWN? !
  BG 8 + 256 BACKDROP4 FILL THEN
 line 256 * PIXELS + BG 8 + 256 0 DO DUP I + C@ CRAM + C@ 63 AND 2 PICK I + C! LOOP 2DROP ;
' (MODE4-LINE) IS MODE4-LINE
:NONAME ( -- ) 9 R@V VSCROLL ! ; IS VSCROLL-LATCH

\ ---- The line counter
: V-OF ( line -- v ) \ the V counter of a line: NTSC 0-218, then 213-255; PAL 0-242, then 186-255
 LINES 262 = IF DISPLAY-LINES @ 224 = IF 234 ELSE 218 THEN >R DUP R> > IF 6 - THEN
 ELSE DISPLAY-LINES @ 224 = IF DUP 258 > IF 57 - THEN 255 AND
 ELSE DISPLAY-LINES @ 240 = IF DUP 266 > IF 57 - THEN 255 AND
 ELSE DUP 242 > IF 57 - THEN THEN THEN THEN ;
: BORDER-SPRITES ( line -- ) \ the sprites on a line of the border, by the V counter: collisions (SMS VDP Test)
 MODE4? 1 R@V 64 AND 0<> AND 0= IF DROP EXIT THEN
 DUP LINE-T * LINE-AT + SPRITE-T ! TRUE BORDER? ! V-OF SPRITES4 FALSE BORDER? ! ;
:NONAME ( t -- ) \ the events of the lines that start at or before t
 BEGIN LC-NEXT @ LINES < WHILE DUP LC-NEXT @ LINE-T * LINE-AT + < IF DROP EXIT THEN
  LC-NEXT @ DISPLAY-LINES @ 1+ < IF
   LC @ 0= IF 10 R@V LC ! LINE-PENDING @ NEVER = IF LC-NEXT @ LINE-T * LINE-AT + LINE-PENDING ! THEN
   ELSE -1 LC +! THEN
  ELSE 10 R@V LC ! THEN LC-NEXT @ DISPLAY-LINES @ >= IF LC-NEXT @ BORDER-SPRITES THEN 1 LC-NEXT +! REPEAT DROP ; IS LINES-NOW
:NONAME ( -- t ) \ when the line interrupt is pending, or will be in this picture
 LINE-PENDING @ NEVER < IF LINE-PENDING @ EXIT THEN
 LC-NEXT @ DUP DISPLAY-LINES @ 1+ < IF LC @ + DUP DISPLAY-LINES @ 1+ < IF LINE-T * LINE-AT + EXIT THEN THEN DROP NEVER ; IS LINE-INT-AT
:NONAME ( t -- bits ) \ the bits that are due, which the read clears
 { t } 0 COL-AT @ t > 0= IF 32 OR t COL-NEXT THEN OVR-AT @ t > 0= IF 64 OR NEVER OVR-AT ! THEN ; IS LATE-BITS
:NONAME ( -- ) 0 LC-NEXT !
 COL-AT @ NEVER < IF FRAME-T NEGATE COL-AT +! THEN OVR-AT @ NEVER < IF FRAME-T NEGATE OVR-AT +! THEN
 COL-LINE @ NEVER < IF FRAME-T NEGATE COL-LINE +! THEN ; IS VDP-FRAME-HOOK
: LC-POWER ( -- ) 0 LC ! 0 LC-NEXT ! 0 VSCROLL ! NEVER COL-AT ! NEVER OVR-AT ! NEVER COL-LINE ! ;

\ ---- The counters: $7E and $7F
: LINE-NOW ( t -- line ) FRAME-T + LINE-AT - LINE-T / LINES MOD ;
: V-COUNTER ( t -- byte ) LINE-NOW V-OF ;
48 CONSTANT H-ORIGIN \ the T-state of a line at which the H counter is 0
: H-COUNTER ( t -- byte ) \ 3 steps in 4 T-states: $00-$93, then $E9-$FF
 H-ORIGIN - LINE-T + LINE-T MOD 3 * 2 + 4 / DUP 147 > IF 85 + THEN ;
