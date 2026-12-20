\ Playing SG-1000, SC-3000 and Mark III / Master System games in a window with sound. From the command line:
\ sigma emu/sega/play.fs [--sg | --sc | --sms | --model compat] [--pal] game.sg   (.sg, .sc, .sms, or a .zip with one of them; the
\ option chooses the machine instead of the ending; --pal makes it a PAL machine). INCLUDE emu/sega/play.fs only loads the words: ALSO SEGA S" game.sms" SEGA-PLAY
[UNDEFINED] SEGA [IF] INCLUDE emu/sega/sega.fs INCLUDE emu/sega/cartridge.fs [THEN]
ALSO SEGA [UNDEFINED] STATE-SAVE PREVIOUS [IF] INCLUDE emu/sega/state.fs [THEN]
REQUIRE-GRAPHICS REQUIRE-EXTENSION REQUIRE-AUDIO
BASE @ DECIMAL
ALSO AUDIO ALSO EXTENSION ALSO GRAPHICS ALSO Z80 ALSO SEGA DEFINITIONS
-4614 CONSTANT BAD-SETTING

\ ---- The host. The tests replace these words by a scripted clock, keyboard, window, gamepads and sound device.
DEFER HOST-NOW ( -- us ) DEFER HOST-WAIT ( ms -- ) DEFER HOST-KEY ( -- key | -1 )
DEFER HOST-HELD? ( key -- flag ) DEFER HOST-SCAN? ( scancode -- flag )
DEFER HOST-SCANS? ( -- flag ) \ keys can be read where they are (a window), not only as characters (a terminal)
DEFER HOST-FOCUS? ( -- flag ) DEFER HOST-CLOSES ( -- n )
DEFER HOST-OPEN ( -- ) DEFER HOST-SHOW ( -- ) DEFER HOST-CLOSE ( -- )
DEFER HOST-PADS ( -- n ) \ reads the gamepads: how many
DEFER HOST-PAD ( n -- x y hat buttons standard? ) \ x and y -32768..32767
DEFER HOST-SOUND-OPEN ( -- ) DEFER HOST-SOUND-CLOSE ( -- )
DEFER HOST-SOUND-WRITE ( c-addr n -- written ) DEFER HOST-SOUND-QUEUED ( -- n )
DEFER HOST-TELL ( c-addr u -- ) \ a line for the player, in the terminal

\ ---- The colours. TMS9918A: from Table 2-3 of the data sheet (Y, R-Y and B-Y in volts, R-Y and B-Y 0.47 for no
\ colour) by R = Y + (R-Y - 0.47), B = Y + (B-Y - 0.47), G = (Y - 0.299 R - 0.114 B) / 0.587, from 0 to 1. Mark III:
\ the 6-bit colours of PIXELS, each 2 bits 0, 85, 170 or 255.
VARIABLE SCALE 3 SCALE ! \ window size
CREATE TMS-RGB $000000 , $000000 , $21C842 , $5EDC78 , $5455ED , $7D76FC , $D4524C , $42ECF5 ,
 $FC5554 , $FF7978 , $D4C154 , $E6CE80 , $21B03B , $C95BBA , $CCCCCC , $FFFFFF , 240 CELLS ALLOT
TMS-RGB 16 CELLS + 240 CELLS ERASE
CREATE SMS-RGB 256 CELLS ALLOT SMS-RGB 256 CELLS ERASE
:NONAME 64 0 DO I 3 AND 85 * 16 LSHIFT I 2 RSHIFT 3 AND 85 * 8 LSHIFT OR I 4 RSHIFT 3 AND 85 * OR SMS-RGB I CELLS + ! LOOP ;
 EXECUTE

