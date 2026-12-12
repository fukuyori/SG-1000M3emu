\ The speed of the machine without a window or sound device: sigma emu/sega/bench/speed.fs [--sg | --sc | --sms] [--pal] FILE
\ Runs 300 pictures to get past the start (button 1 held now and then, as in tests/try.fs), then times 600 more
\ (about 10 seconds of a real machine) and prints the time a picture took. A real picture lasts 16.69 ms (PAL 20.12).
: NO-PLAY-START ;
INCLUDE emu/sega/play.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
: BUTTONS ( picture -- ) KEYS-UP 120 MOD 6 < IF PAD-A @ 16 XOR PAD-A ! THEN ;
: RUN-SOME ( from to -- ) SWAP ?DO I BUTTONS FRAME LOOP ;
: SPEED ( c-addr u -- )
 LOAD-GAME MACHINE-START 0 300 RUN-SOME UTIME DROP 300 900 RUN-SOME UTIME DROP SWAP - { us }
 ." 600 pictures: " us 1000 / . ." ms, " us 600 / 10 / 100 /MOD 0 .R [CHAR] . EMIT 0 <# # # #> TYPE ."  ms a picture" CR ;
: MAIN ( -- )
 -1 CHOOSE-KIND FALSE PAL? ! NEXT-ARG BEGIN 2DUP OPTION? WHILE 2DROP NEXT-ARG REPEAT
 DUP 0= IF 2DROP ." sigma emu/sega/bench/speed.fs [--sg | --sc | --sms] FILE" CR EXIT THEN
 ['] SPEED CATCH ?DUP IF ." stopped: " ERROR-TEXT CR THEN ;
MAIN BYE
