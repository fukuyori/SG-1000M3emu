\ For compare_sega.py: a cartridge of 48 KiB, then one picture after the other.
\ Each prints the values that IN read, then = and the state; the file gets the picture.
INCLUDE emu/sega/sega.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
VARIABLE OUT VARIABLE IN-XT
: OUT-OPEN ( c-addr u -- ) W/O BIN CREATE-FILE THROW OUT ! ;
: OUT-CLOSE ( -- ) OUT @ CLOSE-FILE THROW ;
: PUT ( c-addr u -- ) OUT @ WRITE-FILE THROW ;
: LOG-IN ( port -- byte ) IN-XT @ EXECUTE DUP . ;
: CARTRIDGE ( c-addr u kind -- ) \ the cartridge and the machine: 0 SG-1000, 1 SC-3000, 2 Mark III
 KIND ! CART-CLEAR R/O BIN OPEN-FILE THROW >R CART CART-LIMIT R@ READ-FILE THROW CART-SIZE ! R> CLOSE-FILE THROW
 MACHINE-START PORT-IN-XT @ IN-XT ! ['] LOG-IN PORT-IN-XT ! ;
: GIVE ( pad-a pad-b row0 ... row6 reset pause -- ) \ the keyboard rows: port A + 256 * port B
 IF PAUSE THEN RESET-BUTTON ! 0 6 DO DUP 255 AND I KEYS-A + C! 8 RSHIFT I KEYS-B + C! -1 +LOOP PAD-B ! PAD-A ! ;
: STEP ( -- )
 ['] FRAME CATCH ?DUP IF ." stopped at " R.PC @ . CR THROW THEN
 ." = " R.PC @ . R.SP @ . R.A @ . R.F @ . R.BC @ . R.DE @ . R.HL @ . R.IX @ . R.I @ . R-REG . IFF1 @ . R.IM @ . R.WZ @ .
 CYCLES @ . VDP-ADDR @ . VDP-LATCH @ . VDP-BUFFER @ . VDP-STATUS @ . F-AT @ . PORT-C @ . PORT-A-OUT @ . PORT-B-OUT @ .
 PPI-MODE @ $9B AND . VDP-LOW @ . VDP-CODE @ . LC @ . LINE-PENDING @ NEVER < . VSCROLL @ . IO-CONTROL @ . H-LATCH @ .
 MEMORY-CONTROL @ . COL-AT @ . OVR-AT @ . 3 0 DO TONES I CELLS + @ . LOOP 4 0 DO VOLUMES I CELLS + @ . COUNTERS I CELLS + @ . BITS I CELLS + @ . LOOP
 NOISE @ . LFSR @ . CHOSEN @ . TICK-AT @ . SAMPLE-END @ . SUM @ . STEPS @ . SAMPLES-DONE @ . SAMPLE# @ .
 4 0 DO MAPPER I + C@ . LOOP 3 0 DO BANKS I CELLS + @ . LOOP CART-RAM-USED @ . DISPLAY-LINES @ . DATA-BUS @ .
 CR PIXELS PICTURE-BYTES PUT SAMPLES SAMPLE# @ 2* PUT ;
: MEM ( -- ) WRAM 8192 PUT VRAM 16384 PUT VDP-REGS 16 PUT CRAM 32 PUT CART-RAM 32768 PUT ;