\ ---- A line on the picture for 2 seconds: the slot of the state, and what was done with it. It is drawn on a copy,
\ so PIXELS stays what the machine made. Letters of 5 x 7 dots, each dot 2 x 2; only the ones used.
: G, ( char row0 row1 row2 row3 row4 row5 row6 -- ) HERE 8 ALLOT 8 0 DO TUCK 7 I - + C! LOOP DROP ;
CREATE FONT
CHAR 0 $0E $11 $13 $15 $19 $11 $0E G, CHAR 1 $04 $0C $04 $04 $04 $04 $0E G, CHAR 2 $0E $11 $01 $02 $04 $08 $1F G,
CHAR 3 $1E $01 $01 $0E $01 $01 $1E G, CHAR 4 $02 $06 $0A $12 $1F $02 $02 G, CHAR 5 $1F $10 $1E $01 $01 $11 $0E G,
CHAR 6 $06 $08 $10 $1E $11 $11 $0E G, CHAR 7 $1F $01 $02 $04 $08 $08 $08 G, CHAR 8 $0E $11 $11 $0E $11 $11 $0E G,
CHAR 9 $0E $11 $11 $0F $01 $02 $0C G, CHAR A $0E $11 $11 $1F $11 $11 $11 G, CHAR D $1E $11 $11 $11 $11 $11 $1E G,
CHAR E $1F $10 $10 $1E $10 $10 $1F G, CHAR L $10 $10 $10 $10 $10 $10 $1F G, CHAR O $0E $11 $11 $11 $11 $11 $0E G,
CHAR R $1E $11 $11 $1E $14 $12 $11 G, CHAR S $0F $10 $10 $0E $01 $01 $1E G, CHAR T $1F $04 $04 $04 $04 $04 $04 G,
CHAR V $11 $11 $11 $11 $11 $0A $04 G, 0 C,
: GLYPH ( char -- address | 0 ) FONT BEGIN DUP C@ WHILE 2DUP C@ = IF NIP 1+ EXIT THEN 8 + REPEAT 2DROP 0 ;
2000000 CONSTANT OSD-US 12 CONSTANT OSD-X 8 CONSTANT OSD-Y
CREATE OSD-PIXELS MAX-PICTURE-BYTES ALLOT
CREATE OSD-TEXT 64 ALLOT VARIABLE OSD-TEXT# 0 OSD-TEXT# ! VARIABLE OSD-UNTIL
CREATE TOLD 64 ALLOT
: +SLOT ( c-addr u -- c-addr' u' ) \ a space and the slot after it, in TOLD
 TUCK TOLD SWAP MOVE BL OVER TOLD + C! STATE-SLOT @ [CHAR] 0 + OVER TOLD + 1+ C! TOLD SWAP 2 + ;
: OSD! ( c-addr u -- ) +SLOT DUP OSD-TEXT# ! OSD-TEXT SWAP MOVE HOST-NOW OSD-US + OSD-UNTIL ! ;
: OSD? ( -- flag ) OSD-TEXT# @ 0<> OSD-UNTIL @ HOST-NOW - 0 OSD-US 1+ WITHIN AND ; \ a clock set back ends it
: OSD-GLYPH { glyph x y ink -- }
 7 0 DO 5 0 DO glyph J + C@ 16 I RSHIFT AND IF
   y J 2* + 256 * x I 2* + + OSD-PIXELS + ink OVER C! ink OVER 1+ C! ink OVER 256 + C! ink SWAP 257 + C! THEN
 LOOP LOOP ;
: OSD-DRAW { | ink paper -- } \ white on black: colours 63 and 0 of the Mark III, 15 and 1 of the TMS9918A
 IS-SMS @ IF 63 TO ink 0 TO paper ELSE 15 TO ink 1 TO paper THEN
 18 0 DO OSD-Y I + 256 * OSD-X + OSD-PIXELS + OSD-TEXT# @ 12 * 4 + paper FILL LOOP
 OSD-TEXT# @ 0 ?DO OSD-TEXT I + C@ GLYPH ?DUP IF OSD-X 3 + I 12 * + OSD-Y 2 + ink OSD-GLYPH THEN LOOP ;
: SHOWN-PIXELS ( -- address ) \ the picture to show: PIXELS, or its copy with the line
 OSD? IF PIXELS OSD-PIXELS PICTURE-BYTES MOVE OSD-DRAW OSD-PIXELS ELSE PIXELS THEN ;
: DRAW-PICTURE ( -- ) SHOWN-PIXELS 256 DISPLAY-LINES @ IS-SMS @ IF SMS-RGB ELSE TMS-RGB THEN 0 0 -1 GFX-INDEXED ;

\ ---- The real host
VARIABLE HOST-HEIGHT
VARIABLE OLD-TARGET VARIABLE WINDOW? \ a picture in a terminal has no focus to lose
: REAL-NOW ( -- us ) UTIME DROP ;
: HOST-RESIZE ( -- )
 256 DISPLAY-LINES @ GFX-INIT 256 SCALE @ * DISPLAY-LINES @ SCALE @ * WINDOW-SIZE
 DISPLAY-LINES @ HOST-HEIGHT ! ;
: REAL-OPEN ( -- )
 GFX-TARGET@ OLD-TARGET ! SCREEN DRAW-TO HOST-RESIZE
 0 WINDOW-FIT FALSE WINDOW-SMOOTH TRUE WINDOW-KEEP-OPEN ;
