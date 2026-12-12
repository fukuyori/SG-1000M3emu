\ The state of the whole machine in game.state beside the game, and back: STATE-SAVE and STATE-LOAD. Loaded by
\ emu/sega/play.fs after emu/sega/cartridge.fs, into the vocabulary SEGA. Both are used between two pictures.
\ - The file: "SEGA-STATE" and 6 cells: the version, the size of a cell, the machine (0 1 2), PAL? (-1 or 0), the
\   size of the cartridge and a sum of its bytes (FNV-1a); then the parts of PARTS, one after the other, as they
\   are in memory. It is written as game.state.new, then renamed, so that the old file is whole until then.
\ - STATE-LOAD takes only a file of this version and cell size, of the machine running (with PAL or without, as
\   now) and of the same cartridge; it reads the whole file before it changes anything. It then powers the machine
\   on (which sets what follows from the machine: the map of memory, the ports, the times of NTSC or PAL) and puts
\   the parts back; then the mapper maps its slots, and the CPU looks again for its next event.
\ - PARTS holds everything that the next pictures depend on. Left out, with the reason (emu/sega/tests/test_state.py
\   checks that each VARIABLE, CREATE and VALUE of the machine is a part or named here):
\   - set by the power on for the machine of the header: KIND IS-SC IS-SMS SMS-VDP PAL? F-T FRAME-T LINES CPU-HZ,
\     the page tables READ-PAGES WRITE-PAGES (from MAPPER and BANKS) and CONTEND-PAGES, the words IO-READ-XT
\     IO-WRITE-XT CONTEND-XT PORT-IN-XT PORT-OUT-XT, and STOP-AT (from the other times of the CPU);
\   - not used by this machine: RAM (bus.fs: every page is mapped elsewhere);
\   - the cartridge and its files: CART CART-SIZE (checked, not kept), SAVED-RAM LOADED-RAM SAVE-FILE SAVE-FILE#
\     NEXT-FILE NEXT-FILE# NEW-FILE GAME-A GAME-N RAM-LOADED STATE-FILE STATE-FILE# NEXT-STATE NEXT-STATE# ZIP-KIND CHOSEN-KIND;
\   - made again within each line or each picture before use: ON-LINE ON-LINE# SEEN BG FRONT ON8 ON8# BORDER?
\     UNSHOWN? IO-CYCLE, SAMPLES SAMPLE# (0 at the start of a picture);
\   - tables that never change, and what the Z80 uses while it makes them: EXPAND EXPAND-R LEVELS LEGACY SZ-FLAGS
\     SZP-FLAGS INC-FLAGS DEC-FLAGS ADD-FLAGS SUB-FLAGS MAIN-OPS CB-OPS ED-OPS DD-OPS FD-OPS XCB-OPS OPS HL-VAR INDEXED.
\   The pads, the keys and the reset button are read again before each picture, but are kept so the state is whole.
BASE @ DECIMAL ALSO EXTENSION ALSO Z80 ALSO SEGA DEFINITIONS
-4615 CONSTANT BAD-STATE  \ not a state file of this version
-4616 CONSTANT STATE-OTHER \ a state of another game or machine
-4617 CONSTANT NO-STATE    \ no game.state yet, or no name for it
1 CONSTANT STATE-VERSION

\ ---- The parts
128 CONSTANT MOST-PARTS
CREATE PARTS MOST-PARTS 2* CELLS ALLOT VARIABLE PARTS# 0 PARTS# !
VARIABLE PARTS-SIZE 0 PARTS-SIZE !
: PART ( address bytes -- ) PARTS# @ MOST-PARTS = IF -4618 THROW THEN
 DUP PARTS-SIZE +! PARTS PARTS# @ 2* CELLS + 2! 1 PARTS# +! ;
VARIABLE PARTS-MARK
: CELLS[ ( -- ) DEPTH PARTS-MARK ! ;
: ]CELLS ( a1 .. an -- ) DEPTH PARTS-MARK @ - 0 ?DO 1 CELLS PART LOOP ;
\ The Z80
CELLS[ R.A R.F R.BC R.DE R.HL R.IX R.IY R.SP R.PC R.WZ R.I R.IM R.AF' R.BC' R.DE' R.HL' IFF1 IFF2 HALTED
 R.R R-ADJ R7 Q-AT EI-AT P-AT RUN-LIMIT INT-FROM INT-UNTIL NMI-AT BUS-BYTE CYCLES ]CELLS
\ Memory, the mapper, the pads and the ports
WRAM 8192 PART CART-RAM 32768 PART MAPPER 4 PART BANKS 3 CELLS PART KEYS-A 8 PART KEYS-B 8 PART
CELLS[ CART-RAM-USED PAD-A PAD-B PORT-C PORT-A-OUT PORT-B-OUT PPI-MODE IO-CONTROL MEMORY-CONTROL H-LATCH
 RESET-BUTTON FRAMES ]CELLS
\ The VDP (tms9918.fs, mode4.fs); PIXELS too, for the picture shown before the next one is made
VRAM 16384 PART VDP-REGS 16 PART CRAM 32 PART PIXELS 49152 PART COL-DOTS 256 PART
CELLS[ VDP-CODE VDP-ADDR VDP-LATCH VDP-BUFFER VDP-STATUS LINE-PENDING F-AT NEXT-LINE VDP-LOW
 VSCROLL LC LC-NEXT COL-AT OVR-AT COL-LINE SPRITE-T ]CELLS
