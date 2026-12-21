\ YM2413 mono native DSP, ported from emu2413 cfcf0386c8bc1eba283cd032c5e27e75ee10d94d.
\ Copyright (C) 2026 Mitsutaka Okazaki
\ Copyright (C) 2026 fukuyori
\ MIT License: see LICENSES/emu2413.txt. Loaded inside YM2413 after data and registers.
\ One YM-STEP is exactly 72 master clocks; no resampler, stereo or other chip variants.

: UPDATE-AMPM ( -- )
 YM-TEST @ 2 AND IF 0 YM-PM-PHASE ! 0 YM-AM-PHASE !
 ELSE YM-TEST @ 8 AND IF 1024 64 ELSE 1 1 THEN
  YM-AM-PHASE @ + S32 YM-AM-PHASE ! YM-PM-PHASE @ + U32 YM-PM-PHASE ! THEN
 YM-AM-PHASE @ 6 YM-ARSHIFT 0 210 UM/MOD DROP CELLS YM-AM-TABLE + @ YM-LFO-AM ! ;
: UPDATE-NOISE ( cycles -- )
 0 ?DO YM-NOISE @ DUP 1 AND IF $800200 XOR THEN 1 RSHIFT YM-NOISE ! LOOP ;
: UPDATE-SHORT-NOISE ( -- )
 14 SLOT S.PGOUT + @ { h } 17 SLOT S.PGOUT + @ { c }
 h 2 RSHIFT h 7 RSHIFT XOR 1 AND
 h 3 RSHIFT c 5 RSHIFT XOR 1 AND OR
 c 3 RSHIFT c 5 RSHIFT XOR 1 AND OR YM-SHORT-NOISE ! ;
: CALC-PHASE ( slot pm-phase reset -- )
 { slot phase reset } slot SPATCH { patch }
 patch P.PM + @ IF slot S.FNUM + @ 6 RSHIFT 7 AND 8 * phase 10 RSHIFT 7 AND +
  CELLS YM-PM-TABLE + @ ELSE 0 THEN { pm }
 reset IF 0 slot S.PHASE + ! THEN
 slot S.FNUM + @ 511 AND 2* pm + patch P.ML + @ CELLS YM-ML-TABLE + @ *
 slot S.BLOCK + @ LSHIFT U32 2 RSHIFT slot S.PHASE + @ + $7FFFF AND
 DUP slot S.PHASE + ! 9 RSHIFT slot S.PGOUT + ! ;
: EG-STEP@ ( slot index -- step )
 SWAP S.RATEL + @ 8 * + CELLS YM-EG-STEPS + @ ;
: LOOKUP-ATTACK-STEP ( slot counter -- step )
 { slot counter } slot S.RATEH + @ { rate }
 rate 12 15 WITHIN IF 16 rate - slot counter 12 AND 1 RSHIFT EG-STEP@ - EXIT THEN
 rate 0= rate 15 = OR IF 0 EXIT THEN
 slot counter slot S.SHIFT + @ RSHIFT 7 AND EG-STEP@ IF 4 ELSE 0 THEN ;
: LOOKUP-DECAY-STEP ( slot counter -- step )
 { slot counter } slot S.RATEH + @ CASE
  0 OF 0 ENDOF
  13 OF slot counter 12 AND 1 RSHIFT counter 1 AND OR EG-STEP@ ENDOF
  14 OF slot counter 12 AND 1 RSHIFT EG-STEP@ 1+ ENDOF
  15 OF 2 ENDOF
  slot counter slot S.SHIFT + @ RSHIFT 7 AND EG-STEP@ SWAP ENDCASE ;
: START-ENVELOPE ( slot -- )
 { slot } slot SPATCH P.AR + @ slot S.RKS + @ 2 RSHIFT + 15 MIN 15 = IF
 EG-DECAY slot S.EGSTATE + ! 0 slot S.EGOUT + ! ELSE EG-ATTACK slot S.EGSTATE + ! THEN
 slot UPDATE-EG REQUEST-UPDATE ;
: DECAY-ENVELOPE ( slot counter -- )
 { slot counter } slot S.EGOUT + @ slot counter LOOKUP-DECAY-STEP + 127 MIN slot S.EGOUT + ! ;
