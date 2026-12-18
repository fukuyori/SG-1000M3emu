\ Synthetic bank patterns only. Run: sigma emu/sega/tests/run-mappers.fs
INCLUDE emu/sega/sega.fs
ALSO Z80 ALSO SEGA DEFINITIONS DECIMAL
VARIABLE CHECKS VARIABLE FAILURES
: CHECK ( got expected c-addr u -- )
 2SWAP 2DUP <> IF 2SWAP TYPE ." : expected " . ." got " . CR 1 FAILURES +!
 ELSE 2DROP 2DROP THEN 1 CHECKS +! ;
: PATTERNS ( -- ) CART-CLEAR 131072 CART-SIZE !
 8 0 DO CART I 16384 * + 16384 I FILL LOOP ;
: START-MAPPER ( id -- ) MAPPER-KIND ! MARK-III MACHINE-START ;
: TEST-ROM ( -- )
 PATTERNS 2 START-MAPPER
 $0000 READ 0 S" CM initial slot0" CHECK $4000 READ 1 S" CM initial slot1" CHECK
 $8000 READ 0 S" CM initial slot2" CHECK CART-RAM-SIZE @ 0 S" CM ROM only" CHECK
 3 $0000 WRITE $0000 READ 3 S" CM first byte is banked" CHECK
 $03FF READ 3 S" CM first KiB is banked" CHECK $3FFF READ 3 S" CM slot0 end" CHECK
 4 $1234 WRITE $0000 READ 4 S" CM slot0 register mirror" CHECK
 5 $4007 WRITE $4000 READ 5 S" CM slot1 register mirror" CHECK
 6 $BFFF WRITE $8000 READ 6 S" CM slot2 register mirror" CHECK
 7 $FFFF WRITE $FFFF READ 7 S" CM high RAM writes remain RAM" CHECK
 $8000 READ 6 S" CM high RAM does not change banks" CHECK
 255 $8000 WRITE $8000 READ 7 S" CM bank wraps to ROM size" CHECK
 129 $4000 WRITE $A000 READ 7 S" CM ROM-only has no optional RAM" CHECK
 0 CART-RAM C! 66 $A000 WRITE CART-RAM C@ 0 S" CM ROM-only does not write cart RAM" CHECK
 MACHINE-START $8000 READ 0 S" CM power-on restores slot2" CHECK
 MAPPER-KIND @ 2 S" CM power-on keeps mapper choice" CHECK
 PROFILE-LEGACY? FALSE S" CM is not a legacy configuration" CHECK ;
: TEST-RAM ( -- )
 PATTERNS 3 START-MAPPER
 CART-RAM-SIZE @ 8192 S" CM RAM capacity" CHECK
 6 $8000 WRITE 129 $4000 WRITE
 $4000 READ 1 S" CM RAM bit does not select upper ROM bank" CHECK
 $8000 READ 6 S" CM lower slot2 remains ROM" CHECK
 $A000 READ 0 S" CM initial RAM is zero by policy" CHECK
 66 $A000 WRITE 154 $BFFF WRITE
 $A000 READ 66 S" CM first RAM byte" CHECK $BFFF READ 154 S" CM last RAM byte" CHECK
 $8000 READ 6 S" CM RAM write leaves ROM bank" CHECK
 4 $9FFF WRITE $8000 READ 4 S" CM register mirror below RAM" CHECK
 $A000 READ 66 S" CM ROM bank switch retains RAM" CHECK
 1 $4000 WRITE $A000 READ 4 S" CM disabled RAM exposes ROM" CHECK
 129 $4000 WRITE $A000 READ 66 S" CM RAM re-enable retains content" CHECK
 $BFFF READ 154 S" CM RAM end retained" CHECK
 51 $C000 WRITE $C000 READ 51 S" CM work RAM stays separate" CHECK
 $BFFF READ 154 S" CM cart RAM ends before work RAM" CHECK
 MACHINE-START MAPPER-KIND @ 3 S" CM RAM power-on keeps mapper" CHECK
 129 $4000 WRITE $A000 READ 0 S" CM volatile RAM cleared by power-on" CHECK
 PROFILE-LEGACY? FALSE S" CM RAM is not legacy" CHECK ;
: TEST-SEGA ( -- )
 PATTERNS 1 START-MAPPER
 $8000 READ 2 S" Sega initial slot2 unchanged" CHECK
 3 $FFFD WRITE $0000 READ 0 S" Sega first KiB remains fixed" CHECK
 $0400 READ 3 S" Sega bank0 rest switches" CHECK
 8 $FFFC WRITE 66 $8000 WRITE MACHINE-START 8 $FFFC WRITE
 $8000 READ 66 S" Sega cartridge RAM survives power-on" CHECK
 PROFILE-LEGACY? TRUE S" Sega remains legacy" CHECK ;
TEST-ROM TEST-RAM TEST-SEGA
DEPTH 0 S" stack" CHECK
CHECKS @ . .( mapper checks, ) FAILURES @ . .( failures) CR
:NONAME FAILURES @ IF -4599 THROW THEN ; EXECUTE BYE
