\ The player (play.fs) with a scripted clock, keyboard, window, gamepads and sound device. Run from the repository root:
\ sigma emu/sega/tests/run-play.fs   Exit code 1 when a check fails. No window is opened. It writes files sega-test.*
\ here and deletes them.
\ The command line of play.fs reads its arguments from T-ARGV here.
CREATE T-ARGV 8 2* CELLS ALLOT VARIABLE T-ARGC VARIABLE T-ARG#
: NEXT-ARG ( -- c-addr u ) T-ARG# @ T-ARGC @ < IF T-ARGV T-ARG# @ 2* CELLS + 2@ 1 T-ARG# +! ELSE 0 0 THEN ;
: NO-PLAY-START ;
INCLUDE emu/sega/play.fs
ALSO AUDIO ALSO EXTENSION ALSO GRAPHICS ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
VARIABLE CHECKS VARIABLE FAILURES
: CHECK ( actual expected c-addr u -- )
 2SWAP 2DUP = IF 2DROP 2DROP ELSE 2SWAP ." FAIL " TYPE ."  expected " . ." actual " . CR 1 FAILURES +! THEN 1 CHECKS +! ;
: NEAR ( actual expected within c-addr u -- ) 2>R >R 2DUP - ABS R> > IF 2R> CHECK ELSE 2DROP TRUE TRUE 2R> CHECK THEN ;

\ ---- The scripted host. One poll of the keys is one picture, and costs T-STEP us.
VARIABLE T-US VARIABLE T-STEP VARIABLE T-POLLS VARIABLE T-END VARIABLE T-CLOSES VARIABLE T-CLOSE-AT
VARIABLE T-OPENS VARIABLE T-SHUTS VARIABLE T-SHOWS VARIABLE T-FOCUS VARIABLE T-PADS VARIABLE T-ERROR VARIABLE T-CHAR
CREATE T-EVENTS 8 2* CELLS ALLOT VARIABLE T-EVENTS# \ poll and key
CREATE T-SCAN 256 ALLOT CREATE T-PAD 10 CELLS ALLOT VARIABLE T-GIVEN VARIABLE T-SCANS VARIABLE T-JUMP VARIABLE T-JUMP-AT VARIABLE T-JUMPING
VARIABLE T-HOLD-KEY VARIABLE T-HOLD-KEY-FROM VARIABLE T-HOLD-KEY-TO \ a key held from one poll to another
: EVENT ( key poll -- ) T-EVENTS T-EVENTS# @ 2* CELLS + 2! 1 T-EVENTS# +! ;
: S-NOW ( -- us ) T-US @ ;
: S-WAIT ( ms -- ) 1000 * T-US +! T-JUMPING @ IF FALSE T-JUMPING ! T-JUMP @ T-US +! THEN ; \ the clock is set while waiting
: S-KEY ( -- key | -1 )
 T-GIVEN @ IF FALSE T-GIVEN ! -1 EXIT THEN 1 T-POLLS +! T-STEP @ T-US +! T-POLLS @ T-JUMP-AT @ = T-JUMPING !
 T-POLLS @ T-END @ = IF TRUE T-GIVEN ! 27 EXIT THEN
 T-EVENTS# @ 0 ?DO T-EVENTS I 2* CELLS + 2@ T-POLLS @ = IF TRUE T-GIVEN ! UNLOOP EXIT THEN DROP LOOP -1 ;
: S-HELD? ( key -- flag )
 DUP T-HOLD-KEY @ = T-POLLS @ T-HOLD-KEY-FROM @ T-HOLD-KEY-TO @ WITHIN AND IF DROP TRUE EXIT THEN T-CHAR @ = ;
: S-SCANS? ( -- flag ) T-SCANS @ ;
: S-SCAN? ( scancode -- flag ) DUP 256 U< IF T-SCAN + C@ 0<> ELSE DROP FALSE THEN ;
: S-SHOW ( -- ) 1 T-SHOWS +! T-ERROR @ T-SHOWS @ 5 = AND THROW ;
: S-PAD ( n -- x y hat buttons standard? ) 5 * CELLS T-PAD + 5 0 DO DUP I CELLS + @ SWAP LOOP DROP ;
: S-FOCUS? T-FOCUS @ ; : S-CLOSES T-CLOSE-AT @ DUP IF T-POLLS @ > 0= THEN T-CLOSES @ + ;
: S-OPEN 1 T-OPENS +! ; : S-SHUT 1 T-SHUTS +! ; : S-PADS T-PADS @ ;
' S-NOW IS HOST-NOW ' S-WAIT IS HOST-WAIT ' S-KEY IS HOST-KEY ' S-HELD? IS HOST-HELD? ' S-SCAN? IS HOST-SCAN? ' S-SCANS? IS HOST-SCANS?
' S-FOCUS? IS HOST-FOCUS? ' S-CLOSES IS HOST-CLOSES ' S-OPEN IS HOST-OPEN ' S-SHOW IS HOST-SHOW ' S-SHUT IS HOST-CLOSE
' S-PADS IS HOST-PADS ' S-PAD IS HOST-PAD
\ The sound device plays T-RATE samples a second of the scripted clock, from T-ASLEEP us after it was opened. It holds
\ 8192; when it runs empty it waits for more.
VARIABLE T-RATE VARIABLE T-ASLEEP VARIABLE D-OPEN VARIABLE D-OPENS VARIABLE D-IN VARIABLE D-START VARIABLE D-HIGH VARIABLE D-LOW
VARIABLE D-ERROR VARIABLE D-STUCK VARIABLE D-BASE VARIABLE D-LOUD \ D-LOUD: a sample other than 0 was sent
: PLAYED ( -- n ) T-US @ D-START @ - 0 MAX T-RATE @ 1000000 */ D-BASE @ + ;
: S-SOUND-QUEUED ( -- n ) \ empty: it waits for more from now
 PLAYED D-IN @ < 0= IF D-IN @ D-BASE ! T-US @ D-START @ MAX D-START ! THEN D-IN @ PLAYED - ;
: S-SOUND-WRITE ( c-addr n -- written )
 2DUP 0 ?DO DUP I 2* + W@ IF TRUE D-LOUD ! THEN LOOP DROP
 NIP 8192 S-SOUND-QUEUED - MIN DUP D-IN +! S-SOUND-QUEUED DUP D-HIGH @ MAX D-HIGH ! D-LOW @ MIN D-LOW ! ;