: CALC-ENVELOPE ( slot buddy counter test -- )
 { slot buddy counter test } slot S.EGSTATE + @ { state }
 test 0= state EG-SUSTAIN = state EG-RELEASE = OR AND
 slot S.EGOUT + @ 127 >= slot S.RATEH + @ 0= OR AND IF EXIT THEN
 1 slot S.SHIFT + @ LSHIFT 1- { mask }
 state EG-ATTACK = IF
  slot S.EGOUT + @ 0> slot S.RATEH + @ 0> AND counter mask AND 3 INVERT AND 0= AND IF
   slot counter LOOKUP-ATTACK-STEP DUP 0> IF
    slot S.EGOUT + @ DUP ROT RSHIFT - 1- 0 MAX slot S.EGOUT + ! ELSE DROP THEN THEN
 ELSE state EG-DECAY = IF
  slot S.EGOUT + @ 3 RSHIFT slot SPATCH P.SL + @ <> IF
   slot S.RATEH + @ 0> counter mask AND 0= AND IF slot counter DECAY-ENVELOPE THEN THEN
 ELSE slot S.RATEH + @ 0> counter mask AND 0= AND IF slot counter DECAY-ENVELOPE THEN THEN THEN
 slot S.EGSTATE + @ CASE
  EG-DAMP OF slot S.EGOUT + @ 123 >= counter mask AND 0= AND IF
   slot START-ENVELOPE slot S.TYPE + @ 1 AND IF
    slot S.KEEP + @ 0= IF 0 slot S.PHASE + ! THEN
    buddy IF buddy S.KEEP + @ 0= IF 0 buddy S.PHASE + ! THEN THEN THEN THEN ENDOF
  EG-ATTACK OF slot S.EGOUT + @ 0= IF EG-DECAY slot S.EGSTATE + ! slot UPDATE-EG REQUEST-UPDATE THEN ENDOF
  EG-DECAY OF slot S.EGOUT + @ 3 RSHIFT slot SPATCH P.SL + @ = IF
   EG-SUSTAIN slot S.EGSTATE + ! slot UPDATE-EG REQUEST-UPDATE THEN ENDOF
 ENDCASE
 test IF 0 slot S.EGOUT + ! THEN ;
: UPDATE-SLOTS ( -- )
 YM-EG-COUNTER @ 1+ U32 DUP YM-EG-COUNTER ! 65535 AND { counter }
 YM-TEST @ { test } YM-PM-PHASE @ S32 { phase }
 18 0 DO I SLOT { slot } 0 { buddy }
  slot S.TYPE + @ 0= IF slot /SLOT + TO buddy THEN
  slot S.TYPE + @ 1 = IF slot /SLOT - TO buddy THEN
  slot S.REQUEST + @ IF slot COMMIT-SLOT-UPDATE THEN
  slot buddy counter test 1 AND CALC-ENVELOPE
  slot phase test 4 AND CALC-PHASE
 LOOP ;
: LOOKUP-EXP-TABLE ( value -- signed16 )
 65535 AND { value } value 255 AND 255 XOR CELLS YM-EXP + @ 1024 +
 value $7F00 AND 8 RSHIFT RSHIFT value $8000 AND IF INVERT THEN 2* S16 ;
: TO-LINEAR ( wave slot am -- signed16 )
 { wave slot am } slot S.EGOUT + @ 123 > IF 0 EXIT THEN
 slot S.EGOUT + @ slot S.TLL + @ + am + 127 MIN 4 LSHIFT wave + LOOKUP-EXP-TABLE ;
: SLOT-WAVE@ ( index slot -- value )
 S.WAVE + @ IF YM-HALFSIN ELSE YM-FULLSIN THEN SWAP CELLS + @ ;
: SLOT-AM ( slot -- am ) SPATCH P.AM + @ IF YM-LFO-AM @ ELSE 0 THEN ;
: CALC-SLOT-CAR ( channel fm -- signed16 )
 { ch fm } ch CARRIER { slot }
 slot S.OUT0 + @ slot S.OUT1 + !
 \ A silent envelope still advances phase/EG and output history, but needs no lookup.
 slot S.EGOUT + @ 123 > IF 0 ELSE
  slot S.PGOUT + @ fm S16 2/ 2* + 1023 AND slot SLOT-WAVE@
  slot slot SLOT-AM TO-LINEAR THEN DUP slot S.OUT0 + ! ;
