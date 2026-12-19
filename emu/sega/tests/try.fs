\ Runs a game without a window or sound device and reports how it goes:
\ sigma emu/sega/tests/try.fs [--sg | --sc | --sms] [--pal] FILE [pictures [picture.ppm]]   (pictures: 3000 by default)
\ From picture 300 on, button 1 of pad 1 is held for 6 pictures in every 120, to get past the title. Every 250
\ pictures one line: the PC, how many dots changed since the last line, the lowest and highest sample of those
\ pictures. The last picture goes to picture.ppm when it is given. An error stops it and is shown.
: NO-PLAY-START ;
INCLUDE emu/sega/play.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
CREATE BEFORE MAX-PICTURE-BYTES ALLOT VARIABLE LOW VARIABLE HIGH
: CHANGED ( -- n ) 0 PICTURE-BYTES 0 DO PIXELS I + C@ BEFORE I + C@ <> - LOOP PIXELS BEFORE PICTURE-BYTES MOVE BEFORE PICTURE-BYTES + MAX-PICTURE-BYTES PICTURE-BYTES - ERASE ;
: SAMPLED ( -- ) \ the samples of this picture, signed
 SAMPLE# @ 0 ?DO SAMPLES I 2* + W@ DUP $8000 AND IF $10000 - THEN DUP LOW @ MIN LOW ! HIGH @ MAX HIGH ! LOOP ;
: .HEX ( n -- ) BASE @ >R HEX 0 <# # # # # #> TYPE R> BASE ! ;
: REPORT ( picture -- )
 ." picture " 5 .R ."   PC " R.PC @ .HEX ."   dots changed " CHANGED 6 .R ."   samples " LOW @ 6 .R HIGH @ 6 .R CR
 32767 LOW ! -32768 HIGH ! ;
CREATE PPM MAX-PICTURE-BYTES 3 * ALLOT
: PPM-WRITE ( c-addr u -- ) \ the picture in the colours of play.fs
 W/O BIN CREATE-FILE THROW >R S\" P6\n256 " R@ WRITE-FILE THROW
 BASE @ >R DECIMAL DISPLAY-LINES @ 0 <# #S #> R> BASE ! R@ WRITE-FILE THROW
 S\" \n255\n" R@ WRITE-FILE THROW
 IS-SMS @ IF SMS-RGB ELSE TMS-RGB THEN { rgb }
 PICTURE-BYTES 0 DO PIXELS I + C@ CELLS rgb + @ DUP 16 RSHIFT PPM I 3 * + C! DUP 8 RSHIFT 255 AND PPM I 3 * + 1+ C! 255 AND PPM I 3 * + 2 + C! LOOP
 PPM PICTURE-BYTES 3 * R@ WRITE-FILE THROW R> CLOSE-FILE THROW ;
: BUTTONS ( picture -- ) KEYS-UP DUP 300 < IF DROP EXIT THEN 120 MOD 6 < IF PAD-A @ 16 XOR PAD-A ! THEN ;
: TRY ( c-addr u pictures -- )
 >R LOAD-GAME MACHINE-START
 KIND @ CASE 0 OF ." SG-1000" ENDOF 1 OF ." SC-3000" ENDOF ." Mark III" ENDCASE ." , " CART-SIZE @ 1024 / . ." KiB" CR
 BEFORE MAX-PICTURE-BYTES ERASE 32767 LOW ! -32768 HIGH !
 R> 0 ?DO I BUTTONS FRAME SAMPLED I 1+ 250 MOD 0= IF I 1+ REPORT THEN LOOP ;
: MAIN ( -- )
 -1 CHOOSE-KIND FALSE PAL? ! NEXT-ARG BEGIN 2DUP OPTION? WHILE 2DROP NEXT-ARG REPEAT
 DUP 0= IF 2DROP ." sigma emu/sega/tests/try.fs [--sg | --sc | --sms] [--pal] FILE [pictures [picture.ppm]]" CR EXIT THEN
 NEXT-ARG DUP IF 0 0 2SWAP >NUMBER 2DROP D>S ELSE 2DROP 3000 THEN
 ['] TRY CATCH ?DUP IF ." stopped at PC " R.PC @ .HEX ." : " ERROR-TEXT CR EXIT THEN
 NEXT-ARG DUP IF PPM-WRITE ELSE 2DROP THEN ;
[UNDEFINED] NO-SEGA-TEST-START [IF] MAIN BYE [THEN]