: REAL-SHOW ( -- ) DISPLAY-LINES @ HOST-HEIGHT @ <> IF HOST-RESIZE THEN DRAW-PICTURE SHOW WINDOW-OPEN? WINDOW? ! ;
: REAL-FOCUS? ( -- flag ) WINDOW? @ 0= WINDOW-FOCUSED? OR ;
: REAL-CLOSE ( -- ) FALSE WINDOW-KEEP-OPEN WINDOW-CLOSE FALSE WINDOW? ! OLD-TARGET @ DRAW-TO ;
VARIABLE PADS-GONE \ no way to read gamepads here: do not try again
: REAL-PADS ( -- n ) PADS-GONE @ IF 0 EXIT THEN GAMEPAD-POLL DUP 0< IF DROP 0 TRUE PADS-GONE ! THEN ;
: REAL-PAD { n -- x y hat buttons standard? }
 0 n GAMEPAD-AXIS 1 n GAMEPAD-AXIS 0 n GAMEPAD-HAT n GAMEPAD-BUTTONS n GAMEPAD-MAPPED? ;
VARIABLE PCM
: REAL-SOUND-OPEN ( -- ) 48000 1 8192 PCM-OPEN THROW PCM ! ;
: REAL-SOUND-WRITE ( c-addr n -- written ) PCM @ PCM-WRITE THROW ;
: REAL-SOUND-QUEUED ( -- n ) PCM @ PCM-QUEUED THROW ;
: REAL-SOUND-CLOSE ( -- ) PCM @ IF PCM @ PCM-CLOSE THROW 0 PCM ! THEN ; \ kept for another try when it fails
: REAL-SCANS? ( -- flag ) WINDOW? @ ;
: HOST-REAL ( -- )
 ['] REAL-NOW IS HOST-NOW ['] MS IS HOST-WAIT ['] INKEY IS HOST-KEY ['] KEY-HELD? IS HOST-HELD? ['] SCAN-HELD? IS HOST-SCAN? ['] REAL-SCANS? IS HOST-SCANS?
 ['] REAL-FOCUS? IS HOST-FOCUS? ['] WINDOW-CLOSES IS HOST-CLOSES
 ['] REAL-OPEN IS HOST-OPEN ['] REAL-SHOW IS HOST-SHOW ['] REAL-CLOSE IS HOST-CLOSE
 ['] REAL-PADS IS HOST-PADS ['] REAL-PAD IS HOST-PAD
 ['] REAL-SOUND-OPEN IS HOST-SOUND-OPEN ['] REAL-SOUND-CLOSE IS HOST-SOUND-CLOSE
 ['] REAL-SOUND-WRITE IS HOST-SOUND-WRITE ['] REAL-SOUND-QUEUED IS HOST-SOUND-QUEUED ;
: REAL-TELL ( c-addr u -- ) ." Sega: " TYPE CR ;
' REAL-TELL IS HOST-TELL
HOST-REAL

\ ---- Keys of the player
27 CONSTANT QUIT-KEY K-F2 CONSTANT STOP-KEY K-F5 CONSTANT POWER-KEY
K-F3 CONSTANT PAUSE-KEY 13 CONSTANT ENTER-KEY \ the pause button: F3, and Enter but on the SC-3000
K-F4 CONSTANT RESET-KEY \ the reset button of the Master System, while held
K-F9 CONSTANT STATE-SAVE-KEY K-F12 CONSTANT STATE-LOAD-KEY \ the whole machine to the state file of the slot and back (state.fs)
K-F10 CONSTANT SLOT-UP-KEY K-F11 CONSTANT SLOT-DOWN-KEY \ the slot 0-9, around: after 9 comes 0
: HELD? ( key -- flag ) \ a letter counts with and without Shift
 DUP 0= IF EXIT THEN DUP HOST-HELD? IF DROP TRUE EXIT THEN
 DUP 32 OR [CHAR] a [CHAR] z 1+ WITHIN OVER 128 < AND IF 32 XOR HOST-HELD? ELSE DROP FALSE THEN ;

\ ---- The SC-3000 keyboard (Charles MacDonald, "Sega SC-3000H hardware notes", section 5). A key is row * 16 + bit:
\ bits 0-7 port A, 8-11 port B bits 0-3. Each key of the PC: its scancode (where it is, read in a window), its
\ character (read in a terminal; 0 none) and the key of the SC-3000. The PC keys are where the keys of the SC-3000
\ are on a Japanese keyboard; see the docs for the whole table.
CREATE KEYMAP 80 3 * CELLS ALLOT VARIABLE KEYMAP#
: KEY, ( scancode char key -- ) KEYMAP KEYMAP# @ 3 * CELLS + >R R@ 2 CELLS + ! R@ CELL+ ! R> ! 1 KEYMAP# +! ;
: AT ( row bit -- key ) SWAP 16 * + ;
: SC-OF ( char -- scancode ) \ the scancode of a letter, digit or sign on the keys
 DUP [CHAR] A [CHAR] Z 1+ WITHIN IF [CHAR] A - SC-A + EXIT THEN
 DUP [CHAR] 1 [CHAR] 9 1+ WITHIN IF [CHAR] 1 - SC-1 + EXIT THEN
 CASE [CHAR] 0 OF SC-0 ENDOF [CHAR] - OF SC-MINUS ENDOF [CHAR] ^ OF SC-EQUALS ENDOF [CHAR] , OF SC-COMMA ENDOF
  [CHAR] . OF SC-PERIOD ENDOF [CHAR] / OF SC-SLASH ENDOF [CHAR] ; OF SC-SEMICOLON ENDOF [CHAR] : OF SC-APOSTROPHE ENDOF
  [CHAR] @ OF SC-LEFTBRACKET ENDOF [CHAR] [ OF SC-RIGHTBRACKET ENDOF [CHAR] ] OF SC-BACKSLASH ENDOF ENDCASE ;
: ROW, ( row c-addr u -- ) \ the keys of a row from bit 0; ~ for none or one added apart
 0 ?DO OVER I AT OVER I + C@ DUP [CHAR] ~ = IF 2DROP ELSE
  DUP SC-OF SWAP DUP [CHAR] A [CHAR] Z 1+ WITHIN 32 AND OR ROT KEY, THEN LOOP 2DROP ;
:NONAME
 0 S" 1QAZ~,KI8" ROW, 1 S" 2WSX~.LO9" ROW, 2 S" 3EDC~/;P0" ROW, 3 S" 4RFV~~:@-" ROW, 4 S" 5TGB~~][^" ROW,
 5 S" 6YHN" ROW, 6 S" 7UJM" ROW,
 SC-NONUSHASH 0 4 6 AT KEY, \ ] also where a Japanese keyboard may give it
 SC-SPACE 32 1 4 AT KEY, SC-RETURN 13 5 6 AT KEY,
 SC-INTERNATIONAL2 0 0 4 AT KEY, SC-RALT 0 0 4 AT KEY, \ ENG DIER'S: katakana/hiragana, right Alt
 SC-HOME K-HOME 2 4 AT KEY, \ HOME CLR
 SC-BACKSPACE K-BACKSPACE 3 4 AT KEY, SC-INSERT K-INSERT 3 4 AT KEY, SC-DELETE K-DELETE 3 4 AT KEY, \ INS DEL
 SC-INTERNATIONAL1 0 3 5 AT KEY, \ pi: the key with backslash and ro
 SC-INTERNATIONAL3 0 5 8 AT KEY, SC-GRAVE 0 5 8 AT KEY, \ yen
 SC-DOWN K-DOWN 4 5 AT KEY, SC-LEFT K-LEFT 5 5 AT KEY, SC-RIGHT K-RIGHT 6 5 AT KEY, SC-UP K-UP 6 6 AT KEY,
 SC-TAB 9 5 11 AT KEY, \ FUNC
 SC-END K-END 6 8 AT KEY, SC-PAUSE K-PAUSE 6 8 AT KEY, \ BREAK
 SC-LALT 0 6 9 AT KEY, \ GRAPH
 SC-LCTRL 0 6 10 AT KEY, SC-RCTRL 0 6 10 AT KEY, SC-LSHIFT 0 6 11 AT KEY, SC-RSHIFT 0 6 11 AT KEY,
 ; EXECUTE
