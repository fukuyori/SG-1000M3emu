\ Games from files, and the cartridge RAM of the Mark III in a file beside the game. Loaded after emu/sega/sega.fs,
\ into the vocabulary SEGA. Nothing is unpacked to the disk.
\ - A file: .sg (SG-1000), .sc (SC-3000), .sms (Mark III), or a .zip with exactly one of them; case is ignored.
\   CHOOSE-KIND (0 1 2, or -1 for none) overrides the ending. A file whose size is 512 more than a multiple of
\   16 KiB starts with a header of 512 bytes (from a copier), which is left out.
\ - Sizes: at most 48 KiB on the SG-1000 and the SC-3000, 2 MiB on the Mark III; at least 1 byte.
\ - The cartridge RAM of the Mark III (32 KiB) is kept in game.sav beside game.sms or game.zip, once the game has put
\   it in slot 2 (no header says whether a cartridge has a battery). The file holds just these bytes; one of
\   another size is not used, and stays as it is.
\ - The name of game.state (state.fs) is kept for every machine.
\ - CHOOSE-MAPPER overrides the SMS mapper or explicitly selects a 32KiB SG expansion cartridge.
\   Codemasters and SG expansion RAM are volatile: no .sav is read or written.
REQUIRE-EXTENSION \ ZIP-OPEN and its words
BASE @ DECIMAL ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS
-4610 CONSTANT NOT-A-GAME   \ not .sg, .sc, .sms or .zip
-4611 CONSTANT TOO-LARGE    \ for its machine
-4612 CONSTANT NOT-ONE-GAME \ a ZIP file without exactly one game
-4613 CONSTANT BAD-SAVE
-514 CONSTANT NO-FILE \ of OPEN-FILE
VARIABLE CHOSEN-KIND -1 CHOSEN-KIND ! \ -1: by the ending of the file
VARIABLE CHOSEN-MODEL -1 CHOSEN-MODEL ! \ -1 by the ending; 0 explicitly selects SMS compat
VARIABLE CHOSEN-MAPPER -1 CHOSEN-MAPPER ! \ file-loading override, not running hardware state
: CHOOSE-KIND ( kind -- ) CHOSEN-KIND ! ;
: CHOOSE-MODEL ( model -- ) DUP MODEL-CHECK DUP CHOSEN-MODEL ! DROP 2 CHOOSE-KIND ;
: CHOOSE-MAPPER ( mapper -- ) DUP MAPPER-CHECK CHOSEN-MAPPER ! ;
: CHOICES-RESET ( -- ) -1 CHOOSE-KIND -1 CHOSEN-MODEL ! -1 CHOSEN-MAPPER ! ;

: LETTER= ( char char -- flag ) OVER - DUP 0= SWAP ABS 32 = ROT 32 OR [CHAR] a [CHAR] z 1+ WITHIN AND OR ;
: ENDS? { a n b m -- flag } \ a n ends with b m, case ignored
 n m < IF FALSE EXIT THEN m 0 ?DO a n + m - I + C@ b I + C@ LETTER= 0= IF FALSE UNLOOP EXIT THEN LOOP TRUE ;
: NAME-KIND ( c-addr u -- kind | -1 ) \ by the ending
 2DUP S" .sg" ENDS? IF 2DROP 0 EXIT THEN 2DUP S" .sc" ENDS? IF 2DROP 1 EXIT THEN
 S" .sms" ENDS? IF 2 ELSE -1 THEN ;
: HIDDEN? { a n | from -- flag } \ the ._ files that macOS adds
 n 0 ?DO a I + C@ [CHAR] / = IF I 1+ TO from THEN LOOP a from + n from - 2 MIN S" ._" COMPARE 0= ;
: GAME-NAME? ( c-addr u -- flag ) 2DUP HIDDEN? IF 2DROP FALSE EXIT THEN NAME-KIND 0< 0= ;

: NAME-END { a n -- n2 } \ without the ending, if there is one
 n BEGIN DUP 0> WHILE 1- a OVER + C@ DUP [CHAR] / = OVER [CHAR] \ = OR IF 2DROP n EXIT THEN [CHAR] . = IF EXIT THEN REPEAT DROP n ;

