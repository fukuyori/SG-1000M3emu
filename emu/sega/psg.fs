\ The SN76489 of the SG-1000 and the SC-3000, and the one in the VDP of the Mark III; loaded by emu/sega/sega.fs.
\ From Maxim's "SN76489" (SMS Power, Development/SN76489):
\ - A byte with bit 7 set chooses the register (bits 6-5 the channel, bit 4 volume or tone) and sets its low 4 bits;
\   a byte with bit 7 clear sets the high 6 bits of a tone, or the low bits of a volume or of the noise. Writing the
\   noise register (either way) starts the shift register again.
\ - One step every 16 T-states. Each counter of the 4 channels goes down by one when it is not 0; when it is then 0,
\   it is loaded again (the tone, or $10, $20, $40 or tone 2 for the noise) and the output bit of the channel turns
\   over. A tone of 0 or 1 gives a steady 1. When the bit of the noise goes from 0 to 1 the shift register moves
\   right: bit 0 is the output, and the bit put in at the top is bit 0 (noise register bit 2 clear) or the parity
\   of the taps. SG-1000 and SC-3000: 15 bits, taps $0003; Mark III: 16 bits, taps $0009.
\ - Volume: 2 dB a step, the table of the page; 15 is silence.
\ Chosen here, where the page leaves it open:
\ - At power on the tones and the noise are 0, the volumes 15 (as the page says of the Sega VDP; the discrete chip
\   is said to start at random), the output bits 0, the counters 0, the latch on tone 0.
\ - The output: a tone gives + or - its level (the page: a tone is better as -0.5/+0.5), the noise 2 x its level
\   or 0. The 4 are added up.
\ - The steps are at T-states 16, 32, 48, ... from power on. A write at T-state t comes after the steps at t or
\   before. Sample n of 48000 a second is the mean of the steps at T-states T with T * 48000 / 3579545 = n
\   (rounded down), divided by 8: -12288 to 20479. It is made at the first step of sample n + 1.
\ PSG-NOW is called before each write, and at the end of a picture.

3579545 VALUE CPU-HZ \ 3546893 in PAL (sega.fs: PAL!)
CREATE LEVELS 32767 , 26028 , 20675 , 16422 , 13045 , 10362 , 8231 , 6568 , 5193 , 4125 , 3277 , 2603 ,
 2067 , 1642 , 1304 , 0 ,
CREATE TONES 3 CELLS ALLOT CREATE VOLUMES 4 CELLS ALLOT
CREATE COUNTERS 4 CELLS ALLOT CREATE BITS 4 CELLS ALLOT
VARIABLE NOISE VARIABLE LFSR VARIABLE CHOSEN \ the latch: channel * 2 + 1 for a volume
VARIABLE TAPS VARIABLE TOP \ of the shift register
VARIABLE TICK-AT VARIABLE SAMPLE-END VARIABLE SOUND-BASE \ T-states from the start of the picture; SOUND-BASE from power on
VARIABLE SUM VARIABLE STEPS
2048 CONSTANT MOST-SAMPLES
CREATE SAMPLES MOST-SAMPLES 2* ALLOT
VARIABLE SAMPLE# VARIABLE SAMPLES-DONE \ in SAMPLES for this picture; since power on, less 48000 for each second

: PARITY ( x -- 0|1 ) DUP 8 RSHIFT XOR DUP 4 RSHIFT XOR DUP 2 RSHIFT XOR DUP 1 RSHIFT XOR 1 AND ;
: LFSR-START ( -- ) 1 TOP @ LSHIFT LFSR ! ;
: LFSR-SHIFT ( -- )
 LFSR @ DUP NOISE @ 4 AND IF TAPS @ AND PARITY ELSE 1 AND THEN TOP @ LSHIFT SWAP 1 RSHIFT OR LFSR ! ;
: COUNT-DOWN ( reload a-counter -- flag ) \ true when it came to 0 and was loaded again
 DUP @ DUP IF 1- THEN ?DUP IF SWAP ! DROP FALSE ELSE ! TRUE THEN ;
: TURN ( a-bit -- bit ) DUP @ 1 XOR DUP ROT ! ;
: NOISE-RELOAD ( -- n ) NOISE @ 3 AND DUP 3 = IF DROP TONES 2 CELLS + @ ELSE 16 SWAP LSHIFT THEN ;
: PSG-LEVEL ( channel -- n ) CELLS VOLUMES + @ CELLS LEVELS + @ ;
: PSG-STEP ( -- value ) \ one step of the 4 channels, and what they give out
 3 0 DO TONES I CELLS + @ COUNTERS I CELLS + COUNT-DOWN IF BITS I CELLS + TURN DROP THEN LOOP
 NOISE-RELOAD COUNTERS 3 CELLS + COUNT-DOWN IF BITS 3 CELLS + TURN IF LFSR-SHIFT THEN THEN
 0 3 0 DO I PSG-LEVEL TONES I CELLS + @ 2 < BITS I CELLS + @ OR IF + ELSE - THEN LOOP
 LFSR @ 1 AND IF 3 PSG-LEVEL 2* + THEN ;
: SAMPLE-END! ( -- ) SAMPLES-DONE @ 1+ CPU-HZ * 47999 + 48000 / SOUND-BASE @ - SAMPLE-END ! ;
: SAMPLE-OUT ( -- )
 SAMPLE# @ MOST-SAMPLES < 0= IF -4592 THROW THEN
 SUM @ STEPS @ 8 * / SAMPLES SAMPLE# @ 2* + W! 1 SAMPLE# +! 1 SAMPLES-DONE +! 0 SUM ! 0 STEPS ! SAMPLE-END! ;
: PSG-NOW ( t -- ) \ the steps at t or before
 BEGIN TICK-AT @ OVER > 0= WHILE TICK-AT @ SAMPLE-END @ < 0= IF SAMPLE-OUT THEN
  PSG-STEP SUM +! 1 STEPS +! 16 TICK-AT +! REPEAT DROP ;
: PSG-WRITE-NOW ( byte -- )
 DUP 128 AND IF DUP 4 RSHIFT 7 AND CHOSEN ! THEN { byte } CHOSEN @ { r }
 r 1 AND IF byte 15 AND VOLUMES r 2/ CELLS + ! EXIT THEN
 r 6 = IF byte 7 AND NOISE ! LFSR-START EXIT THEN
 TONES r 2/ CELLS + DUP @ byte 128 AND IF $3F0 AND byte 15 AND OR ELSE 15 AND byte 63 AND 4 LSHIFT OR THEN SWAP ! ;
: PSG-POWER ( sc? -- ) \ 0: the Mark III
 IF 14 3 ELSE 15 9 THEN TAPS ! TOP !
 TONES 3 CELLS ERASE VOLUMES 4 CELLS 0 DO 15 OVER I + ! 1 CELLS +LOOP DROP
 COUNTERS 4 CELLS ERASE BITS 4 CELLS ERASE 0 NOISE ! LFSR-START 0 CHOSEN !
 16 TICK-AT ! 0 SOUND-BASE ! 0 SUM ! 0 STEPS ! 0 SAMPLE# ! 0 SAMPLES-DONE ! SAMPLE-END! ;
: PSG-FRAME-END ( frame-t -- ) \ the steps up to the end of the picture; the times of the next one
 DUP PSG-NOW DUP NEGATE TICK-AT +! DUP NEGATE SAMPLE-END +! SOUND-BASE +!
 SAMPLES-DONE @ 48000 < 0= IF -48000 SAMPLES-DONE +! CPU-HZ NEGATE SOUND-BASE +! THEN ; \ a second: no overflow