: PRESS-KEY ( key -- ) \ 0 in its row
 16 /MOD { bit row } bit 8 < IF KEYS-A bit ELSE KEYS-B bit 8 - THEN
 1 SWAP LSHIFT INVERT SWAP row + DUP C@ ROT AND SWAP C! ;
: SC-KEYS ( -- ) \ into KEYS-A and KEYS-B
 HOST-SCANS? { scans }
 KEYMAP# @ 0 ?DO KEYMAP I 3 * CELLS + DUP scans IF @ HOST-SCAN? ELSE CELL+ @ HELD? THEN
  IF 2 CELLS + @ PRESS-KEY ELSE DROP THEN LOOP ;

\ ---- The pads. A mask: bit 0 up, 1 down, 2 left, 3 right, 4 button 1, 5 button 2, 6 start (the pause button).
\ Pad 1 is the arrows, Z (button 1) and X (button 2), and the first gamepad; pad 2 the second gamepad. On the
\ SC-3000 Z and X are letters, and the arrows are both the cursor keys and pad 1.
\ Gamepads of the standard layout: button 1 is the lower or the left one (south, west), button 2 the right or the
\ upper one (east, north); others: button 1 is 0 or 3, button 2 1 or 2, start 9 or 11.
CREATE AXES-SEEN 4 ALLOT \ an unknown pad gives -32768 until it is touched
: AXIS ( value axis pad standard? -- value )
 IF 2DROP EXIT THEN 2* + AXES-SEEN + OVER -32768 <> IF 1 OVER C! THEN C@ 0= IF DROP 0 THEN ;