\ The PSG
TONES 3 CELLS PART VOLUMES 4 CELLS PART COUNTERS 4 CELLS PART BITS 4 CELLS PART
CELLS[ NOISE LFSR CHOSEN TAPS TOP TICK-AT SAMPLE-END SOUND-BASE SUM STEPS SAMPLES-DONE ]CELLS

\ ---- The header
CREATE STATE-MAGIC CHAR S C, CHAR E C, CHAR G C, CHAR A C, CHAR - C, CHAR S C, CHAR T C, CHAR A C, CHAR T C, CHAR E C,
10 CONSTANT MAGIC-SIZE
MAGIC-SIZE 6 CELLS + CONSTANT HEADER-SIZE
: STATE-SIZE ( -- n ) HEADER-SIZE PARTS-SIZE @ + ;
: CART-SUM ( -- n ) \ FNV-1a of the cartridge, 64 bits
 $CBF29CE484222325 CART CART-SIZE @ BOUNDS ?DO I C@ XOR $100000001B3 * LOOP ;
: RUNNING ( -- kind ) IS-SMS @ IF 2 ELSE IS-SC @ IF 1 ELSE 0 THEN THEN ;
: RUNNING-PAL ( -- flag ) LINES 313 = ;
: HEADER! ( buffer -- )
 STATE-MAGIC OVER MAGIC-SIZE MOVE MAGIC-SIZE +
 STATE-VERSION OVER ! CELL+ 1 CELLS OVER ! CELL+ RUNNING OVER ! CELL+ RUNNING-PAL OVER ! CELL+
 CART-SIZE @ OVER ! CELL+ CART-SUM SWAP ! ;
: HEADER? ( buffer -- ) \ throws unless it is a state of this game on this machine
 DUP MAGIC-SIZE STATE-MAGIC MAGIC-SIZE COMPARE IF BAD-STATE THROW THEN MAGIC-SIZE +
 DUP @ STATE-VERSION <> IF BAD-STATE THROW THEN CELL+ DUP @ 1 CELLS <> IF BAD-STATE THROW THEN CELL+
 DUP @ RUNNING <> IF STATE-OTHER THROW THEN CELL+ DUP @ RUNNING-PAL <> IF STATE-OTHER THROW THEN CELL+
 DUP @ CART-SIZE @ <> IF STATE-OTHER THROW THEN CELL+ @ CART-SUM <> IF STATE-OTHER THROW THEN ;

\ ---- The parts to and from a buffer
: PART@ ( i -- address bytes ) 2* CELLS PARTS + 2@ ;
: PARTS-OUT ( buffer -- ) PARTS# @ 0 ?DO DUP I PART@ >R SWAP R@ MOVE R> + LOOP DROP ;
: PARTS-IN ( buffer -- ) PARTS# @ 0 ?DO DUP I PART@ >R R@ MOVE R> + LOOP DROP ;

VARIABLE STATE-MEMORY 0 STATE-MEMORY !
: STATE-AREA ( -- address ) STATE-MEMORY @ ?DUP 0= IF STATE-SIZE ALLOCATE THROW DUP STATE-MEMORY ! THEN ;
CREATE STATE-NEW 1024 ALLOT
: STATE-NAME ( -- c-addr u ) STATE-FILE# @ 0= IF NO-STATE THROW THEN STATE-FILE STATE-FILE# @ ;
: STATE-NEW-NAME ( -- c-addr u ) STATE-NAME { a n } a STATE-NEW n MOVE S" .new" STATE-NEW n + SWAP MOVE STATE-NEW n 4 + ;

: STATE-SAVE ( -- ) \ to game.state: first game.state.new, then its name
 STATE-NAME 2DROP STATE-AREA DUP HEADER! HEADER-SIZE + PARTS-OUT STATE-NEW-NAME { a n -- }
 a n W/O BIN CREATE-FILE THROW >R STATE-AREA STATE-SIZE R@ WRITE-FILE R@ SYNC-FILE OR R> CLOSE-FILE OR
 ?DUP IF a n DELETE-FILE DROP THROW THEN a n STATE-NAME RENAME-FILE THROW ;
: STATE-BYTES ( file -- ) \ the whole file into the buffer
 >R R@ FILE-SIZE THROW STATE-SIZE S>D D= 0= IF R> DROP BAD-STATE THROW THEN
 STATE-AREA STATE-SIZE R> READ-FILE THROW STATE-SIZE <> IF BAD-STATE THROW THEN ;
: STATE-LOAD ( -- ) \ from game.state; after an error nothing has changed
 STATE-NAME R/O BIN OPEN-FILE DUP NO-FILE = IF 2DROP NO-STATE THROW THEN THROW
 DUP >R ['] STATE-BYTES CATCH R> CLOSE-FILE DROP THROW
 STATE-AREA HEADER? RUNNING KIND ! RUNNING-PAL PAL? ! MACHINE-START STATE-AREA HEADER-SIZE + PARTS-IN IS-SMS @ IF MAP-SLOTS -1 RAM-LOADED ! THEN STOP-UPDATE ;

PREVIOUS PREVIOUS PREVIOUS DEFINITIONS BASE !