\ ---- The save file, read before anything of the running game is changed
32768 CONSTANT SAVE-SIZE
CREATE SAVED-RAM SAVE-SIZE ALLOT  \ what is in the file
CREATE LOADED-RAM SAVE-SIZE ALLOT \ the save of the game being loaded
CREATE SAVE-FILE 1024 ALLOT VARIABLE SAVE-FILE# 0 SAVE-FILE# ! \ its name, 0 for none
CREATE NEXT-FILE 1024 ALLOT VARIABLE NEXT-FILE# \ that of the game being loaded
CREATE NEW-FILE 1024 ALLOT
VARIABLE RAM-LOADED \ -1: a state was loaded (state.fs); its cartridge RAM goes to game.sav even before the game uses it
VARIABLE GAME-A VARIABLE GAME-N \ the name of the file being loaded
: ENDING> { a n buffer b k | m -- u } \ the name of the game with the ending b k in place of its own
 a n NAME-END TO m m 1000 > IF BAD-SAVE THROW THEN a buffer m MOVE b buffer m + k MOVE m k + ;
: SAVE-NAME> ( c-addr u buffer -- u ) S" .sav" ENDING> ; \ game.sav
CREATE STATE-FILE 1024 ALLOT VARIABLE STATE-FILE# 0 STATE-FILE# ! \ game.state (state.fs), on every machine; 0 for none
CREATE NEXT-STATE 1024 ALLOT VARIABLE NEXT-STATE#
: SAVE-NAME ( -- c-addr u ) SAVE-FILE SAVE-FILE# @ ;
: SIZE-OK? ( file -- flag ) FILE-SIZE THROW SAVE-SIZE S>D D= ;
: SAVE-BYTES ( file -- ) \ a file of another size is not ours
 >R R@ SIZE-OK? 0= IF BAD-SAVE THROW THEN LOADED-RAM SAVE-SIZE R> READ-FILE THROW SAVE-SIZE <> IF BAD-SAVE THROW THEN ;