: S-SOUND-OPEN ( -- ) D-ERROR @ THROW D-OPEN @ IF -528 THROW THEN TRUE D-OPEN ! 1 D-OPENS +! 0 D-IN ! 0 D-BASE ! T-US @ T-ASLEEP @ + D-START ! 0 D-HIGH ! 99999 D-LOW ! FALSE D-LOUD ! ;
: S-SOUND-CLOSE ( -- ) D-STUCK @ IF -1 D-STUCK +! -528 THROW THEN FALSE D-OPEN ! ; \ fails D-STUCK times
' S-SOUND-OPEN IS HOST-SOUND-OPEN ' S-SOUND-CLOSE IS HOST-SOUND-CLOSE ' S-SOUND-QUEUED IS HOST-SOUND-QUEUED
' S-SOUND-WRITE IS HOST-SOUND-WRITE
: SCRIPT ( pictures -- ) \ Esc after so many
 1+ T-END ! 5000000000 T-US ! 3000 T-STEP ! 0 T-POLLS ! 7 T-CLOSES ! 0 T-CLOSE-AT ! 0 T-OPENS ! 0 T-SHUTS ! 0 T-SHOWS !
 TRUE T-FOCUS ! TRUE T-SCANS ! 0 T-JUMP-AT ! 0 T-JUMP ! FALSE T-JUMPING ! 0 T-PADS ! 0 T-ERROR ! 0 T-CHAR ! 0 T-EVENTS# !
 T-SCAN 256 ERASE T-PAD 10 CELLS ERASE FALSE T-GIVEN ! 0 T-HOLD-KEY ! 0 T-HOLD-KEY-FROM ! 0 T-HOLD-KEY-TO !
 48000 T-RATE ! 0 T-ASLEEP ! 0 D-ERROR ! 0 D-OPENS ! TRUE TO SOUND-ON ;
: USED ( -- us ) T-US @ 5000000000 - ;
: HOLD-KEY ( key from to -- ) T-HOLD-KEY-TO ! T-HOLD-KEY-FROM ! T-HOLD-KEY ! ;

\ ---- The test game. It sounds a tone, puts the cartridge RAM in slot 2 (Mark III), writes $42 to $8000, and waits.
\ The NMI (the pause button) counts in $C010.
CREATE GAME 32768 ALLOT
: G! ( byte address -- ) GAME + C! ;
: GAME-MAKE ( -- )
 GAME 32768 255 FILL 0
 DUP $F3 SWAP G! 1+ DUP $31 SWAP G! 1+ DUP $F0 SWAP G! 1+ DUP $C3 SWAP G! 1+ \ DI  LD SP,$C3F0
 3 0 DO DUP $3E SWAP G! 1+ DUP I CASE 0 OF $8F ENDOF 1 OF $0F ENDOF $90 SWAP ENDCASE SWAP G! 1+
  DUP $D3 SWAP G! 1+ DUP $7F SWAP G! 1+ LOOP \ tone 0 $0FF, volume 0
 DUP $3E SWAP G! 1+ DUP $08 SWAP G! 1+ DUP $32 SWAP G! 1+ DUP $FC SWAP G! 1+ DUP $FF SWAP G! 1+ \ LD ($FFFC),$08
 DUP $3E SWAP G! 1+ DUP $42 SWAP G! 1+ DUP $32 SWAP G! 1+ DUP $00 SWAP G! 1+ DUP $80 SWAP G! 1+ \ LD ($8000),$42
 DUP $18 SWAP G! 1+ $FE SWAP G! \ JR $
 $3A $66 G! $10 $67 G! $C0 $68 G! $3C $69 G! $32 $6A G! $10 $6B G! $C0 $6C G! $ED $6D G! $45 $6E G! ;