: CALC-SLOT-MOD ( channel -- signed16 )
 MODULATOR { slot }
 slot S.EGOUT + @ 123 > IF 0 ELSE
  slot SPATCH P.FB + @ { fb }
  fb 0> IF slot S.OUT1 + @ slot S.OUT0 + @ + 9 fb - YM-ARSHIFT S16 ELSE 0 THEN { fm }
  slot S.PGOUT + @ fm + 1023 AND slot SLOT-WAVE@ slot slot SLOT-AM TO-LINEAR THEN
 slot S.OUT0 + @ slot S.OUT1 + !
 DUP slot S.OUT0 + ! ;
: CALC-SLOT-TOM ( -- signed16 ) 16 SLOT DUP S.PGOUT + @ OVER SLOT-WAVE@ SWAP 0 TO-LINEAR ;
: CALC-SLOT-SNARE ( -- signed16 )
 15 SLOT { slot } slot S.PGOUT + @ 256 AND IF
  YM-NOISE @ 1 AND IF $300 ELSE $200 THEN
 ELSE YM-NOISE @ 1 AND IF 0 ELSE $100 THEN THEN
 slot SLOT-WAVE@ slot 0 TO-LINEAR ;
: CALC-SLOT-CYM ( -- signed16 )
 17 SLOT { slot } YM-SHORT-NOISE @ IF $300 ELSE $100 THEN slot SLOT-WAVE@ slot 0 TO-LINEAR ;
: CALC-SLOT-HAT ( -- signed16 )
 14 SLOT { slot } YM-SHORT-NOISE @ IF YM-NOISE @ 1 AND IF $2D0 ELSE $234 THEN
 ELSE YM-NOISE @ 1 AND IF $34 ELSE $D0 THEN THEN slot SLOT-WAVE@ slot 0 TO-LINEAR ;
: MELODY-OUTPUT ( channel -- signed16 ) DUP CALC-SLOT-MOD CALC-SLOT-CAR NEGATE 2/ S16 ;
: CHOUT! ( value channel -- ) CELLS YM-CHOUT + ! ;
: UPDATE-OUTPUT ( -- )
 UPDATE-AMPM UPDATE-SHORT-NOISE UPDATE-SLOTS
 6 0 DO YM-MASK @ 1 I LSHIFT AND 0= IF I MELODY-OUTPUT I CHOUT! THEN LOOP
 YM-RHYTHM @ 0= IF YM-MASK @ 64 AND 0= IF 6 MELODY-OUTPUT 6 CHOUT! THEN
 ELSE YM-MASK @ 8192 AND 0= IF 6 DUP CALC-SLOT-MOD CALC-SLOT-CAR 9 CHOUT! THEN THEN
 14 UPDATE-NOISE
 YM-RHYTHM @ 0= IF YM-MASK @ 128 AND 0= IF 7 MELODY-OUTPUT 7 CHOUT! THEN
 ELSE YM-MASK @ 512 AND 0= IF CALC-SLOT-HAT 10 CHOUT! THEN
  YM-MASK @ 4096 AND 0= IF CALC-SLOT-SNARE 11 CHOUT! THEN THEN
 2 UPDATE-NOISE
 YM-RHYTHM @ 0= IF YM-MASK @ 256 AND 0= IF 8 MELODY-OUTPUT 8 CHOUT! THEN
 ELSE YM-MASK @ 2048 AND 0= IF CALC-SLOT-TOM 12 CHOUT! THEN
  YM-MASK @ 1024 AND 0= IF CALC-SLOT-CYM 13 CHOUT! THEN THEN
 2 UPDATE-NOISE ;
: MIX-OUTPUT ( -- signed16 )
 \ Addition modulo 65536 needs just one final narrowing, not one per channel.
 0 14 0 DO YM-CHOUT I CELLS + @ + LOOP S16 DUP YM-OUTPUT ! ;
: YM-STEP ( -- signed16 ) UPDATE-OUTPUT MIX-OUTPUT ;
