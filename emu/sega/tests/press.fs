\ Runs a program without a window or sound device, pressing buttons at given pictures, and writes the last picture:
\ sigma emu/sega/tests/press.fs [--sg | --sc | --sms] [--pal] FILE PICTURES OUT.ppm [N:KEY ...]
\ N:KEY holds KEY from picture N for 6 pictures. KEY: u d l r (pad 1 directions), 1 2 (its buttons), p (the pause
\ button), R (the reset button of the Master System). For the tests of others (test ROMs) that are driven by pads.
: NO-PLAY-START ;
INCLUDE emu/sega/play.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
CREATE PRESSES 64 2* CELLS ALLOT VARIABLE PRESSES#
: PRESS+ ( c-addr u -- ) \ N:KEY
 2DUP [CHAR] : SCAN DUP 2 <> IF 2DROP 2DROP BAD-SETTING THROW THEN DROP 1+ C@ >R
 2 - 0 0 2SWAP >NUMBER NIP IF BAD-SETTING THROW THEN D>S R>
 PRESSES# @ 64 < 0= IF BAD-SETTING THROW THEN PRESSES PRESSES# @ 2* CELLS + 2! 1 PRESSES# +! ; \ at most 64
: HELD ( picture -- mask ) \ bit per key, in the order u d l r 1 2 p R
 0 PRESSES# @ 0 ?DO PRESSES I 2* CELLS + 2@ { at key } OVER at DUP 6 + WITHIN IF
  S" udlr12pR" 0 DO DUP I + C@ key = IF 1 I LSHIFT ROT OR SWAP THEN LOOP DROP THEN LOOP NIP ;
: PUT ( mask -- ) \ into the pads; p only when it starts
 KEYS-UP DUP 63 AND 255 XOR PAD-A ! DUP 128 AND 0<> IS-SMS @ AND RESET-BUTTON ! DROP ;
CREATE PPM MAX-PICTURE-BYTES 3 * ALLOT
: PPM-WRITE ( c-addr u -- ) \ the picture in the colours of play.fs
 W/O BIN CREATE-FILE THROW >R S\" P6\n256 " R@ WRITE-FILE THROW
 BASE @ >R DECIMAL DISPLAY-LINES @ 0 <# #S #> R> BASE ! R@ WRITE-FILE THROW
 S\" \n255\n" R@ WRITE-FILE THROW
 IS-SMS @ IF SMS-RGB ELSE TMS-RGB THEN { rgb }
 PICTURE-BYTES 0 DO PIXELS I + C@ CELLS rgb + @ DUP 16 RSHIFT PPM I 3 * + C! DUP 8 RSHIFT 255 AND PPM I 3 * + 1+ C! 255 AND PPM I 3 * + 2 + C! LOOP
 PPM PICTURE-BYTES 3 * R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;
CREATE OUT-NAME 1024 ALLOT VARIABLE OUT-NAME#
: RUN-PRESSING ( c-addr u pictures -- )
 >R LOAD-GAME MACHINE-START 0 R> 0 ?DO \ the mask of the picture before
  I HELD DUP PUT TUCK SWAP 64 AND 0= SWAP 64 AND 0<> AND IF PAUSE THEN FRAME LOOP
 DROP OUT-NAME OUT-NAME# @ PPM-WRITE ;
: MAIN ( -- )
 -1 CHOOSE-KIND FALSE PAL? ! 0 PRESSES# ! NEXT-ARG BEGIN 2DUP OPTION? WHILE 2DROP NEXT-ARG REPEAT
 DUP 0= IF 2DROP ." sigma emu/sega/tests/press.fs [--sg | --sc | --sms] [--pal] FILE PICTURES OUT.ppm [N:KEY ...]" CR EXIT THEN
 NEXT-ARG 0 0 2SWAP >NUMBER 2DROP D>S
 NEXT-ARG DUP OUT-NAME# ! OUT-NAME SWAP MOVE
 BEGIN NEXT-ARG DUP WHILE ['] PRESS+ CATCH IF 2DROP ." N:KEY, with KEY one of u d l r 1 2 p R" CR EXIT THEN REPEAT 2DROP
 ['] RUN-PRESSING CATCH ?DUP IF ." stopped at PC " R.PC @ . ." : " ERROR-TEXT CR THEN ;
[UNDEFINED] NO-SEGA-TEST-START [IF] MAIN BYE [THEN]