: PAD-BITS { pad | x y hat bits standard -- mask }
 pad HOST-PAD TO standard TO bits TO hat TO y TO x
 x 0 pad standard AXIS TO x y 1 pad standard AXIS TO y
 standard IF bits 5 AND 0<> 16 AND bits 10 AND 0<> 32 AND OR bits 64 AND OR bits 11 RSHIFT 15 AND OR
 ELSE bits 9 AND 0<> 16 AND bits 6 AND 0<> 32 AND OR bits $A00 AND 0<> 64 AND OR THEN
 y -16384 < hat 1 AND OR IF 1 OR THEN y 16384 > hat 4 AND OR IF 2 OR THEN
 x -16384 < hat 8 AND OR IF 4 OR THEN x 16384 > hat 2 AND OR IF 8 OR THEN ;
: NO-OPPOSITES ( mask -- mask ) \ a real cross cannot be pressed on both sides, and some games fail then
 DUP 3 AND 3 = IF 3 INVERT AND THEN DUP 12 AND 12 = IF 12 INVERT AND THEN ;
: KEY-PAD ( -- mask )
 K-UP HELD? 1 AND K-DOWN HELD? 2 AND OR K-LEFT HELD? 4 AND OR K-RIGHT HELD? 8 AND OR
 IS-SC @ 0= IF [CHAR] z HELD? 16 AND OR [CHAR] x HELD? 32 AND OR THEN ;
VARIABLE START-DOWN \ a start button was held at the last poll
: PADS-READ ( -- start? ) \ into PAD-A and PAD-B; true when a start button has just been pressed
 HOST-PADS { pads } KEY-PAD pads 0> IF 0 PAD-BITS OR THEN pads 1 > IF 1 PAD-BITS ELSE 0 THEN
 HOST-FOCUS? 0= IF 2DROP 0 0 THEN { p1 p2 }
 p1 p2 OR 64 AND 0<> DUP START-DOWN @ 0= AND SWAP START-DOWN !
 p1 NO-OPPOSITES 63 AND p2 NO-OPPOSITES 63 AND { a b }
 a b 3 AND 6 LSHIFT OR 255 XOR PAD-A ! b 2 RSHIFT 15 XOR PAD-B ! ;

\ ---- Sound: the samples of each picture, 48000 a second, to one PCM stream. The stream sets the speed.
TRUE VALUE SOUND-ON           \ FALSE TO SOUND-ON: the next game is silent
VARIABLE SOUND-OPEN?
2400 CONSTANT SOUND-GOAL      \ samples in the stream after each picture: 50 ms
VARIABLE SOUND-GAPS VARIABLE SOUND-LOST \ of the last run: how often the stream was empty; samples that were left out
VARIABLE SOUND-ERROR          \ of the last run: why the stream did not open, or 0
VARIABLE RESUMED              \ after a pause the stream is empty, which is no gap
VARIABLE RAN-DRY               \ the stream was empty after this picture: the game is behind
CREATE FILLING SOUND-GOAL 2* ALLOT
: SOUND-PUT ( c-addr n -- ) TUCK HOST-SOUND-WRITE - SOUND-LOST +! ;
: LEVEL ( -- n ) SAMPLE# @ IF SAMPLES SAMPLE# @ 1- 2* + W@ ELSE 0 THEN ; \ the last sample
: SOUND-FILL ( -- ) \ the level the PSG holds, so that there is no click
 LEVEL SOUND-GOAL 0 DO DUP FILLING I 2* + W! LOOP DROP FILLING SOUND-GOAL SOUND-PUT ;
