\ Checks that a saved state goes on as the machine would have gone on, with a game and without a window or sound:
\ sigma emu/sega/tests/state-try.fs [--sg | --sc | --sms] [--pal] FILE N M STATE
\ It runs N pictures, saves the state to the file STATE, and runs M more (the run "on"). Then it powers on, runs
\ N / 2 + 7 pictures of its own, loads STATE, and runs the same M (the run "back"). Each run gives a sum of all its
\ pictures and samples, and of all the parts of the state at its end. The line ends with "same" or "DIFFERENT".
\ sigma emu/sega/tests/state-try.fs [options] FILE load M STATE   loads the game and STATE in a new process and
\ gives the sum of the M pictures after it: the same as the run "on" of the line before.
\ Button 1 of pad 1 is pressed in 6 pictures of every 120 from picture 300 on (by FRAMES, so the same after a load),
\ and the pause button at picture 400.
: NO-PLAY-START ;
INCLUDE emu/sega/play.fs
ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
VARIABLE SUM-NOW VARIABLE FAILED \ the exit code is 1 when a run differs or stops
: MIX ( c-addr u -- ) SUM-NOW @ -ROT BOUNDS ?DO I C@ XOR $100000001B3 * LOOP SUM-NOW ! ;
: BUTTONS ( -- ) KEYS-UP FRAMES @ DUP 300 < IF DROP EXIT THEN DUP 400 = IF PAUSE THEN
 120 MOD 6 < IF PAD-A @ 16 XOR PAD-A ! THEN ;
: RUNS ( n -- ) 0 ?DO BUTTONS FRAME PIXELS PICTURE-BYTES MIX SAMPLES SAMPLE# @ 2* MIX LOOP ;
: SUMMED ( n -- sum ) $CBF29CE484222325 SUM-NOW ! RUNS STATE-AREA DUP PARTS-OUT PARTS-SIZE @ MIX SUM-NOW @ ;
: ARG# ( -- n ) NEXT-ARG 0 0 2SWAP >NUMBER 2DROP D>S ;
: STATE-AT ( -- ) NEXT-ARG DUP 1000 > IF BAD-SETTING THROW THEN DUP STATE-FILE# ! STATE-FILE SWAP MOVE ;
: .SUM ( n -- ) BASE @ >R HEX 0 <# 16 0 DO # LOOP #> TYPE R> BASE ! ;
: BOTH ( n m -- )
 { n m } n RUNS STATE-SAVE m SUMMED { on } MACHINE-START n 2/ 7 + RUNS STATE-LOAD m SUMMED { back }
 ." on " on .SUM ."  back " back .SUM on back = IF ."  same" ELSE ."  DIFFERENT" TRUE FAILED ! THEN CR ;
: AGAIN ( m -- ) STATE-LOAD SUMMED ." load " .SUM CR ;
: MAIN ( -- )
 -1 CHOOSE-KIND FALSE PAL? ! NEXT-ARG BEGIN 2DUP OPTION? WHILE 2DROP NEXT-ARG REPEAT
 LOAD-GAME MACHINE-START NEXT-ARG 2DUP S" load" COMPARE 0= IF 2DROP ARG# STATE-AT AGAIN EXIT THEN
 0 0 2SWAP >NUMBER 2DROP D>S ARG# STATE-AT BOTH ;
:NONAME ['] MAIN CATCH ?DUP IF ." stopped at PC " R.PC @ . ." : " ERROR-TEXT CR TRUE FAILED ! THEN ; EXECUTE
:NONAME FAILED @ IF -4599 THROW THEN ; EXECUTE BYE