GAME-MAKE
: FILE! ( c-addr u size -- ) >R W/O BIN CREATE-FILE THROW GAME R@ 2 PICK WRITE-FILE THROW CLOSE-FILE THROW R> DROP ;
VARIABLE ZIP
: ZIP-NEW ( -- ) S" sega-test.zip" ZIP-CREATE THROW ZIP ! ;
: ZIP+ ( c-addr u size -- ) GAME SWAP 2SWAP ZIP @ ZIP-ADD THROW ;
: ZIP-DONE ( -- ) ZIP @ ZIP-CLOSE THROW ;
: TRY-PLAY ( pictures c-addr u -- error ) ROT SCRIPT ['] SEGA-PLAY CATCH DUP IF NIP NIP THEN ;
: NMIS ( -- n ) WRAM $10 + C@ ;
: MARKED ( -- byte ) $8000 READ ;

\ ---- The SC-3000 keyboard
: DOWN-KEYS ( -- key count ) \ the keys pressed in KEYS-A and KEYS-B: the last one, and how many
 -1 0 7 0 DO 12 0 DO I 8 < IF KEYS-A J + C@ I ELSE KEYS-B J + C@ I 8 - THEN RSHIFT 1 AND 0= IF NIP J 16 * I + SWAP 1+ THEN LOOP LOOP ;
: SCAN-KEY ( scancode -- key ) \ alone in a window; -2 for more than one
 T-SCAN 256 ERASE 1 SWAP T-SCAN + C! KEYS-UP SC-KEYS DOWN-KEYS 1 > IF DROP -2 THEN ;
: CHAR-KEY ( char -- key ) FALSE T-SCANS ! T-SCAN 256 ERASE T-CHAR ! KEYS-UP SC-KEYS DOWN-KEYS 1 > IF DROP -2 THEN TRUE T-SCANS ! 0 T-CHAR ! ;
: KEY-AT ( row bit -- key ) SWAP 16 * + ;
CREATE SEEN-KEYS 112 ALLOT
: TEST-KEYS ( -- )
 0 SCRIPT
 SC-1 SCAN-KEY 0 0 KEY-AT S" 1" CHECK SC-Q SCAN-KEY 0 1 KEY-AT S" Q" CHECK SC-A SCAN-KEY 0 2 KEY-AT S" A" CHECK
 SC-Z SCAN-KEY 0 3 KEY-AT S" Z" CHECK SC-COMMA SCAN-KEY 0 5 KEY-AT S" ," CHECK SC-K SCAN-KEY 0 6 KEY-AT S" K" CHECK
 SC-I SCAN-KEY 0 7 KEY-AT S" I" CHECK SC-8 SCAN-KEY 0 8 KEY-AT S" 8" CHECK
 SC-SPACE SCAN-KEY 1 4 KEY-AT S" SPACE" CHECK SC-PERIOD SCAN-KEY 1 5 KEY-AT S" ." CHECK SC-9 SCAN-KEY 1 8 KEY-AT S" 9" CHECK
 SC-HOME SCAN-KEY 2 4 KEY-AT S" HOME CLR" CHECK SC-SLASH SCAN-KEY 2 5 KEY-AT S" /" CHECK
 SC-SEMICOLON SCAN-KEY 2 6 KEY-AT S" ;" CHECK SC-P SCAN-KEY 2 7 KEY-AT S" P" CHECK SC-0 SCAN-KEY 2 8 KEY-AT S" 0" CHECK
 SC-BACKSPACE SCAN-KEY 3 4 KEY-AT S" INS DEL" CHECK SC-INSERT SCAN-KEY 3 4 KEY-AT S" Insert" CHECK
 SC-DELETE SCAN-KEY 3 4 KEY-AT S" Delete" CHECK SC-INTERNATIONAL1 SCAN-KEY 3 5 KEY-AT S" pi" CHECK
 SC-APOSTROPHE SCAN-KEY 3 6 KEY-AT S" :" CHECK SC-LEFTBRACKET SCAN-KEY 3 7 KEY-AT S" @" CHECK SC-MINUS SCAN-KEY 3 8 KEY-AT S" -" CHECK
 SC-DOWN SCAN-KEY 4 5 KEY-AT S" down" CHECK SC-BACKSLASH SCAN-KEY 4 6 KEY-AT S" ]" CHECK SC-NONUSHASH SCAN-KEY 4 6 KEY-AT S" ] (non-US #)" CHECK
 SC-RIGHTBRACKET SCAN-KEY 4 7 KEY-AT S" [" CHECK SC-EQUALS SCAN-KEY 4 8 KEY-AT S" ^" CHECK
 SC-6 SCAN-KEY 5 0 KEY-AT S" 6" CHECK SC-N SCAN-KEY 5 3 KEY-AT S" N" CHECK SC-LEFT SCAN-KEY 5 5 KEY-AT S" left" CHECK
 SC-RETURN SCAN-KEY 5 6 KEY-AT S" CR" CHECK SC-INTERNATIONAL3 SCAN-KEY 5 8 KEY-AT S" yen" CHECK SC-GRAVE SCAN-KEY 5 8 KEY-AT S" yen (`)" CHECK
 SC-TAB SCAN-KEY 5 11 KEY-AT S" FUNC" CHECK
 SC-7 SCAN-KEY 6 0 KEY-AT S" 7" CHECK SC-M SCAN-KEY 6 3 KEY-AT S" M" CHECK SC-RIGHT SCAN-KEY 6 5 KEY-AT S" right" CHECK
 SC-UP SCAN-KEY 6 6 KEY-AT S" up" CHECK SC-END SCAN-KEY 6 8 KEY-AT S" BREAK" CHECK SC-PAUSE SCAN-KEY 6 8 KEY-AT S" BREAK (Pause)" CHECK
 SC-LALT SCAN-KEY 6 9 KEY-AT S" GRAPH" CHECK SC-LCTRL SCAN-KEY 6 10 KEY-AT S" CTRL" CHECK SC-RCTRL SCAN-KEY 6 10 KEY-AT S" right Ctrl" CHECK
 SC-LSHIFT SCAN-KEY 6 11 KEY-AT S" SHIFT" CHECK SC-RSHIFT SCAN-KEY 6 11 KEY-AT S" right Shift" CHECK
 SC-INTERNATIONAL2 SCAN-KEY 0 4 KEY-AT S" ENG DIER'S" CHECK SC-RALT SCAN-KEY 0 4 KEY-AT S" ENG DIER'S (right Alt)" CHECK
 SC-F1 SCAN-KEY -1 S" F1: none" CHECK
 \ the 36 letters and digits and the 11 signs give a key of their own; with the rest, all 64 keys of the matrix
 SEEN-KEYS 112 ERASE 26 0 DO 1 SC-A I + SCAN-KEY SEEN-KEYS + C! LOOP 10 0 DO 1 SC-1 I + SCAN-KEY SEEN-KEYS + C! LOOP
 0 112 0 DO SEEN-KEYS I + C@ + LOOP 36 S" 36 keys" CHECK
 [CHAR] q T-CHAR ! SC-A SCAN-KEY 0 2 KEY-AT S" in a window the place counts, not the character" CHECK 0 T-CHAR !
 [CHAR] q CHAR-KEY 0 1 KEY-AT S" q as a character" CHECK [CHAR] Q CHAR-KEY 0 1 KEY-AT S" Q as a character" CHECK
 [CHAR] 7 CHAR-KEY 6 0 KEY-AT S" 7 as a character" CHECK [CHAR] @ CHAR-KEY 3 7 KEY-AT S" @ as a character" CHECK
 K-LEFT CHAR-KEY 5 5 KEY-AT S" left as a character" CHECK 13 CHAR-KEY 5 6 KEY-AT S" Enter as a character" CHECK
 K-BACKSPACE CHAR-KEY 3 4 KEY-AT S" Backspace as a character" CHECK
 32 CHAR-KEY 1 4 KEY-AT S" space as a character" CHECK K-HOME CHAR-KEY 2 4 KEY-AT S" Home as a character" CHECK
 K-END CHAR-KEY 6 8 KEY-AT S" End as a character" CHECK 9 CHAR-KEY 5 11 KEY-AT S" Tab as a character" CHECK
 \ each sign as a character gives the key of the same sign
 S" ,./;:@-][^" 0 DO DUP I + C@ DUP CHAR-KEY SWAP SC-OF SCAN-KEY S" a sign as a character" CHECK LOOP DROP
 FALSE T-FOCUS ! SC-3000 MACHINE-START T-SCAN 256 ERASE 1 SC-A T-SCAN + C! KEYS-READ DROP DOWN-KEYS NIP 0 S" no focus" CHECK
 TRUE T-FOCUS ! KEYS-READ DROP DOWN-KEYS NIP 1 S" focus" CHECK T-SCAN 256 ERASE ;

\ ---- The pads
: PAD! ( x y hat buttons standard? pad -- ) 5 * CELLS T-PAD + 4 CELLS + 5 0 DO TUCK ! 1 CELLS - LOOP DROP ;
: PADS ( -- a b ) KEYS-UP PADS-READ DROP PAD-A @ 255 XOR PAD-B @ 15 XOR ;
: ONE ( x y hat buttons standard? -- a ) 1 T-PADS ! 0 PAD! PADS DROP ;
: TEST-PADS ( -- )
 0 SCRIPT SG-1000 MACHINE-START AXES-SEEN 4 ERASE
 PADS 0 S" none: $DD" CHECK 0 S" none: $DC" CHECK
 K-UP T-CHAR ! PADS DROP 1 S" up arrow" CHECK K-DOWN T-CHAR ! PADS DROP 2 S" down arrow" CHECK
 K-LEFT T-CHAR ! PADS DROP 4 S" left arrow" CHECK K-RIGHT T-CHAR ! PADS DROP 8 S" right arrow" CHECK
 [CHAR] z T-CHAR ! PADS DROP 16 S" Z" CHECK [CHAR] X T-CHAR ! PADS DROP 32 S" X with Shift" CHECK
 0 T-CHAR ! PADS 2DROP $DC IN-NOW 255 S" port $DC" CHECK K-UP T-CHAR ! PADS 2DROP $DC IN-NOW 254 S" port $DC up" CHECK
 0 T-CHAR !
 0 0 0 1 TRUE ONE 16 S" south: button 1" CHECK 0 0 0 4 TRUE ONE 16 S" west: button 1" CHECK
 0 0 0 2 TRUE ONE 32 S" east: button 2" CHECK 0 0 0 8 TRUE ONE 32 S" north: button 2" CHECK
 0 0 0 $800 TRUE ONE 1 S" cross up" CHECK 0 0 0 $1000 TRUE ONE 2 S" cross down" CHECK
 0 0 0 $2000 TRUE ONE 4 S" cross left" CHECK 0 0 0 $4000 TRUE ONE 8 S" cross right" CHECK
 0 0 0 $1800 TRUE ONE 0 S" cross up and down" CHECK
 20000 -20000 0 0 TRUE ONE 9 S" stick right and up" CHECK 16000 0 0 0 TRUE ONE 0 S" stick near the middle" CHECK
 0 0 1 0 FALSE ONE 1 S" hat up" CHECK 0 0 10 0 FALSE ONE 0 S" hat both sides" CHECK
 0 0 0 1 FALSE ONE 16 S" unknown 0: button 1" CHECK 0 0 0 8 FALSE ONE 16 S" unknown 3: button 1" CHECK
 0 0 0 2 FALSE ONE 32 S" unknown 1: button 2" CHECK 0 0 0 4 FALSE ONE 32 S" unknown 2: button 2" CHECK
 0 0 0 $10 FALSE ONE 0 S" unknown 4: nothing" CHECK
 AXES-SEEN 4 ERASE -32768 -32768 0 0 FALSE ONE 0 S" untouched unknown pad" CHECK
 0 0 0 0 FALSE ONE DROP -32768 0 0 0 FALSE ONE 4 S" touched" CHECK
 2 T-PADS ! 0 0 0 0 TRUE 0 PAD! 0 0 0 $800 TRUE 1 PAD! PADS 0 S" pad 2 up: $DD" CHECK 64 S" pad 2 up: $DC" CHECK
 0 0 0 $1000 TRUE 1 PAD! PADS 0 S" pad 2 down: $DD" CHECK 128 S" pad 2 down: $DC" CHECK
 0 0 0 $2000 TRUE 1 PAD! PADS 1 S" pad 2 left" CHECK DROP 0 0 0 $4000 TRUE 1 PAD! PADS 2 S" pad 2 right" CHECK DROP
 0 0 0 1 TRUE 1 PAD! PADS 4 S" pad 2 button 1" CHECK DROP 0 0 0 2 TRUE 1 PAD! PADS 8 S" pad 2 button 2" CHECK DROP
 $DD IN-NOW 247 S" port $DD" CHECK
 0 0 0 0 TRUE 1 PAD! 0 0 0 $40 TRUE 0 PAD! KEYS-UP PADS-READ TRUE S" start pressed" CHECK
 KEYS-UP PADS-READ FALSE S" start held" CHECK 0 0 0 0 TRUE 0 PAD! KEYS-UP PADS-READ FALSE S" start let go" CHECK
 0 0 0 $200 FALSE 0 PAD! KEYS-UP PADS-READ TRUE S" unknown 9: start" CHECK 0 0 0 0 FALSE 0 PAD! KEYS-UP PADS-READ DROP
 0 0 0 $800 FALSE 0 PAD! KEYS-UP PADS-READ TRUE S" unknown 11: start" CHECK 0 0 0 0 FALSE 0 PAD! KEYS-UP PADS-READ DROP
 0 0 0 $400 FALSE 0 PAD! KEYS-UP PADS-READ FALSE S" unknown 10: no start" CHECK
 0 0 0 $20 TRUE 0 PAD! KEYS-UP PADS-READ FALSE S" guide: no start" CHECK
 0 0 0 1 TRUE 0 PAD! FALSE T-FOCUS ! PADS 0 S" no focus: $DD" CHECK 0 S" no focus: $DC" CHECK TRUE T-FOCUS ! 0 T-PADS !
 SC-3000 MACHINE-START [CHAR] z T-CHAR ! PADS DROP 0 S" SC-3000: Z is a letter" CHECK
 K-UP T-CHAR ! PADS DROP 1 S" SC-3000: the up arrow is pad 1 too" CHECK 0 T-CHAR ! ;

\ ---- Files
: TEST-FILES ( -- )
 S" sega-test.sg" 16384 FILE! 10 S" sega-test.sg" TRY-PLAY 0 S" .sg" CHECK KIND @ 0 S" .sg: SG-1000" CHECK
 MARKED $42 S" .sg: it ran, RAM at $8000" CHECK
 S" sega-test.sc" 16384 FILE! 10 S" sega-test.sc" TRY-PLAY 0 S" .sc" CHECK KIND @ 1 S" .sc: SC-3000" CHECK
 ZIP-NEW S" notes.txt" 10 ZIP+ S" d/._game.sms" 100 ZIP+ S" d/GAME.SMS" 32768 ZIP+ ZIP-DONE
 10 S" sega-test.zip" TRY-PLAY 0 S" zip" CHECK KIND @ 2 S" zip: Mark III" CHECK MARKED $42 S" zip: it ran, cartridge RAM" CHECK
 ZIP-NEW S" a.sg" 16384 ZIP+ S" b.sms" 32768 ZIP+ ZIP-DONE 10 S" sega-test.zip" TRY-PLAY NOT-ONE-GAME S" zip with two" CHECK
 S" sega-test.txt" 16384 FILE! 10 S" sega-test.txt" TRY-PLAY NOT-A-GAME S" other file" CHECK
 2 CHOOSE-KIND 10 S" sega-test.txt" TRY-PLAY 0 S" other file chosen as Mark III" CHECK KIND @ 2 S" chosen: Mark III" CHECK
 -1 CHOOSE-KIND
 S" sega-test.sg" 32768 16384 + 16384 + FILE! 10 S" sega-test.sg" TRY-PLAY TOO-LARGE S" too large" CHECK
 S" sega-test.sms" 32768 FILE! S" sega-test.sav" DELETE-FILE DROP
 10 S" sega-test.sms" TRY-PLAY 0 S" .sms" CHECK
 S" sega-test.sav" R/O BIN OPEN-FILE 0 S" game.sav written at the end" CHECK DUP FILE-SIZE THROW D>S 32768 S" its size" CHECK
 >R PAD 1 R@ READ-FILE THROW DROP R> CLOSE-FILE THROW PAD C@ $42 S" its first byte" CHECK
 0 CART-RAM C! 10 S" sega-test.sms" TRY-PLAY DROP CART-RAM C@ $42 S" read again with the game" CHECK
 S" sega-test.sav" DELETE-FILE THROW
 S" sega-test.sg" DELETE-FILE THROW S" sega-test.sc" DELETE-FILE THROW S" sega-test.sms" DELETE-FILE THROW
 S" sega-test.zip" DELETE-FILE THROW S" sega-test.txt" DELETE-FILE THROW ;

\ ---- Running: time, sound, the buttons, the end
: GO ( pictures -- ) SCRIPT MACHINE-START PLAY-RUN ;
: SILENT-GAME ( kind -- ) KIND ! CART-CLEAR MACHINE-START ; \ only $FF: RST $38 again and again
: LOUD-GAME ( kind -- ) KIND ! CART-CLEAR GAME CART 32768 MOVE 32768 CART-SIZE ! MACHINE-START ;
16688 CONSTANT PICTURE \ us
: TEST-SOUND ( -- )
 0 LOUD-GAME 500 SCRIPT PLAY-RUN PICTURES-RUN @ 500 S" pictures" CHECK USED 500 PICTURE * 15000 S" time of a real SG-1000" NEAR
 SOUND-GAPS @ 0 S" no gap" CHECK SOUND-LOST @ 0 S" nothing lost" CHECK D-LOW @ 1000 > TRUE S" never near empty" CHECK
 D-HIGH @ 4000 < TRUE S" never too much" CHECK D-OPENS @ 1 S" opened" CHECK D-OPEN @ FALSE S" closed" CHECK
 D-IN @ 500 FRAME-T 48000 CPU-HZ */ * 2400 + 200 S" samples sent" NEAR D-LOUD @ TRUE S" the tone was sent" CHECK
 T-OPENS @ 1 S" window opened" CHECK T-SHUTS @ 1 S" window closed" CHECK T-SHOWS @ 501 S" every picture shown" CHECK
 500 SCRIPT 47900 T-RATE ! MACHINE-START PLAY-RUN USED 500 PICTURE * 48000 47900 */ 15000 S" the sound sets the speed" NEAR
 SOUND-GAPS @ 0 S" slow device: no gap" CHECK
 500 SCRIPT 48100 T-RATE ! MACHINE-START PLAY-RUN USED 500 PICTURE * 48000 48100 */ 15000 S" fast device" NEAR
 SOUND-GAPS @ 0 S" fast device: no gap" CHECK
 2 LOUD-GAME 500 SCRIPT PLAY-RUN USED 500 PICTURE * 15000 S" Mark III: time" NEAR SOUND-GAPS @ 0 S" Mark III: no gap" CHECK
 100 SCRIPT 200000 T-ASLEEP ! MACHINE-START PLAY-RUN PICTURES-RUN @ 100 S" a device that starts late" CHECK SOUND-LOST @ 0 S" late: nothing lost" CHECK
 100 SCRIPT 50000000 T-ASLEEP ! MACHINE-START PLAY-RUN PICTURES-RUN @ 100 S" a device that does not start" CHECK
 USED 100 34000 3000 + * 150000 S" waits two pictures at most" NEAR
 100 SCRIPT FALSE TO SOUND-ON MACHINE-START PLAY-RUN D-OPENS @ 0 S" silent" CHECK USED 100 PICTURE * 5000 S" silent: the clock" NEAR
 100 SCRIPT 30000 T-STEP ! FALSE TO SOUND-ON MACHINE-START PLAY-RUN PICTURES-RUN @ 100 S" slow computer: all pictures" CHECK
 USED 101 30000 * 3000 S" slow computer: no waiting" NEAR T-SHOWS @ 30 60 WITHIN TRUE S" slow computer: a third or more shown" CHECK
 100 SCRIPT 30000 T-STEP ! MACHINE-START PLAY-RUN PICTURES-RUN @ 100 S" slow computer with sound: all pictures" CHECK
 USED 101 30000 * 100000 S" slow computer with sound: hardly any waiting" NEAR
 T-SHOWS @ 101 < TRUE S" slow computer with sound: pictures left out" CHECK
 100 SCRIPT 50000000 T-ASLEEP ! -1000000 T-JUMP ! 30 T-JUMP-AT ! MACHINE-START PLAY-RUN
 USED 100 34000 3000 + * 1000000 - 150000 S" a clock set back does not make the waits longer" NEAR
 100 SCRIPT -524 D-ERROR ! MACHINE-START ['] PLAY-RUN CATCH 0 S" no sound device" CHECK PICTURES-RUN @ 100 S" no sound device: it runs" CHECK
 SOUND-ERROR @ -524 S" no sound device: why" CHECK USED 100 PICTURE * 5000 S" no sound device: the clock" NEAR
 100 SCRIPT 1 D-STUCK ! MACHINE-START ['] PLAY-RUN CATCH -528 S" sound does not close" CHECK T-SHUTS @ 1 S" the window closes all the same" CHECK
 100 SCRIPT MACHINE-START ['] PLAY-RUN CATCH 0 S" the next run closes it" CHECK SOUND-ERROR @ 0 S" and opens its own" CHECK
 D-OPEN @ FALSE S" closed at last" CHECK ;
: TEST-BUTTONS ( -- )
 0 LOUD-GAME 100 SCRIPT ENTER-KEY 20 EVENT PAUSE-KEY 40 EVENT PLAY-RUN NMIS 2 S" SG-1000: Enter and F3 pause" CHECK
 1 LOUD-GAME 100 SCRIPT ENTER-KEY 20 EVENT PAUSE-KEY 40 EVENT PLAY-RUN NMIS 1 S" SC-3000: only F3" CHECK
 2 LOUD-GAME 100 SCRIPT ENTER-KEY 20 EVENT PLAY-RUN NMIS 1 S" Mark III: Enter" CHECK
 2 LOUD-GAME 100 SCRIPT 1 T-PADS ! 0 0 0 $40 TRUE 0 PAD! PLAY-RUN NMIS 1 S" start held: one pause" CHECK
 200 SCRIPT STOP-KEY 50 EVENT STOP-KEY 100 EVENT MACHINE-START PLAY-RUN PICTURES-RUN @ 150 S" no pictures while stopped" CHECK
 SOUND-GAPS @ 0 S" a stop is no gap" CHECK STOPPED @ FALSE S" going on" CHECK
 200 SCRIPT STOP-KEY 50 EVENT ENTER-KEY 70 EVENT STOP-KEY 100 EVENT MACHINE-START PLAY-RUN NMIS 0 S" no pause while stopped" CHECK
 100 SCRIPT ENTER-KEY 20 EVENT POWER-KEY 40 EVENT MACHINE-START PLAY-RUN NMIS 0 S" F5: power on again" CHECK
 MARKED $42 S" F5: the game ran again" CHECK
 2 LOUD-GAME 100 SCRIPT RESET-KEY 20 40 HOLD-KEY PLAY-RUN RESET-BUTTON @ 0 S" reset button let go at the end" CHECK
 50 SCRIPT RESET-KEY 0 99 HOLD-KEY 2 LOUD-GAME POLL RESET-BUTTON @ TRUE S" F4 held: the reset button" CHECK
 $DD IN-NOW 16 AND 0 S" F4 held: $DD bit 4" CHECK
 FALSE T-FOCUS ! POLL RESET-BUTTON @ FALSE S" no focus: no reset button" CHECK TRUE T-FOCUS !
 0 T-HOLD-KEY ! POLL RESET-BUTTON @ FALSE S" F4 let go" CHECK $DD IN-NOW 16 AND 16 S" F4 let go: $DD bit 4" CHECK
 RESET-KEY 0 99 HOLD-KEY 0 LOUD-GAME POLL RESET-BUTTON @ FALSE S" SG-1000: no reset button" CHECK 0 T-HOLD-KEY ! ;
: TEST-END ( -- )
 0 SILENT-GAME 100 SCRIPT 10 T-CLOSE-AT ! PLAY-RUN PICTURES-RUN @ 9 S" close button" CHECK T-SHUTS @ 1 S" close button closes" CHECK
 100 SCRIPT -77 T-ERROR ! MACHINE-START ['] PLAY-RUN CATCH -77 S" error" CHECK T-SHUTS @ 1 S" closed after an error" CHECK
 D-OPEN @ FALSE S" sound closed after an error" CHECK
 SCALE @ 0 SCALE ! ['] PLAY-RUN CATCH BAD-SETTING S" scale 0" CHECK 9 SCALE ! ['] PLAY-RUN CATCH BAD-SETTING S" scale 9" CHECK SCALE ! ;

\ ---- The state of the machine: F9 and F12, and the slots: F10 and F11
VARIABLE T-TOLD VARIABLE T-TOLD-ERROR
: S-TELL ( c-addr u -- ) 2DROP 1 T-TOLD +! ; : S-ERROR-TELL ( n -- ) T-TOLD-ERROR ! 1 T-TOLD +! ;
' S-TELL IS HOST-TELL ' S-ERROR-TELL IS ERROR-TELL
: PLAY-WITH ( c-addr u -- error ) 0 T-TOLD ! 0 T-TOLD-ERROR ! ['] SEGA-PLAY CATCH DUP IF NIP NIP THEN ;
: FILE? ( c-addr u -- flag ) R/O BIN OPEN-FILE IF DROP FALSE ELSE CLOSE-FILE THROW TRUE THEN ;
: TEST-STATE ( -- )
 S" sega-test.sms" 32768 FILE! S" sega-test.state" DELETE-FILE DROP
 100 SCRIPT STATE-LOAD-KEY 10 EVENT S" sega-test.sms" PLAY-WITH 0 S" F12 without a state" CHECK
 STATE-ERROR @ NO-STATE S" F12 without a state: why" CHECK T-TOLD-ERROR @ NO-STATE S" F12 without a state: told" CHECK
 PICTURES-RUN @ 100 S" F12 without a state: it goes on" CHECK
 100 SCRIPT STATE-SAVE-KEY 20 EVENT ENTER-KEY 40 EVENT STATE-LOAD-KEY 60 EVENT S" sega-test.sms" PLAY-WITH 0 S" F9 and F12" CHECK
 STATE-ERROR @ 0 S" F9 and F12: no error" CHECK T-TOLD @ 2 S" F9 and F12: both told" CHECK
 NMIS 0 S" F12: the pause after F9 is undone" CHECK FRAMES @ 60 S" F12: the pictures after F9 are undone" CHECK
 MARKED $42 S" F12: the game is there" CHECK PICTURES-RUN @ 100 S" F12: the run goes on" CHECK
 S" sega-test.state" R/O BIN OPEN-FILE 0 S" game.state written" CHECK DUP FILE-SIZE THROW D>S STATE-SIZE S" its size" CHECK
 CLOSE-FILE THROW S" sega-test.state.new" FILE? FALSE S" no .new left" CHECK
 100 SCRIPT STATE-LOAD-KEY 10 EVENT ENTER-KEY 30 EVENT S" sega-test.sms" PLAY-WITH 0 S" F12 in a new run" CHECK
 STATE-ERROR @ 0 S" F12 in a new run: no error" CHECK NMIS 1 S" F12 in a new run: the pause after it counts" CHECK
 FRAMES @ 19 91 + S" F12 in a new run: the pictures" CHECK
 100 SCRIPT STOP-KEY 10 EVENT STATE-LOAD-KEY 20 EVENT STOP-KEY 30 EVENT S" sega-test.sms" PLAY-WITH DROP
 STATE-ERROR @ 0 S" F12 while stopped" CHECK FRAMES @ 19 71 + S" F12 while stopped: the pictures" CHECK
 S" sega-test.sg" 16384 FILE! 100 SCRIPT STATE-LOAD-KEY 10 EVENT S" sega-test.sg" PLAY-WITH 0 S" F12 on another machine" CHECK
 STATE-ERROR @ STATE-OTHER S" F12 on another machine: why" CHECK MARKED $42 S" another machine: the game goes on" CHECK
 0 $7FFF G! S" sega-test.sms" 32768 FILE! 255 $7FFF G!
 100 SCRIPT STATE-LOAD-KEY 10 EVENT S" sega-test.sms" PLAY-WITH DROP STATE-ERROR @ STATE-OTHER S" F12 with another game" CHECK
 S" sega-test.sms" 32768 FILE! TRUE PAL? !
 100 SCRIPT STATE-LOAD-KEY 10 EVENT S" sega-test.sms" PLAY-WITH DROP STATE-ERROR @ STATE-OTHER S" F12 on PAL" CHECK
 FALSE PAL? ! S" sega-test.state" W/O BIN CREATE-FILE THROW >R GAME 1000 R@ WRITE-FILE THROW R> CLOSE-FILE THROW
 100 SCRIPT STATE-LOAD-KEY 10 EVENT S" sega-test.sms" PLAY-WITH DROP STATE-ERROR @ BAD-STATE S" F12 with a short file" CHECK
 S" sega-test.state" W/O BIN CREATE-FILE THROW >R GAME STATE-SIZE R@ WRITE-FILE THROW R> CLOSE-FILE THROW
 100 SCRIPT STATE-LOAD-KEY 10 EVENT S" sega-test.sms" PLAY-WITH DROP STATE-ERROR @ BAD-STATE S" F12 with another file" CHECK
 FRAMES @ 100 S" F12 with another file: nothing changed" CHECK
 S" sega-test.sav" DELETE-FILE DROP S" sega-test.sms" 32768 FILE!
 10 SCRIPT STATE-SAVE-KEY 1 EVENT S" sega-test.sms" PLAY-WITH DROP CART-RAM C@ $42 S" a state before the RAM is used" CHECK
 STATE-LOAD CART-RAM C@ 0 S" the RAM of that state" CHECK CART-RAM-USED @ 0 S" not used yet in that state" CHECK
 SAVE-STORE S" sega-test.sav" R/O BIN OPEN-FILE THROW >R PAD 1 R@ READ-FILE THROW DROP R> CLOSE-FILE THROW
 PAD C@ 0 S" game.sav takes the RAM of the state" CHECK
 S" sega-test.state" DELETE-FILE THROW S" sega-test.sav" DELETE-FILE DROP
 S" sega-test.sms" DELETE-FILE THROW S" sega-test.sg" DELETE-FILE THROW ;
: SAME-PICTURE? ( -- flag ) SHOWN-PIXELS PIXELS = ;
: BOX-WIDTH ( -- n ) OSD-TEXT# @ 12 * 4 + ;
: BOX-DOTS ( colour -- n ) \ how many dots of the box of the line have that colour, in the picture shown
 0 18 0 DO BOX-WIDTH 0 DO SHOWN-PIXELS OSD-Y J + 256 * + OSD-X + I + C@ 2 PICK = IF 1+ THEN LOOP LOOP NIP ;
: PIXELS-SUM ( -- n ) 0 PICTURE-BYTES 0 DO 31 * PIXELS I + C@ + LOOP ;
: TEST-SLOTS ( -- )
 S" sega-test.sms" 32768 FILE! S" sega-test.state" DELETE-FILE DROP S" sega-test.state1" DELETE-FILE DROP
 S" sega-test.state9" DELETE-FILE DROP
 100 SCRIPT SLOT-UP-KEY 10 EVENT STATE-SAVE-KEY 20 EVENT S" sega-test.sms" PLAY-WITH 0 S" F10 and F9" CHECK
 STATE-SLOT @ 1 S" F10: slot 1" CHECK STATE-ERROR @ 0 S" F9 in slot 1: no error" CHECK T-TOLD @ 2 S" F10 and F9: both told" CHECK
 S" sega-test.state1" FILE? TRUE S" slot 1: game.state1 written" CHECK S" sega-test.state" FILE? FALSE S" slot 1: no game.state" CHECK
 S" sega-test.state1.new" FILE? FALSE S" slot 1: no .new left" CHECK
 100 SCRIPT STATE-LOAD-KEY 10 EVENT S" sega-test.sms" PLAY-WITH DROP STATE-SLOT @ 0 S" a new run: slot 0" CHECK
 STATE-ERROR @ NO-STATE S" F12 in slot 0: no state there" CHECK
 100 SCRIPT SLOT-UP-KEY 10 EVENT ENTER-KEY 30 EVENT STATE-LOAD-KEY 50 EVENT S" sega-test.sms" PLAY-WITH DROP
 STATE-ERROR @ 0 S" F12 in slot 1" CHECK NMIS 0 S" F12 in slot 1: the pause is undone" CHECK
 100 SCRIPT SLOT-DOWN-KEY 10 EVENT STATE-SAVE-KEY 20 EVENT S" sega-test.sms" PLAY-WITH DROP STATE-SLOT @ 9 S" F11 at slot 0: slot 9" CHECK
 S" sega-test.state9" FILE? TRUE S" slot 9: game.state9 written" CHECK
 100 SCRIPT SLOT-DOWN-KEY 10 EVENT SLOT-UP-KEY 20 EVENT S" sega-test.sms" PLAY-WITH DROP STATE-SLOT @ 0 S" F10 at slot 9: slot 0" CHECK
 100 SCRIPT 4 0 DO SLOT-UP-KEY 10 I + EVENT LOOP SLOT-DOWN-KEY 20 EVENT S" sega-test.sms" PLAY-WITH DROP STATE-SLOT @ 3 S" four up, one down" CHECK
 100 SCRIPT STOP-KEY 10 EVENT SLOT-UP-KEY 20 EVENT STOP-KEY 30 EVENT S" sega-test.sms" PLAY-WITH DROP STATE-SLOT @ 1 S" F10 while stopped" CHECK
 \ the line on the picture: 2 seconds, on a copy
 100 SCRIPT SLOT-UP-KEY 90 EVENT S" sega-test.sms" PLAY-WITH DROP SAME-PICTURE? FALSE S" F10: a line on the picture" CHECK
 0 BOX-DOTS 63 BOX-DOTS + 18 BOX-WIDTH * S" the box is black and white" CHECK 63 BOX-DOTS 0> TRUE S" letters in the box" CHECK
 PIXELS-SUM SHOWN-PIXELS DROP PIXELS-SUM S" PIXELS stay as the machine made them" CHECK
 OSD-TEXT OSD-TEXT# @ S" SLOT 1" COMPARE 0 S" F10: SLOT 1" CHECK
 300 SCRIPT SLOT-UP-KEY 10 EVENT S" sega-test.sms" PLAY-WITH DROP SAME-PICTURE? TRUE S" the line goes after 2 seconds" CHECK
 100 SCRIPT STATE-SAVE-KEY 90 EVENT S" sega-test.sms" PLAY-WITH DROP OSD-TEXT OSD-TEXT# @ S" SAVED 0" COMPARE 0 S" F9: SAVED 0" CHECK
 SAME-PICTURE? FALSE S" F9: a line on the picture" CHECK
 100 SCRIPT STATE-LOAD-KEY 90 EVENT S" sega-test.sms" PLAY-WITH DROP OSD-TEXT OSD-TEXT# @ S" LOADED 0" COMPARE 0 S" F12: LOADED 0" CHECK
 100 SCRIPT SLOT-UP-KEY 80 EVENT SLOT-UP-KEY 81 EVENT STATE-LOAD-KEY 90 EVENT S" sega-test.sms" PLAY-WITH DROP
 OSD-TEXT OSD-TEXT# @ S" ERROR 2" COMPARE 0 S" F12 without a state: ERROR 2" CHECK T-TOLD-ERROR @ NO-STATE S" and why, in the terminal" CHECK
 S" sega-test.sg" 16384 FILE! 100 SCRIPT SLOT-UP-KEY 90 EVENT S" sega-test.sg" PLAY-WITH DROP
 1 BOX-DOTS 15 BOX-DOTS + 18 BOX-WIDTH * S" SG-1000: the box is black and white" CHECK 15 BOX-DOTS 0> TRUE S" SG-1000: letters in the box" CHECK
 100 SCRIPT S" sega-test.sg" PLAY-WITH DROP SAME-PICTURE? TRUE S" a new run: no line" CHECK
 S" sega-test.state" DELETE-FILE THROW S" sega-test.state1" DELETE-FILE THROW S" sega-test.state9" DELETE-FILE THROW
 S" sega-test.sav" DELETE-FILE DROP S" sega-test.sms" DELETE-FILE THROW S" sega-test.sg" DELETE-FILE THROW ;

\ ---- The command line
: NO-ARGS ( -- ) 0 T-ARGC ! 0 T-ARG# ! ; : ARG+ ( c-addr u -- ) T-ARGV T-ARGC @ 2* CELLS + 2! 1 T-ARGC +! ;
: COMMAND-TRY ( pictures -- error ) SCRIPT ['] COMMAND-PLAY CATCH ;
: TEST-COMMAND ( -- )
 S" sega-test.sg" 16384 FILE!
 ZIP-NEW S" game.sg" 16384 ZIP+ ZIP-DONE
 NO-ARGS S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" FILE" CHECK KIND @ 0 S" FILE: SG-1000" CHECK
 NO-ARGS S" --sc" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" --sc FILE" CHECK KIND @ 1 S" --sc: SC-3000" CHECK
 NO-ARGS S" --sms" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" --sms FILE" CHECK KIND @ 2 S" --sms: Mark III" CHECK
 NO-ARGS S" --model" ARG+ S" compat" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" --model compat overrides .sg" CHECK
 KIND @ 2 S" --model compat: SMS" CHECK MODEL-ID @ 0 S" --model compat: legacy model" CHECK
 NO-ARGS S" --model" ARG+ S" compat" ARG+ S" sega-test.zip" ARG+ 10 COMMAND-TRY 0 S" --model compat with ZIP" CHECK
 KIND @ 2 S" --model compat overrides ZIP ending" CHECK
 NO-ARGS S" --model" ARG+ S" compat" ARG+ S" --pal" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" --model compat --pal" CHECK
 LINES 313 S" --model compat --pal: lines" CHECK
 NO-ARGS S" --pal" ARG+ S" --model" ARG+ S" compat" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" --pal --model compat" CHECK
 LINES 313 S" --pal --model compat: lines" CHECK
 NO-ARGS S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" file after --model" CHECK
 KIND @ 0 S" --model selection does not stay" CHECK LINES 262 S" --model PAL does not stay" CHECK
 NO-ARGS S" --model" ARG+ 10 COMMAND-TRY BAD-SETTING S" --model without name" CHECK
 NO-ARGS S" --model" ARG+ S" compat" ARG+ 10 COMMAND-TRY BAD-SETTING S" --model without file" CHECK
 NO-ARGS S" --model" ARG+ S" unknown" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY UNKNOWN-MODEL S" unknown model" CHECK
 NO-ARGS S" --model" ARG+ S" mark3" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY MODEL-UNAVAILABLE S" unavailable mark3" CHECK
 NO-ARGS S" --model" ARG+ S" mark3-fm" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY MODEL-UNAVAILABLE S" unavailable mark3-fm" CHECK
 NO-ARGS S" --model" ARG+ S" sms-jp" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY MODEL-UNAVAILABLE S" unavailable sms-jp" CHECK
 NO-ARGS S" --model" ARG+ S" sms-export-early" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY MODEL-UNAVAILABLE S" unavailable early export" CHECK
 NO-ARGS S" --model" ARG+ S" sms-export-late" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY MODEL-UNAVAILABLE S" unavailable late export" CHECK
 NO-ARGS S" --sms" ARG+ S" --model" ARG+ S" compat" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-SETTING S" --sms and --model" CHECK
 NO-ARGS S" --model" ARG+ S" compat" ARG+ S" --sg" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-SETTING S" --model and --sg" CHECK
 NO-ARGS S" --model" ARG+ S" compat" ARG+ S" --sc" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-SETTING S" --model and --sc" CHECK
 NO-ARGS S" --model" ARG+ S" compat" ARG+ S" --model" ARG+ S" compat" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-SETTING S" --model twice" CHECK
 NO-ARGS S" --sms" ARG+ S" --mapper" ARG+ S" codemasters" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" explicit Codemasters mapper" CHECK
 MAPPER-KIND @ 2 S" explicit Codemasters selected" CHECK CART-RAM-SIZE @ 0 S" Codemasters ROM only capacity" CHECK
 NO-ARGS S" --mapper" ARG+ S" codemasters-ram" ARG+ S" --model" ARG+ S" compat" ARG+ S" --pal" ARG+ S" sega-test.zip" ARG+ 10 COMMAND-TRY 0 S" mapper model PAL and ZIP" CHECK
 MAPPER-KIND @ 3 S" explicit Codemasters RAM selected" CHECK CART-RAM-SIZE @ 8192 S" Codemasters RAM capacity" CHECK
 LINES 313 S" Codemasters PAL selection" CHECK
 NO-ARGS S" --sms" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" SMS after Codemasters" CHECK
 MAPPER-KIND @ 1 S" mapper choice does not stay" CHECK
 NO-ARGS S" --mapper" ARG+ S" sega" ARG+ S" --sms" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" explicit Sega mapper" CHECK
 MAPPER-KIND @ 1 S" explicit Sega selected" CHECK
 NO-ARGS S" --mapper" ARG+ 10 COMMAND-TRY BAD-SETTING S" --mapper without name" CHECK
 NO-ARGS S" --mapper" ARG+ S" codemasters" ARG+ 10 COMMAND-TRY BAD-SETTING S" --mapper without file" CHECK
 NO-ARGS S" --mapper" ARG+ S" unknown" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY UNKNOWN-MAPPER S" unknown mapper" CHECK
 NO-ARGS S" --mapper" ARG+ S" sega" ARG+ S" --mapper" ARG+ S" sega" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-SETTING S" --mapper twice" CHECK
 NO-ARGS S" --mapper" ARG+ S" codemasters" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-MAPPER S" mapper cannot turn SG into SMS" CHECK
 NO-ARGS S" --sg" ARG+ S" --mapper" ARG+ S" codemasters" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-MAPPER S" SG with mapper" CHECK
 NO-ARGS S" --mapper" ARG+ S" codemasters-ram" ARG+ S" --sc" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-MAPPER S" SC with mapper" CHECK
 NO-ARGS S" --sg" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" --sg FILE" CHECK KIND @ 0 S" --sg: SG-1000" CHECK
 NO-ARGS S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" FILE again" CHECK KIND @ 0 S" the choice does not stay" CHECK
 NO-ARGS S" --sc" ARG+ 10 COMMAND-TRY BAD-SETTING S" --sc without a file" CHECK
 NO-ARGS S" --sc" ARG+ S" --sms" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-SETTING S" two options" CHECK
 NO-ARGS S" --ntsc" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-SETTING S" an unknown option" CHECK
NO-ARGS S" --pal" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" --pal FILE" CHECK PAL? @ -1 S" --pal: PAL" CHECK
 LINES 313 S" --pal: 313 lines" CHECK CPU-HZ 3546893 S" --pal: the clock" CHECK PICTURE-US 20120 S" --pal: a picture in us" CHECK
NO-ARGS S" --pal" ARG+ S" --sms" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" --pal --sms FILE" CHECK KIND @ 2 S" --pal --sms: Mark III" CHECK
NO-ARGS S" --sc" ARG+ S" --pal" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" --sc --pal FILE" CHECK KIND @ 1 S" --sc --pal: SC-3000" CHECK
NO-ARGS S" --pal" ARG+ S" --pal" ARG+ S" sega-test.sg" ARG+ 10 COMMAND-TRY BAD-SETTING S" --pal twice" CHECK
NO-ARGS S" sega-test.sg" ARG+ 10 COMMAND-TRY 0 S" FILE after --pal" CHECK PAL? @ 0 S" PAL does not stay" CHECK
 LINES 262 S" NTSC: 262 lines" CHECK CPU-HZ 3579545 S" NTSC: the clock" CHECK PICTURE-US 16688 S" NTSC: a picture in us" CHECK
 NO-ARGS S" sega-test.sg" ARG+ S" more" ARG+ 10 COMMAND-TRY BAD-SETTING S" two files" CHECK
 NO-ARGS 10 COMMAND-TRY BAD-SETTING S" nothing" CHECK
 -1 CHOOSE-KIND S" sega-test.sg" DELETE-FILE THROW S" sega-test.sav" DELETE-FILE DROP S" sega-test.zip" DELETE-FILE THROW ;
: TEST-PROFILES ( -- )
 CHOICES-RESET FALSE PAL? ! CART-CLEAR
 2 0 DO
  I KIND ! 32768 CART-SIZE ! MACHINE-START
  IO-KIND @ I S" SG/SC I/O profile" CHECK VDP-KIND @ 0 S" SG/SC TMS profile" CHECK
  MAPPER-KIND @ 0 S" SG/SC unbanked" CHECK CART-RAM-SIZE @ 16384 S" small SG/SC RAM capacity" CHECK
  $42 $8000 WRITE $8000 READ $42 S" small SG/SC cartridge RAM is writable" CHECK
  49152 CART-SIZE ! MACHINE-START CART-RAM-SIZE @ 0 S" large SG/SC has no cartridge RAM" CHECK
  $42 $8000 WRITE $8000 READ 255 S" large SG/SC cartridge remains ROM" CHECK
  PROFILE-LEGACY? TRUE S" large SG/SC is legacy" CHECK
 LOOP
 MARK-III MACHINE-START
 IO-KIND @ 2 S" compat overseas I/O profile" CHECK VDP-KIND @ 1 S" compat early VDP profile" CHECK
 MAPPER-KIND @ 1 S" compat Sega mapper" CHECK CART-RAM-SIZE @ 32768 S" compat cartridge RAM capacity" CHECK
 FM-KIND @ 0 S" compat no FM" CHECK BOOT-KIND @ 0 S" compat original boot policy" CHECK
 0 KIND ! PROFILE-LEGACY? TRUE S" next machine choice does not change running profile" CHECK
 2 KIND ! ;
TEST-KEYS TEST-PADS TEST-FILES TEST-SOUND TEST-BUTTONS TEST-END TEST-STATE TEST-SLOTS TEST-COMMAND TEST-PROFILES
DEPTH 0 S" stack" CHECK
CHECKS @ . .( checks, ) FAILURES @ . .( failures) CR
:NONAME FAILURES @ IF -4599 THROW THEN ; EXECUTE
BYE