: SOUND-STOP ( -- ) SOUND-OPEN? @ IF HOST-SOUND-CLOSE FALSE SOUND-OPEN? ! THEN ; \ after an error the next run tries again
: SOUND-START ( -- ) \ without a sound device the game goes on silent, at the speed of the clock
 SOUND-STOP 0 SOUND-GAPS ! 0 SOUND-LOST ! FALSE RESUMED ! FALSE RAN-DRY ! 0 SOUND-ERROR !
 SOUND-ON IF ['] HOST-SOUND-OPEN CATCH ?DUP IF SOUND-ERROR ! EXIT THEN TRUE SOUND-OPEN? ! SOUND-FILL THEN ;
: SOUND-SEND ( -- ) \ after each picture
 SOUND-OPEN? @ 0= IF EXIT THEN
 HOST-SOUND-QUEUED 0= DUP RAN-DRY ! IF RESUMED @ 0= IF 1 SOUND-GAPS +! THEN SOUND-FILL THEN FALSE RESUMED !
 SAMPLES SAMPLE# @ SOUND-PUT ;

\ ---- Time. A picture lasts 59736 T-states of 3579545 Hz: about 16688 us. With sound, the game waits while the
\ stream holds more than SOUND-GOAL samples, but never more than 34 waits of 1 ms (two pictures); without sound it
\ keeps to the clock.
VARIABLE QUITTING VARIABLE STOPPED VARIABLE CLOSES-BEFORE VARIABLE START-US VARIABLE LAST-US VARIABLE SKIPPED
VARIABLE PICTURES-RUN VARIABLE PICTURES-SHOWN VARIABLE TIMES-LATE VARIABLE CLOCK-JUMPS VARIABLE SINCE-START \ of the last run
: PICTURE-US ( -- us ) FRAME-T 1000000 CPU-HZ */ ;
: REBASE ( us -- ) DUP LAST-US ! START-US ! 0 SINCE-START ! ;
: DUE ( -- us ) SINCE-START @ FRAME-T 1000000 * CPU-HZ */ START-US @ + ;
: CLOCK ( -- us ) \ the clock of the computer may be set while a game runs
 HOST-NOW DUP LAST-US @ - 0 1000001 WITHIN IF DUP LAST-US ! EXIT THEN 1 CLOCK-JUMPS +! DUP REBASE ;
: SOUND-PACE ( -- late-us ) \ a stream that ran dry was filled again: no wait then, and behind
 RAN-DRY @ IF PICTURE-US CLOCK REBASE EXIT THEN
 0 BEGIN HOST-SOUND-QUEUED SOUND-GOAL > OVER 34 < AND WHILE 1 HOST-WAIT 1+ REPEAT DROP
 HOST-SOUND-QUEUED SOUND-GOAL 2/ < IF PICTURE-US ELSE 0 THEN CLOCK REBASE ; \ little in the stream: behind
: CLOCK-PACE ( -- late-us )
 1 SINCE-START +! BEGIN CLOCK DUE - DUP -1000 < WHILE DROP 1 HOST-WAIT REPEAT
 DUP 100000 > IF 1 TIMES-LATE +! LAST-US @ REBASE THEN ; \ too slow: the delay is not made up later
: PACE ( -- late-us ) SOUND-OPEN? @ IF SOUND-PACE ELSE CLOCK-PACE THEN ;
: SHOW-PICTURE ( late-us -- ) \ a slow computer shows at least every third picture
 14000 > SKIPPED @ 2 < AND IF 1 SKIPPED +! EXIT THEN 0 SKIPPED ! HOST-SHOW 1 PICTURES-SHOWN +! ;

\ ---- The cartridge RAM of the Mark III goes to game.sav every 300 pictures (when it changed) and at the end
300 CONSTANT SAVE-EVERY
VARIABLE SAVE-ERROR \ of the last try while the game ran, or 0; the try at the end throws
: SAVE-SOMETIMES ( -- ) PICTURES-RUN @ SAVE-EVERY MOD 0= IF ['] SAVE-STORE CATCH SAVE-ERROR ! THEN ;

\ ---- The state of the machine: F9 saves and F12 loads the slot, F10 and F11 choose it. Each is told in the terminal
\ and on the picture. An error is told, and the game goes on as it was.
VARIABLE STATE-ERROR \ of the last try, or 0
DEFER ERROR-TELL ( n -- ) \ the command line below
: STATE-TELL { error a n b k -- } \ a n for the terminal, b k for the picture; the slot comes after both
 error STATE-ERROR ! error IF S" ERROR" OSD! error ERROR-TELL ELSE b k OSD! a n +SLOT HOST-TELL THEN ;
: STATE-STORE ( -- ) ['] STATE-SAVE CATCH S" state saved, slot" S" SAVED" STATE-TELL ;
: STATE-BACK ( -- ) ['] STATE-LOAD CATCH S" state loaded, slot" S" LOADED" STATE-TELL ;
: SLOT-STEP ( n -- ) STATE-SLOT @ + 10 + 10 MOD STATE-SLOT ! S" SLOT" OSD! S" slot" +SLOT HOST-TELL ;

\ ---- The loop
: KEYS-READ ( -- start? ) KEYS-UP HOST-FOCUS? IF IS-SC @ IF SC-KEYS THEN THEN PADS-READ ;
: POLL { | powering stopping pausing storing restoring -- }
 BEGIN HOST-KEY DUP -1 <> WHILE
  DUP QUIT-KEY = IF TRUE QUITTING ! THEN DUP POWER-KEY = IF TRUE TO powering THEN
  DUP STOP-KEY = IF TRUE TO stopping THEN DUP PAUSE-KEY = IF TRUE TO pausing THEN
  DUP STATE-SAVE-KEY = IF TRUE TO storing THEN DUP STATE-LOAD-KEY = IF TRUE TO restoring THEN
  DUP SLOT-UP-KEY = IF 1 SLOT-STEP THEN DUP SLOT-DOWN-KEY = IF -1 SLOT-STEP THEN
  ENTER-KEY = IS-SC @ 0= AND IF TRUE TO pausing THEN
 REPEAT DROP
 HOST-CLOSES CLOSES-BEFORE @ <> IF TRUE QUITTING ! THEN
 stopping IF STOPPED @ 0= STOPPED ! TRUE RESUMED ! THEN
 powering IF SAVE-STORE MACHINE-START THEN storing IF STATE-STORE THEN restoring IF STATE-BACK THEN
 KEYS-READ pausing OR STOPPED @ 0= AND IF PAUSE THEN
 IS-SMS @ HOST-FOCUS? AND IF RESET-KEY HOST-HELD? ELSE FALSE THEN RESET-BUTTON ! ;
: GAME-LOOP ( -- )
 HOST-OPEN HOST-SHOW HOST-CLOSES CLOSES-BEFORE ! SOUND-START HOST-NOW REBASE
 BEGIN POLL QUITTING @ 0= WHILE
  STOPPED @ IF 20 HOST-WAIT HOST-SHOW HOST-NOW REBASE
  ELSE FRAME 1 PICTURES-RUN +! SOUND-SEND SAVE-SOMETIMES PACE SHOW-PICTURE THEN
 REPEAT ;
: AFTER ( error xt -- error ) CATCH OVER IF DROP ELSE NIP THEN ; \ the first error counts
: PLAY-RUN ( -- ) \ until Esc or the close button; the machine keeps its state
 SCALE @ 1 9 WITHIN 0= IF BAD-SETTING THROW THEN
 FALSE QUITTING ! FALSE STOPPED ! 0 SKIPPED ! 0 PICTURES-RUN ! 0 PICTURES-SHOWN ! 0 TIMES-LATE ! 0 CLOCK-JUMPS !
 0 SAVE-ERROR ! FALSE START-DOWN ! AXES-SEEN 4 ERASE 0 STATE-SLOT ! 0 OSD-TEXT# !
 ['] GAME-LOOP CATCH ['] SAVE-STORE AFTER ['] SOUND-STOP AFTER ['] HOST-CLOSE AFTER KEYS-UP 0 RESET-BUTTON ! THROW ;
: SEGA-PLAY ( c-addr u -- ) LOAD-GAME MACHINE-START PLAY-RUN ;

\ ---- The command line
: ERROR-TEXT ( n -- )
 CASE
 -4590 OF ." the game used IM 0 with a byte on the bus that is not RST" ENDOF
 NOT-A-GAME OF ." the file must be .sg, .sc, .sms or .zip (or choose the machine with --sg, --sc or --sms)" ENDOF
 TOO-LARGE OF ." the game is too large: at most 48 KiB on the SG-1000 and the SC-3000, 2 MiB on the Mark III" ENDOF
 NOT-ONE-GAME OF ." the ZIP file must hold exactly one .sg, .sc or .sms file" ENDOF
 BAD-SAVE OF ." the save file (.sav beside the game) cannot be written, or its size is not 32768 bytes" ENDOF
 BAD-SETTING OF ." invalid option or setting; use --help" ENDOF
 MODEL-UNAVAILABLE OF ." model unavailable for this machine or TV setting; use --help" ENDOF
 UNKNOWN-MODEL OF ." unknown model name; use --help" ENDOF
 UNKNOWN-MAPPER OF ." unknown mapper name; use --help" ENDOF
 BAD-MAPPER OF ." mapper is not valid for this machine or ROM size; use --help" ENDOF
 UNSUPPORTED-VDP-MODE OF ." NTSC 240-line mode is not supported" ENDOF
 UNSUPPORTED-OPEN-BUS OF ." unconnected bus reads are not implemented for this experimental configuration" ENDOF
 UNSUPPORTED-JP-IO-CONTROL OF ." Japanese I/O disable control is not implemented" ENDOF
 BAD-STATE OF ." the state file (.state beside the game) is not one of this version" ENDOF
 STATE-OTHER OF ." the state file is of another game, machine, or of NTSC / PAL" ENDOF
 NO-STATE OF ." no state saved in this slot yet (F9 saves one)" ENDOF
 STATE-LEGACY OF ." legacy state cannot represent this model, mapper or ROM capacity" ENDOF
 DUP -1024 -511 WITHIN IF ." cannot read or write a file, " THEN DUP ." error " . ENDCASE ;
: MAPPER-USAGE ( -- )
 ." --mapper sega (default for SMS), codemasters, codemasters-ram (8 KiB RAM), or msx (4 x 8 KiB)." CR
 ." Korean multicarts: korean-188 (128 Hap), korean-msx (75/125 in 1), korean-32k (11 Hap)." CR
 ." Hi-Com 3-in-1 cartridges: hicom (32 KiB switching at $FFFF)." CR
 ." SG expansion cartridges: sg-castle or sg-taiwan-a (SG only, exactly 32 KiB ROM)." CR
 ." Other mapper overrides require SMS. Codemasters and SG expansion RAM use .state, not .sav." CR ;
: USAGE ( -- ) ." Usage: sigma emu/sega/play.fs [--sg | --sc | --sms | --model NAME] [--mapper NAME] [--pal] FILE" CR
 ." FILE: .sg, .sc, .sms, or a ZIP with one." CR
 ." The ending chooses the machine: .sg the SG-1000, .sc the SC-3000, .sms the Mark III / Master System." CR
 ." --sg, --sc and --sms choose it instead. --pal: a PAL machine, 50 pictures a second." CR
 ." --model compat selects the existing SMS-compatible machine, including with another file ending." CR
 ." NTSC compatibility models: jp-compat, jp-fm-compat, mark3-compat, mark3-fm-compat." CR
 ." These use documented approximations; they are not verified physical hardware presets." CR
 ." Reserved models (not implemented): mark3, mark3-fm, sms-jp, sms-export-early, sms-export-late." CR
 MAPPER-USAGE
 ." Pad 1: arrows, Z = button 1, X = button 2, and the first gamepad; pad 2: the second gamepad." CR
 ." Enter or F3 = pause button (on the SC-3000 only F3: the RESET key), F4 = reset button of the Master System," CR
 ." F2 = stop, F5 = power on again, F9 = save the state, F12 = load it again, Esc = quit." CR
 ." F10 = next slot of the state, F11 = slot before; 10 slots, 0 at the start." CR
 ." SC-3000: the keyboard as on a Japanese keyboard." CR
 ." The state goes beside the game: slot 0 to .state, slots 1-9 to .state1 - .state9." CR ;
: ONCE ( flag -- ) IF BAD-SETTING THROW THEN ; \ an option given twice
: OPTION? ( c-addr u -- flag ) \ an option, taken; each kind of option at most once
 2DUP S" --pal" COMPARE 0= IF 2DROP PAL? @ ONCE TRUE PAL? ! TRUE EXIT THEN
 2DUP S" --mapper" COMPARE 0= IF 2DROP CHOSEN-MAPPER @ 0< 0= ONCE
  NEXT-ARG DUP 0= IF 2DROP BAD-SETTING THROW THEN MAPPER-NAME CHOOSE-MAPPER TRUE EXIT THEN
 2DUP S" --model" COMPARE 0= IF 2DROP CHOSEN-KIND @ 0< 0= ONCE
  NEXT-ARG DUP 0= IF 2DROP BAD-SETTING THROW THEN MODEL-NAME CHOOSE-MODEL TRUE EXIT THEN
 2DUP 3 MIN S" --s" COMPARE 0= CHOSEN-KIND @ 0< 0= AND ONCE
 2DUP S" --sg" COMPARE 0= IF 2DROP 0 CHOOSE-KIND TRUE EXIT THEN
 2DUP S" --sc" COMPARE 0= IF 2DROP 1 CHOOSE-KIND TRUE EXIT THEN
 S" --sms" COMPARE 0= IF 2 CHOOSE-KIND TRUE EXIT THEN FALSE ;
CREATE COMMAND-FILE 1024 ALLOT
: COMMAND-PLAY ( -- )
 NEXT-ARG 2DUP S" --help" COMPARE 0= IF 2DROP USAGE EXIT THEN
 CHOICES-RESET FALSE PAL? ! BEGIN 2DUP OPTION? WHILE 2DROP NEXT-ARG REPEAT
 DUP 1 1001 WITHIN 0= IF 2DROP BAD-SETTING THROW THEN OVER C@ [CHAR] - = IF 2DROP BAD-SETTING THROW THEN
 NEXT-ARG NIP IF 2DROP BAD-SETTING THROW THEN
 TUCK COMMAND-FILE SWAP MOVE COMMAND-FILE SWAP SEGA-PLAY ;
:NONAME ( n -- ) ." Sega: " ERROR-TEXT CR ; IS ERROR-TELL
: PLAY-ARGUMENT ( -- ) ['] COMMAND-PLAY CATCH ?DUP IF ." Sega: " ERROR-TEXT CR QUIT THEN ;
\ As a library: no argument, or -e first.
: PLAY-START ( -- ) 1 ARG DUP 0= IF 2DROP EXIT THEN S" -e" COMPARE 0= IF EXIT THEN PLAY-ARGUMENT BYE ;
PREVIOUS PREVIOUS PREVIOUS PREVIOUS PREVIOUS DEFINITIONS
BASE !
\ A script that loads play.fs for its words, with arguments of its own, defines NO-PLAY-START first
[UNDEFINED] NO-PLAY-START [IF] ALSO SEGA ' PLAY-START PREVIOUS EXECUTE [THEN]