: SAVE-READ ( c-addr u -- ) \ into LOADED-RAM; zeros when there is no file
 LOADED-RAM SAVE-SIZE ERASE R/O BIN OPEN-FILE DUP NO-FILE = IF 2DROP EXIT THEN THROW
 DUP >R ['] SAVE-BYTES CATCH DUP IF NIP THEN R> CLOSE-FILE DROP THROW ;

: CARTRIDGE! ( c-addr u kind -- ) \ checks the game and reads its save; only then replaces the game
 CHOSEN-KIND @ 0< 0= IF DROP CHOSEN-KIND @ THEN { machine } \ a local named kind would hide KIND
 CHOSEN-MODEL @ 0< 0= IF CHOSEN-MODEL @ MODEL-CHECK machine 2 <> IF MODEL-UNAVAILABLE THROW THEN THEN
 CHOSEN-MODEL @ 12 16 WITHIN PAL? @ AND IF MODEL-UNAVAILABLE THROW THEN
 CHOSEN-MAPPER @ 0< 0= IF CHOSEN-MAPPER @ MAPPER-CHECK
  CHOSEN-MAPPER @ machine MAPPER-FOR-KIND? 0= IF BAD-MAPPER THROW THEN THEN
 machine 2 = IF CHOSEN-MAPPER @ 0< IF 1 ELSE CHOSEN-MAPPER @ THEN
 ELSE CHOSEN-MAPPER @ 9 11 WITHIN IF CHOSEN-MAPPER @ ELSE 0 THEN THEN { mapper }
 DUP 16384 MOD 512 = IF 512 /STRING THEN
 DUP 0= IF NOT-A-GAME THROW THEN DUP machine 2 = IF CART-LIMIT ELSE 49152 THEN > IF TOO-LARGE THROW THEN
 mapper 9 11 WITHIN IF DUP 32768 <> IF BAD-MAPPER THROW THEN THEN
 LOADED-RAM SAVE-SIZE ERASE 0 NEXT-FILE# ! GAME-A @ GAME-N @ NEXT-STATE S" .state" ENDING> NEXT-STATE# !
 mapper 1 = IF GAME-A @ GAME-N @ NEXT-FILE SAVE-NAME> NEXT-FILE# ! NEXT-FILE NEXT-FILE# @ SAVE-READ THEN
 CART-CLEAR TUCK CART SWAP MOVE CART-SIZE ! machine KIND !
 CHOSEN-MODEL @ DUP 0< IF DROP 0 THEN MODEL-ID ! mapper MAPPER-KIND !
 NEXT-FILE SAVE-FILE 1024 MOVE NEXT-FILE# @ SAVE-FILE# ! 0 RAM-LOADED ! NEXT-STATE STATE-FILE 1024 MOVE NEXT-STATE# @ STATE-FILE# !
 LOADED-RAM CART-RAM SAVE-SIZE MOVE LOADED-RAM SAVED-RAM SAVE-SIZE MOVE ;

\ ---- ZIP files
CART-LIMIT 512 + CONSTANT ZIP-LIMIT
VARIABLE ZIP-KIND
: ZIP-TAKE { bytes size i zip -- } bytes size i zip ZIP-READ THROW bytes SWAP ZIP-KIND @ CARTRIDGE! ;
: ZIP-GAME { zip | found count -- }
 zip ZIP-COUNT 0 ?DO I zip ZIP-NAME GAME-NAME? IF I TO found count 1+ TO count THEN LOOP
 count 1 <> IF NOT-ONE-GAME THROW THEN found zip ZIP-NAME NAME-KIND ZIP-KIND !
 found zip ZIP-SIZE DUP ZIP-LIMIT > IF TOO-LARGE THROW THEN
 1 MAX DUP ALLOCATE THROW { size bytes -- }
 bytes size found zip ['] ZIP-TAKE CATCH bytes FREE DROP THROW ;
: ZIP-FILE? ( c-addr u -- flag ) \ by its first bytes
 R/O BIN OPEN-FILE THROW >R PAD 4 R@ READ-FILE R> CLOSE-FILE DROP THROW 4 = PAD 4 S\" PK\x03\x04" COMPARE 0= AND ;
: LOAD-ZIP ( c-addr u -- ) ZIP-OPEN THROW >R R@ ['] ZIP-GAME CATCH DUP IF NIP THEN R> ZIP-CLOSE DROP THROW ;
: FILE-BYTES { a n file | size bytes -- } \ to CARTRIDGE!
 file FILE-SIZE THROW D>S DUP ZIP-LIMIT > IF TOO-LARGE THROW THEN 1 MAX TO size size ALLOCATE THROW TO bytes
 bytes size file READ-FILE ?DUP IF bytes FREE DROP THROW THEN { got }
 bytes got a n NAME-KIND ['] CARTRIDGE! CATCH bytes FREE DROP THROW ;
: LOAD-FILE { a n -- }
 a n NAME-KIND 0< CHOSEN-KIND @ 0< AND IF NOT-A-GAME THROW THEN
 a n R/O BIN OPEN-FILE THROW >R a n R@ ['] FILE-BYTES CATCH R> CLOSE-FILE DROP THROW ;

\ ---- Writing game.sav
: SAVE-CHECK ( -- ) \ a file of another size that came after the game started is not ours either: it stays
 SAVE-NAME R/O BIN OPEN-FILE DUP NO-FILE = IF 2DROP EXIT THEN THROW
 DUP >R ['] SIZE-OK? CATCH R> CLOSE-FILE DROP THROW 0= IF BAD-SAVE THROW THEN ;
: SAVE-WRITE ( -- ) \ first a new file, then its name: the old one is whole until the new one is on the disk
 SAVE-CHECK SAVE-NAME NEW-FILE SWAP MOVE S" .new" NEW-FILE SAVE-FILE# @ + SWAP MOVE NEW-FILE SAVE-FILE# @ 4 + { a n -- }
 a n W/O BIN CREATE-FILE THROW >R CART-RAM SAVE-SIZE R@ WRITE-FILE R@ SYNC-FILE OR R> CLOSE-FILE OR
 IF a n DELETE-FILE DROP BAD-SAVE THROW THEN
 a n SAVE-NAME RENAME-FILE THROW CART-RAM SAVED-RAM SAVE-SIZE MOVE ;
: SAVE-STORE ( -- ) \ when the game has used the RAM (or a state was loaded) and it has changed
 MAPPER-KIND @ 1 = SAVE-FILE# @ 0<> AND CART-RAM-USED @ RAM-LOADED @ OR AND IF CART-RAM SAVE-SIZE SAVED-RAM SAVE-SIZE COMPARE IF SAVE-WRITE THEN THEN ;

: LOAD-GAME ( c-addr u -- ) \ the game and its saved RAM, then MACHINE-START; after an error the game before stays
 2DUP GAME-N ! GAME-A ! 2DUP ZIP-FILE? IF LOAD-ZIP ELSE LOAD-FILE THEN ;

PREVIOUS PREVIOUS PREVIOUS DEFINITIONS BASE !
