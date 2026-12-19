\ Standalone native YM2413 cost; no host audio or machine integration.
\ Run from the repository root with PATH sigma: sigma emu/sega/bench/ym2413.fs
INCLUDE emu/sega/ym2413.fs
ALSO YM2413 DEFINITIONS DECIMAL
: NOTES ( count -- ) 0 ?DO
 I 1+ 16 * I $30 + YM-WRITE
 $80 I $10 + YM-WRITE $19 I $20 + YM-WRITE
 LOOP ;
: MEASURE ( count -- )
 1000 0 DO YM-STEP DROP LOOP
 DUP UTIME DROP >R 0 ?DO YM-STEP DROP LOOP UTIME DROP R> -
 ." microseconds=" . ." native_steps=" . CR ;
YM-POWER ." silence " 497160 MEASURE
YM-POWER 1 NOTES ." one_voice " 497160 MEASURE
YM-POWER 9 NOTES ." nine_voices " 497160 MEASURE
YM-POWER 6 NOTES
$80 $16 YM-WRITE $80 $17 YM-WRITE $80 $18 YM-WRITE
$09 $26 YM-WRITE $09 $27 YM-WRITE $09 $28 YM-WRITE
0 $36 YM-WRITE 0 $37 YM-WRITE 0 $38 YM-WRITE $3F $0E YM-WRITE
." rhythm " 497160 MEASURE
BYE
